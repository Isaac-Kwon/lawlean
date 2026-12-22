# SPDX-License-Identifier: Apache-2.0
import json

import httpx
import pytest
from websockets.sync.client import connect as ws_connect

from daemon_util import Daemon, make_corpus
from lawlean.daemon.app import safe_parts
from lawlean.daemon.manager import ApiError, Limits, Manager
from lawlean.platform import config, pins, runs, stages


@pytest.fixture
def daemon(isolated):
    make_corpus(isolated)
    (isolated / "lawlean.toml").write_text("[daemon]\nlimits = { cpu = 3 }\ncpu_percent = 100\n", encoding="utf-8")
    d = Daemon()
    yield d
    d.stop()


@pytest.fixture
def stub_pins(monkeypatch):
    """For tests that call the run library in this process (a synthetic corpus has no git HEAD)."""
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]}
                                                             for n in sorted(names)])


def submit(client, **req):
    return client.post("/v1/jobs", {"stage": "01_enumerate", **req})


def test_twenty_jobs_survive_a_restart(daemon):
    client = daemon.start()
    ids = [submit(client)["job_id"] for _ in range(20)]
    before = {j["status"] for j in client.get("/v1/jobs?limit=500")["items"]}
    assert "queued" in before                    # the balancer holds most of them back
    daemon.kill()                                # no clean shutdown
    client = daemon.start()
    jobs = daemon.wait_jobs(ids)
    assert [j["status"] for j in jobs] == ["succeeded"] * 20, [j["error"] for j in jobs]
    for j in jobs:
        assert runs.validate(client.get(f"/v1/runs/{j['run_id']}")) == []
    assert client.get("/v1/current")["01_enumerate"] in {j["run_id"] for j in jobs}
    daemon.stop()
    assert not (config.load().out / "daemon.json").exists()


def test_shutdown_then_restart_completes_the_queue(daemon):
    client = daemon.start()
    ids = [submit(client)["job_id"] for _ in range(6)]
    daemon.stop()
    assert daemon.proc.poll() == 0                  # a clean shutdown (not the kill fallback), the old daemon is gone
    daemon.start()
    # "interrupted" is not final here: a job caught running by the shutdown is queued again by recovery
    jobs = daemon.wait_jobs(ids, status=("succeeded", "failed", "cancelled"))
    assert [j["status"] for j in jobs] == ["succeeded"] * 6, [j["error"] for j in jobs]


def test_api_rules_and_errors(daemon):
    client = daemon.start()
    base = f"http://127.0.0.1:{client.port}"
    with httpx.Client(base_url=base, trust_env=False) as raw:
        assert raw.get("/v1/health").headers["lawlean-api-version"] == "1"
        assert raw.get("/v1/health", headers={"Host": "evil.example"}).status_code == 403
        assert raw.get("/v1/health", headers={"Origin": "http://evil.example"}).status_code == 403
        assert raw.get("/v1/health", headers={"Origin": "null"}).status_code == 403
        ok = raw.get("/v1/health", headers={"Origin": "app://lawlean"})
        assert ok.headers["access-control-allow-origin"] == "app://lawlean"
        assert raw.post("/v1/jobs", json={"stage": "01_enumerate"}).status_code == 403      # no Lawlean-Client
        assert raw.get("/v1/health", headers={"Lawlean-Api-Version": "2"}).status_code == 409
        head = {"Lawlean-Client": "test"}
        r = raw.post("/v1/jobs", content=b'{"stage":"01_enumerate"}', headers={**head, "Content-Type": "text/plain"})
        assert r.status_code == 400
        for body, code in (({"stage": "nope"}, "not_found"), ({"stage": "02_build_graph"}, "missing_input"),
                           ({"stage": "01_enumerate", "params": {"bogus": 1}}, "invalid_params"),
                           ({"stage": "01_enumerate", "extra": 1}, "bad_request")):
            assert raw.post("/v1/jobs", json=body, headers=head).json()["error"]["code"] == code, body
        assert raw.get("/v1/jobs/nope%20x").status_code == 400
        assert len(raw.get("/v1/stages").json()["items"]) == len(stages.STAGES)
    assert client.get("/v1/runs")["items"] == []                  # refused submits create no run
    one = client.post("/v1/jobs", {"stage": "01_enumerate"}, {"Idempotency-Key": "k1"})
    two = client.post("/v1/jobs", {"stage": "01_enumerate"}, {"Idempotency-Key": "k1"})
    assert one["job_id"] == two["job_id"]
    daemon.wait_jobs([one["job_id"]])
    run_id = one["run_id"]
    assert client.http.get(f"/v1/runs/{run_id}/files/laws.jsonl").status_code == 200
    assert client.http.get(f"/v1/runs/{run_id}/files/logs/stage.log").status_code == 200
    assert client.http.get(f"/v1/runs/{run_id}/files/manifest.json").status_code == 404
    client.put("/v1/presets/p1", {"name": "p1", "stage": "01_enumerate", "params": {}})
    assert [p["name"] for p in client.get("/v1/presets")["items"]] == ["p1"]
    client.delete("/v1/presets/p1")
    assert client.get("/v1/resources")["classes"]["cpu"]["limit"] == 3


def test_events_stream(daemon):
    client = daemon.start()
    with ws_connect(f"ws://127.0.0.1:{client.port}/v1/events") as ws:
        hello = json.loads(ws.recv(timeout=20))
        assert hello["type"] == "hello" and hello["data"]["name"] == "lawleand"
        job = submit(client)
        seen = []
        while "job.finished" not in [e["type"] for e in seen]:
            seen.append(json.loads(ws.recv(timeout=60)))
    kinds = [e["type"] for e in seen]
    assert kinds.index("job.queued") < kinds.index("job.started") < kinds.index("job.finished")
    assert [e["seq"] for e in seen] == sorted(e["seq"] for e in seen)
    with ws_connect(f"ws://127.0.0.1:{client.port}/v1/events?epoch={hello['epoch']}&since={seen[0]['seq']}") as ws:
        assert json.loads(ws.recv(timeout=20))["type"] == "hello"
        assert json.loads(ws.recv(timeout=20))["seq"] == seen[1]["seq"]
    with ws_connect(f"ws://127.0.0.1:{client.port}/v1/events?epoch=old&since=1") as ws:
        ws.recv(timeout=20)
        assert json.loads(ws.recv(timeout=20))["type"] == "reset"
    assert job["job_id"]


def test_cancel_queued_job(isolated, stub_pins):
    make_corpus(isolated)
    manager = Manager(config.load())              # no scheduler thread: the job stays queued
    job, _ = manager.submit({"stage": "01_enumerate"})
    done = manager.cancel(job["job_id"])
    assert done["status"] == "cancelled"
    assert manager.run_of(manager.job(job["job_id"])).status == "cancelled"
    with pytest.raises(ApiError):
        manager.resume(job["job_id"])
    manager.queue.close()


def test_balancer_rules(isolated):
    manager = Manager(config.load())
    manager.limits = Limits({"limits": {"llm": 4}, "endpoints": {"anthropic": 3}, "cpu_percent": 100,
                             "mem_percent": 100})
    job = {"resource_class": "llm", "endpoint": "anthropic", "batch": 1}
    assert manager._may_start(job, [])
    assert not manager._may_start(job, [{"resource_class": "llm", "endpoint": "anthropic", "batch": 1}])
    assert manager._may_start(dict(job, batch=0), [{"resource_class": "llm", "endpoint": "anthropic", "batch": 1}])
    local = {"resource_class": "llm", "endpoint": "ollama", "batch": 0}
    assert not manager._may_start(local, [local])                   # one job per endpoint by default
    manager.queue.close()


@pytest.mark.parametrize("path", ["../x", "a\\b", "C:/x", "a/.", "a./b", "CON", "logs/nul.txt", "a//b"])
def test_file_path_rules(path):
    with pytest.raises(ApiError):
        safe_parts(path)


def test_a_run_stopped_while_collecting_outputs_can_start_again(isolated, stub_pins):
    from lawlean.platform import executor
    make_corpus(isolated)
    cfg = config.load()
    run = executor.prepare(cfg, "01_enumerate")
    (run.dir / "parsed").mkdir()                       # as if the move of the outputs was cut short
    (run.dir / "parsed" / "left.json").write_text("{}", encoding="utf-8")
    run.set_status("running")
    run.set_status("interrupted")
    done = executor.run_prepared(cfg, run)
    assert done.status == "succeeded", done.m.get("error")
    assert not (done.dir / "parsed" / "left.json").exists()
