# SPDX-License-Identifier: Apache-2.0
"""Regressions from the code review of the platform: locking, input runs, catalog replace, request checks."""
import json
import threading

import pytest

from daemon_util import make_corpus
from lawlean.cli import main as cli
from lawlean.daemon.manager import ApiError, Manager
from lawlean.platform import catalog, config, executor, pins, runs


@pytest.fixture
def ws(isolated, monkeypatch):
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]}
                                                             for n in sorted(names)])
    make_corpus(isolated)
    return isolated


@pytest.fixture
def manager(ws):
    m = Manager(config.load())
    yield m
    m.queue.close()


def test_mark_interrupted_rereads_the_manifest_under_the_lock(ws, monkeypatch):
    cfg = config.load()
    run = executor.prepare(cfg, "01_enumerate")
    run.set_status("running")
    acquire = runs.Lock.acquire

    def finishes_first(lock):                    # the worker ends between the listing and the lock
        fresh = runs.read(run.dir / "manifest.json", cfg.workspace)
        if fresh.status == "running":
            fresh.set_status("succeeded")
        return acquire(lock)

    monkeypatch.setattr(runs.Lock, "acquire", finishes_first)
    assert runs.Store(cfg.out, cfg.workspace).mark_interrupted() == []
    assert runs.read(run.dir / "manifest.json").status == "succeeded"


def submit_cli(monkeypatch, *args):
    sent = []

    class Fake:
        def post(self, path, body, headers=None):
            sent.append(body)
            return {"job_id": "j1", "run_id": "r1"}

    monkeypatch.setattr(cli, "_daemon", lambda cfg: Fake())
    return cli.main(["jobs", "submit", *args]), sent


def test_submit_keeps_every_input_run(ws, monkeypatch):
    cfg = config.load()
    a, b = (executor.execute(cfg, "01_enumerate") for _ in range(2))
    code, sent = submit_cli(monkeypatch, "02_build_graph", "--input-run", a.id)
    assert code == 0 and sent[0]["inputs"]["laws"] == a.id
    code, sent = submit_cli(monkeypatch, "02_build_graph", "--input-run", a.id, "--input-run", b.id)
    assert code == 0 and sent[0]["inputs"]["laws"] == [a.id, b.id]


def test_submit_rejects_an_input_run_the_stage_cannot_use(ws, monkeypatch, capsys):
    cfg = config.load()
    a = executor.execute(cfg, "01_enumerate")
    code, sent = submit_cli(monkeypatch, "01_enumerate", "--input-run", a.id)
    assert code == 1 and not sent and a.id in capsys.readouterr().err


def test_daemon_rejects_an_unused_run_of_a_list(manager):
    cfg = manager.cfg
    a, b = (executor.execute(cfg, "01_enumerate") for _ in range(2))
    n = len(manager.store.all())
    with pytest.raises(ApiError, match="takes nothing from") as e:
        manager.submit({"stage": "02_build_graph", "inputs": {"laws": [a.id, b.id]}})
    assert e.value.http == 400 and len(manager.store.all()) == n


@pytest.mark.parametrize("req", [{"scope": {"laws": "L000001"}}, {"scope": {"articles": "L000001.A1"}},
                                 {"scope": {"laws": [1]}}, {"inputs": {"laws": 1}},
                                 {"priority": 2 ** 64}, {"priority": -2 ** 64}])
def test_bad_request_values_create_no_run(manager, req):
    with pytest.raises(ApiError) as e:
        manager.submit({"stage": "01_enumerate", **req})
    assert e.value.http == 400 and manager.store.all() == []


class Exited:
    def poll(self):
        return 1

    def kill(self):
        pass

    def close(self):
        pass


def running_job(manager):
    job, _ = manager.submit({"stage": "01_enumerate"})
    manager.queue.update(job["job_id"], status="running")
    manager.procs[job["job_id"]] = Exited()
    return job["job_id"], runs.Lock(manager.cfg.out / "runs" / job["run_id"] / ".lock")


def test_watch_finishes_a_job_whose_lock_was_busy(manager):
    job_id, lock = running_job(manager)
    assert lock.acquire()
    try:
        manager._watch()                           # must not raise, and must not forget the job
    finally:
        lock.release()
    manager._watch()
    assert manager.queue.get(job_id)["status"] == "failed" and not manager.procs


def test_cancel_with_a_busy_lock_still_ends_cancelled(manager):
    job_id, lock = running_job(manager)
    assert lock.acquire()
    try:
        with pytest.raises(ApiError):
            manager.cancel(job_id)
    finally:
        lock.release()
    manager._watch()
    assert manager.queue.get(job_id)["status"] == "cancelled" and not manager.procs


def build_catalog(cfg):
    return catalog.build(cfg, with_closure=False, say=lambda s: None)


def laws_in_catalog(cfg):
    con = catalog.connect(cfg)
    try:
        return catalog.query(con, "SELECT count(*) FROM laws")[1][0][0]
    finally:
        con.close()


@pytest.fixture
def built(ws):
    cfg = config.load()
    for stage in ("01_enumerate", "02_build_graph"):
        executor.execute(cfg, stage)
    build_catalog(cfg)
    return cfg


def test_catalog_build_waits_for_a_short_reader(built):
    con = catalog.connect(built)
    timer = threading.Timer(0.5, con.close)
    timer.start()
    try:
        build_catalog(built)
    finally:
        timer.join()


def test_catalog_build_survives_a_long_reader(built, monkeypatch):
    monkeypatch.setattr(catalog, "SWAP_TRIES", 2, raising=False)
    con = catalog.connect(built)
    try:
        path = build_catalog(built)
        assert path.is_file() and laws_in_catalog(built) == 1
    finally:
        con.close()
    assert laws_in_catalog(built) == 1
    assert [p.name for p in catalog.db_path(built).parent.iterdir()] == [catalog.db_path(built).name]


@pytest.mark.parametrize("laws", ["L000001", {"L000001": 1}])
def test_scope_must_be_a_list_for_every_stage(manager, laws):
    for stage in ("01_enumerate", "10_decompose"):
        with pytest.raises(ApiError, match="list of strings") as e:
            manager.submit({"stage": stage, "scope": {"laws": laws}})
        assert e.value.http == 400 and manager.store.all() == []


class _FakeCon:
    def __init__(self, message):
        self.message = message

    def execute(self, sql):
        raise __import__("duckdb").InvalidInputException(self.message)


def test_catalog_connect_ignores_only_the_locked_configuration_error(built, monkeypatch):
    import duckdb
    catalog.build(built) if hasattr(catalog, "build") else build_catalog(built)
    monkeypatch.setattr(duckdb, "connect", lambda *a, **k: _FakeCon(
        'Invalid Input Error: Cannot change configuration option "lock_configuration" - the configuration has been locked'))
    assert catalog.connect(built) is not None
    monkeypatch.setattr(duckdb, "connect", lambda *a, **k: _FakeCon("Invalid Input Error: something else"))
    with pytest.raises(duckdb.InvalidInputException, match="something else"):
        catalog.connect(built)
