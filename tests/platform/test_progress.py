# SPDX-License-Identifier: Apache-2.0
"""The progress protocol, the batch_map stage built on it, pausing a job, and the job view."""
import asyncio
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from daemon_util import Daemon, make_app, make_corpus, settle
from lawlean.daemon.manager import Manager
from lawlean.platform import config, executor, pins, progress, runs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "llmops"))
from test_recover import answer, line, write_batch  # noqa: E402


@pytest.fixture
def channel(tmp_path, monkeypatch):
    monkeypatch.setenv(progress.ENV, str(tmp_path / "progress"))
    monkeypatch.delenv(progress.PHASE_ENV, raising=False)
    return tmp_path / "progress"


def test_workers_add_to_the_parent_counts(channel):
    progress.phase("recheck", total=10, unit="article")
    progress.update(done=4, ok=3, failed=1, force=True)
    progress.worker("w1", "L000001", done=2, total=5, ok=1, failed=1, errors=["L000001.A2: bad"], force=True)
    progress.worker("w2", "", force=True)
    p = progress.read(channel)
    assert (p["phase"], p["done"], p["total"], p["ok"], p["failed"]) == ("recheck", 6, 10, 4, 2)
    assert [(w["name"], w["item"]) for w in p["workers"]] == [("w1", "L000001"), ("w2", "")]
    assert p["errors"] == ["L000001.A2: bad"] and p["rate"] > 0 and p["eta_sec"] >= 0
    progress.phase("next")                                  # a new phase forgets the workers
    assert progress.read(channel)["workers"] == []


def test_without_a_channel_nothing_is_written(tmp_path, monkeypatch):
    monkeypatch.delenv(progress.ENV, raising=False)
    progress.phase("x", total=1)
    progress.update(done=1, force=True)
    progress.worker("w", "item", force=True)
    assert progress.read(tmp_path / "progress") is None


@pytest.fixture
def ws(isolated, monkeypatch):
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]}
                                                             for n in sorted(names)])
    make_corpus(isolated)
    cfg = config.load()
    for stage in ("01_enumerate", "02_build_graph"):
        assert executor.execute(cfg, stage).status == "succeeded"
    keys = [f"L000001.A{n}" for n in (1, 2, 3)]
    write_batch(cfg.out / "runs" / "20261212-000000-batch-recover-aaaa" / "batches", "msgbatch_a",
                [line(f"r0_{i}", answer(k, good=i != 2)) for i, k in enumerate(keys)])
    return isolated


def accepted(path: Path) -> set:
    return {r["key"] for r in map(json.loads, path.open(encoding="utf-8")) if r.get("ok")}


def test_batch_map_stage_maps_rechecks_and_reports_progress(ws):
    run = executor.execute(config.load(), "batch_map", {"judge_workers": 1})
    log = (run.dir / "logs" / "stage.log").read_text("utf-8")
    assert run.status == "succeeded", log[-3000:]
    assert accepted(run.dir / "recover/sym_run/haiku_laws/answers.jsonl") == {"L000001.A1", "L000001.A2"}
    p = progress.read(run.dir / "progress")
    assert p["phase"] == "haiku_laws: recheck" and (p["done"], p["total"], p["ok"], p["failed"]) == (3, 3, 2, 1)
    assert p["errors"] and p["errors"][-1].startswith("L000001.A3")


def test_map_resume_keeps_the_mapping(ws):
    cfg = config.load()
    run = executor.execute(cfg, "batch_map", {"judge_workers": 1})
    work = cfg.out / "again"
    shutil.copytree(run.dir / "recover", work / "recover")
    store = runs.Store(cfg.out, cfg.workspace)
    for stage in ("01_enumerate", "02_build_graph"):
        source = store.current(stage)
        for o in source.m["outputs"]:
            src, dst = source.path(o), work / o["path"].rstrip("/")
            (shutil.copytree if src.is_dir() else shutil.copy)(src, dst)
    with (work / "recover/sym_run/haiku_laws/answers.jsonl").open("ab") as fh:
        fh.write(b'{"key": "L000001.A3", "cut')            # killed in the middle of a write
    (work / "recover/recover_report.md").write_text("kept", encoding="utf-8")
    r = subprocess.run([sys.executable, str(config.repo_root() / "scripts" / "batch_recover.py"), "map",
                        "--out", str(work), "--runs", str(cfg.out / "runs"), "--run-dir", str(work / "recover"),
                        "--pins-checked", "--resume", "--recheck", "--judge-workers", "1"],
                       env=dict(os.environ, PYTHONUTF8="1"), capture_output=True, text=True, encoding="utf-8",
                       timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    assert (work / "recover/recover_report.md").read_text(encoding="utf-8") == "kept"
    assert accepted(work / "recover/sym_run/haiku_laws/answers.jsonl") == {"L000001.A1", "L000001.A2"}


class Alive:
    def poll(self):
        return None

    def kill(self):
        pass

    def close(self):
        pass


def test_pause_keeps_a_job_interrupted_until_resumed(ws):
    manager = Manager(config.load())
    try:
        job, _ = manager.submit({"stage": "batch_map"})
        job_id = job["job_id"]
        manager.run_of(manager.queue.get(job_id)).set_status("running")
        manager.queue.update(job_id, status="running")
        manager.procs[job_id] = Alive()
        assert manager.pause(job_id)["status"] == "interrupted" and not manager.procs
        manager.recover()                                        # a restart must not start it again
        assert manager.queue.get(job_id)["status"] == "interrupted"
        assert manager.resume(job_id)["status"] == "queued"
    finally:
        manager.queue.close()


def test_job_view_in_the_tui(ws):
    from textual.widgets import DataTable

    from lawlean.tui.app import JobView, Lawlean
    daemon = Daemon()
    client = daemon.start()
    try:
        job = client.post("/v1/jobs", {"stage": "batch_map", "params": {"judge_workers": 1}})
        [done] = daemon.wait_jobs([job["job_id"]])
        assert done["status"] == "succeeded", done["error"]
        got = client.get(f"/v1/jobs/{job['job_id']}")
        assert got["progress"]["phase"].endswith("recheck")     # a finished job still shows its last progress

        async def look():
            app = make_app(client)
            async with app.run_test(size=(140, 45)) as pilot:
                table = app.query_one("#jobs", DataTable)
                # read the jobs by hand (no timer) until the table has the job, then wait on state, not on time
                await settle(pilot, lambda: (app.action_refresh(), table.row_count)[1] == 1)
                table.focus()
                await settle(pilot, lambda: table.has_focus)
                await pilot.press("enter")
                await settle(pilot, lambda: isinstance(app.screen, JobView) and app.screen.is_mounted)

                def drawn() -> str:
                    app.screen.show()
                    return str(app.screen.query_one("#jv-screen").render())

                await settle(pilot, lambda: "3/3" in drawn() and "L000001.A3" in drawn())
                text = drawn()
                assert "recheck" in text and "accepted 2" in text and "rejected 1" in text and "workers" in text
                await pilot.press("escape")
                await settle(pilot, lambda: not isinstance(app.screen, JobView))

        asyncio.run(look())
    finally:
        daemon.stop()


def test_peek_reaches_the_client_and_the_progress_tab_shows_it(ws):
    """A step sends a peek, the daemon passes it through as progress.peek, and the second tab of the job screen draws it."""
    from lawlean.tui.app import JobView, Lawlean
    from textual.widgets import DataTable
    daemon = Daemon()
    client = daemon.start()
    try:
        job = client.post("/v1/jobs", {"stage": "batch_map", "params": {"judge_workers": 1}})
        [done] = daemon.wait_jobs([job["job_id"]])
        assert done["status"] == "succeeded", done["error"]
        peek = client.get(f"/v1/jobs/{job['job_id']}")["progress"]["peek"]
        assert peek["title"] == "recheck" and peek["columns"] == ["law group", "articles", "passed"] and peek["rows"]
        assert peek["counts"]["articles"] >= 1

        async def look():
            app = make_app(client)
            app.clock = lambda: peek["t"] + 4               # time is driven by the test, not by the wall clock
            async with app.run_test(size=(140, 45)) as pilot:
                table = app.query_one("#jobs", DataTable)
                await settle(pilot, lambda: (app.action_refresh(), table.row_count)[1] == 1)
                table.focus()
                await settle(pilot, lambda: table.has_focus)
                await pilot.press("enter")
                await settle(pilot, lambda: isinstance(app.screen, JobView) and app.screen.is_mounted)
                assert app.screen.tab == "state"
                await pilot.press("3")                           # 1 dashboard, 2 live I/O, 3 progress state view
                await settle(pilot, lambda: app.screen.tab == "progress")
                text = str(app.screen.query_one("#jv-screen").render())
                assert "Progress state view" in text and "law group" in text and "updated 4 s ago" in text
                await pilot.press("1")
                await settle(pilot, lambda: app.screen.tab == "state")

        asyncio.run(look())
    finally:
        daemon.stop()


@pytest.mark.parametrize("text,gone", [
    ('{"access_token":"abcdef123456"}', "abcdef123456"),
    ('{"client_secret": "abcdef123456", "x": 1}', "abcdef123456"),
    ('{"refresh_token":"abcdef123456"}', "abcdef123456"),
    ("token=abcdef123456", "abcdef123456"),
    ("my_token: abcdef123456 next", "abcdef123456"),
    ("api_key=abcdef123456&x=1", "abcdef123456"),
    ("apikey: abcdef123456", "abcdef123456"),
    ("DB_PASSWORD='abcdef123456'", "abcdef123456"),
    ("Authorization: Bearer abcdef123456", "abcdef123456"),
])
def test_redact_removes_secret_forms(text, gone):
    out = progress.redact(text)
    assert gone not in out and "[removed]" in out


def test_redact_keeps_ordinary_text_and_json_shape():
    for plain in ("제12조(벌칙) 이 법을 위반한 자는 1년 이하의 징역에 처한다.", "the secretary shall give a token amount of 5",
                  "tokens in 4.2M out 612k", "password policy applies"):
        assert progress.redact(plain) == plain
    assert json.loads(progress.redact('{"access_token":"abcdef123456","n":1}'))["n"] == 1


def test_progress_error_text_is_redacted(tmp_path, monkeypatch):
    monkeypatch.setenv("LAWLEAN_PROGRESS", str(tmp_path))
    progress.error('request failed: {"access_token":"abcdef123456"} token=zzzzzz987654')
    blob = "".join(p.read_text(encoding="utf-8") for p in tmp_path.rglob("*.json"))
    assert "abcdef123456" not in blob and "zzzzzz987654" not in blob
