# SPDX-License-Identifier: Apache-2.0
"""The law.go.kr collection with parallel workers, retries and live controls, under the daemon and in the TUI.
The API is a local mock; no request leaves the machine and nothing is written outside the temporary workspace."""
import asyncio
import json
import sys
import threading
import time
import urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from daemon_util import Daemon, make_app, make_corpus, settle, until_state
from lawlean.llmops import lawgo
from lawlean.platform import config, executor, pins, progress

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "llmops"))
from test_lawgo_net import LAWS, answer  # noqa: E402

KEY = "very-secret-oc"


def jobs():
    return lawgo.plan({x["uid"]: x for x in LAWS}, list(lawgo.COLLECT))


def ok(url):
    return json.dumps(answer(url), ensure_ascii=False)


def client(tmp_path, get, **kw):
    return lawgo.Client(KEY, tmp_path / "cache", get=get, gap=0, sleep=lambda s: None, **kw)


def quiet(*a, **kw):
    lawgo.collect(*a, say=lambda s: None, **kw)


def test_workers_run_in_parallel_and_leave_no_temporary_files(tmp_path):
    meet = threading.Barrier(3, timeout=20)
    first = threading.Semaphore(3)

    def get(url):
        if first.acquire(blocking=False):
            meet.wait()                        # breaks unless three requests are in flight at once
        return ok(url)

    got = lawgo.collect(client(tmp_path, get), jobs(), workers=3, say=lambda s: None)
    assert got["failed"] == 0 and got["fetched"] == 2 + 4 * 4 + 3 * 2
    assert not [p for p in (tmp_path / "cache").rglob("*") if p.suffix in (".tmp", ".part")]
    again = lawgo.collect(client(tmp_path, get), jobs(), workers=3, say=lambda s: None)
    assert again["fetched"] == 0 and again["cached"] == got["fetched"]


def test_transient_failures_are_retried_and_refusals_are_not(tmp_path, monkeypatch):
    monkeypatch.setattr(lawgo, "BACKOFF", (0.0,))
    calls = []

    def get(url):
        calls.append(url)
        if "lsStmd" in url and sum("lsStmd" in u and u == url for u in calls) == 1:
            raise urllib.error.URLError("connection reset")
        if "lsRlt" in url:
            return "<html>wrong key</html>"
        return ok(url)

    only = [j for j in jobs() if j[0] in ("lsStmd", "lsRlt")]
    got = lawgo.collect(client(tmp_path, get), only, retries=2, say=lambda s: None)
    assert got["fetched"] == 4 and got["failed"] == 4
    assert sum("lsStmd" in u for u in calls) == 8 and sum("lsRlt" in u for u in calls) == 4
    text = (tmp_path / "cache" / "failed.json").read_text(encoding="utf-8")
    assert KEY not in text and "not JSON" in text


def test_a_damaged_cache_file_is_fetched_again(tmp_path):
    only = [j for j in jobs() if j[0] == "lsStmd"][:1]
    quiet(client(tmp_path, ok), only)
    path = next((tmp_path / "cache" / "lsStmd").glob("*.json"))
    path.write_text("{cut", encoding="utf-8")
    assert lawgo.collect(client(tmp_path, ok), only, say=lambda s: None)["fetched"] == 1


def test_a_paused_collection_asks_nothing_until_resumed(tmp_path, monkeypatch):
    monkeypatch.setenv(progress.ENV, str(tmp_path / "progress"))
    progress.set_control(tmp_path / "progress", {"paused": True})
    asked = []
    th = threading.Thread(target=quiet, args=(client(tmp_path, lambda u: asked.append(u) or ok(u)), jobs()),
                          kwargs={"workers": 2})
    th.start()
    # Both workers are held at the gate (they report state "held" before any request), so "asked nothing" is checked on a state.
    until_state(lambda: (w := progress.read(tmp_path / "progress") or {}).get("workers") and len(w["workers"]) == 2
                and all(x["state"] == "held" for x in w["workers"]))
    assert not asked and progress.read(tmp_path / "progress")["controls"]["paused"]
    progress.set_control(tmp_path / "progress", {"paused": False, "workers": 4})
    th.join(timeout=30)
    assert asked and not th.is_alive()
    p = progress.read(tmp_path / "progress")
    assert p["done"] == p["total"] == len(jobs()) and p["controls"] == {"paused": False, "workers": 4, "gap": 0}
    assert {g["name"] for g in p["groups"]} == {t for t, _ in jobs()} and len(p["workers"]) == 4


class Mock(BaseHTTPRequestHandler):
    delay = 0.0

    def do_GET(self):  # noqa: N802
        time.sleep(self.delay)
        body = ok("http://x" + self.path).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture
def api(monkeypatch):
    server = ThreadingHTTPServer(("127.0.0.1", 0), Mock)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    monkeypatch.setenv("LAWLEAN_LAWGO_BASE", f"http://127.0.0.1:{server.server_address[1]}/DRF/")
    monkeypatch.setenv("LAWGO_OC", KEY)
    yield Mock
    Mock.delay = 0.0
    server.shutdown()


@pytest.fixture
def ws(isolated, monkeypatch):
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]}
                                                             for n in sorted(names)])
    make_corpus(isolated)
    cfg = config.load()
    for stage in ("01_enumerate", "02_build_graph"):
        assert executor.execute(cfg, stage).status == "succeeded"
    return isolated


def test_base_url_override_is_loopback_only(monkeypatch):
    monkeypatch.setenv("LAWLEAN_LAWGO_BASE", "http://evil.example/DRF/")
    assert lawgo.url_of("lawSearch.do", {}, KEY).startswith("https://www.law.go.kr/DRF/")


def test_collect_build_reconcile_as_daemon_jobs(ws, api):
    api.delay = 0.3
    daemon = Daemon()
    client_ = daemon.start()
    seen = []
    try:
        job = client_.post("/v1/jobs", {"stage": "lawgo_collect", "params": {"gap": 0.2, "workers": 2}})
        until_state(lambda: (client_.get(f"/v1/jobs/{job['job_id']}").get("progress") or {}).get("controls"))
        changed = client_.post(f"/v1/jobs/{job['job_id']}/control", {"workers": 4, "gap": 0.3})
        seen.append(changed)
        [done] = daemon.wait_jobs([job["job_id"]])
        assert done["status"] == "succeeded", done["error"]
        got = client_.get(f"/v1/jobs/{job['job_id']}")
        seen.append(got)
        p = got["progress"]
        assert p["phase"] == "collecting" and p["done"] == p["total"] and p["latency"] > 0
        assert p["controls"]["workers"] == 4 and p["groups"]
        summary = json.loads(client_.http.get(f"/v1/runs/{job['run_id']}/files/collect.json").content)
        assert summary["fetched"] > 0 and summary["failed"] == 0
        seen.append(client_.get(f"/v1/runs/{job['run_id']}"))
        for stage in ("lawgo_build", "lawgo_reconcile"):
            one = client_.post("/v1/jobs", {"stage": stage})
            [done] = daemon.wait_jobs([one["job_id"]])
            assert done["status"] == "succeeded", done["error"]
    finally:
        daemon.stop()
    assert (ws / "data" / "collection" / "lawgo-api" / "manifest.json").is_file()
    assert KEY not in json.dumps(seen, ensure_ascii=False)
    for f in ws.rglob("*"):
        if f.is_file():
            assert KEY.encode() not in f.read_bytes(), f


def test_collect_needs_the_key_before_a_run_is_created(ws, monkeypatch):
    from lawlean.daemon.manager import ApiError, Manager
    monkeypatch.delenv("LAWGO_OC", raising=False)
    manager = Manager(config.load())
    try:
        n = len(manager.store.all())
        with pytest.raises(ApiError, match="LAWGO_OC") as e:
            manager.submit({"stage": "lawgo_collect"})
        assert e.value.http == 409 and len(manager.store.all()) == n
    finally:
        manager.queue.close()


def test_controls_from_the_tui(ws, api):
    from textual.widgets import DataTable

    from lawlean.tui.app import JobView, Lawlean
    api.delay = 2.0
    daemon = Daemon()
    client_ = daemon.start()
    try:
        job = client_.post("/v1/jobs", {"stage": "lawgo_collect", "params": {"gap": 1, "workers": 2}})

        async def look():
            app = make_app(client_)
            async with app.run_test(size=(140, 45)) as pilot:
                await pilot.pause()
                await settle(pilot, lambda: (app.action_refresh(), app.query_one("#jobs", DataTable).row_count)[1] == 1)
                app.query_one("#jobs", DataTable).focus()
                await pilot.press("enter")
                await settle(pilot, lambda: isinstance(app.screen, JobView))

                def reported() -> dict:
                    app.refresh_jobs()                  # read the daemon now; no timer, no wall-clock sleep
                    return app.jobs[job["job_id"]].get("progress") or {}

                # Wait for what the later asserts need, not only for the controls: the target table comes from
                # separate progress events, and holding the job before the first one leaves the table empty for good.
                await settle(pilot, lambda: reported().get("controls") and reported().get("groups"), 180, 0.05)

                async def until(key, value):
                    await settle(pilot, lambda: reported().get("controls", {}).get(key) == value, 180, 0.05)

                await pilot.press("space")
                await until("paused", True)
                await pilot.press("plus")
                await until("workers", 3)
                await pilot.press("right_square_bracket")
                await until("gap", 1.5)
                app.screen.show()
                text = str(app.screen.query_one("#jv-screen").render())
                assert "HELD" in text and "workers 3" in text and "gap 1.5" in text and KEY not in text
                assert "targets" in text      # the target table of the shared dashboard

        asyncio.run(look())
        assert client_.post(f"/v1/jobs/{job['job_id']}/cancel")["status"] == "cancelled"
    finally:
        daemon.stop()
