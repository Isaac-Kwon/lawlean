# SPDX-License-Identifier: Apache-2.0
"""Pausing a job that has only just started, building the query catalog as a job, listing a run's files."""
import pytest

from daemon_util import Daemon, make_corpus
from lawlean.daemon.manager import Manager
from lawlean.platform import config, executor, pins


@pytest.fixture
def ws(isolated, monkeypatch):
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]}
                                                             for n in sorted(names)])
    make_corpus(isolated)
    return isolated


class Alive:
    def poll(self):
        return None

    def kill(self):
        pass

    def close(self):
        pass


def test_pause_before_the_worker_has_started_the_run(ws):
    manager = Manager(config.load())
    try:
        job, _ = manager.submit({"stage": "01_enumerate"})
        job_id = job["job_id"]
        manager.queue.update(job_id, status="running")         # spawned; the manifest still says queued
        manager.procs[job_id] = Alive()
        assert manager.pause(job_id)["status"] == "interrupted" and not manager.procs
        assert manager.run_of(manager.queue.get(job_id)).status == "interrupted"
        assert manager.resume(job_id)["status"] == "queued"
    finally:
        manager.queue.close()


def test_catalog_is_built_by_a_job_and_files_are_listed(ws):
    cfg = config.load()
    for stage in ("01_enumerate", "02_build_graph"):
        assert executor.execute(cfg, stage).status == "succeeded"
    daemon = Daemon()
    client = daemon.start()
    try:
        job = client.post("/v1/jobs", {"stage": "index_build"})
        [done] = daemon.wait_jobs([job["job_id"]])
        assert done["status"] == "succeeded", done["error"]
        got = client.post("/v1/query", {"sql": "SELECT count(*) FROM laws"})
        assert got["rows"] == [[1]]

        enum = client.get("/v1/current")["01_enumerate"]
        items = {i["path"]: i for i in client.get(f"/v1/runs/{enum}/files")["items"]}
        assert items["laws.jsonl"]["artifact"] == "laws" and items["laws.jsonl"]["bytes"] > 0
        [doc] = [p for p in items if p.startswith("parsed/")]
        assert items[doc]["artifact"] == "parsed_docs" and "logs/stage.log" in items
        assert "manifest.json" not in items
        for path in items:
            assert client.http.get(f"/v1/runs/{enum}/files/{path}").status_code == 200, path
    finally:
        daemon.stop()
