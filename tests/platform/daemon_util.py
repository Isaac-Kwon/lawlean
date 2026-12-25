# SPDX-License-Identifier: Apache-2.0
"""Helpers: a synthetic corpus and a real daemon process for a temporary workspace."""
import json
import sys
import time
from pathlib import Path

import psutil

from lawlean.daemon import client as daemon_client
from lawlean.platform import config

FAKES = Path(__file__).with_name("fakes.py")

LAW = """---
제목: 시험법
법령MST: 1
법령ID: '000001'
법령구분: 법률
소관부처:
- 시험부
공포일자: 2020-01-01
공포번호: '1'
시행일자: 2020-01-01
상태: 시행
---

# 시험법

##### 제1조 (정의)

이 법에서 "시험자"란 시험을 하는 사람을 말한다.

##### 제2조 (의무)

시험자는 제1조에 따라 신고하여야 한다.

##### 제3조 (통지)

시험자는 신고한 사실을 통지하여야 한다.
"""


def make_corpus(ws: Path) -> None:
    d = ws / "data" / "legalize-kr" / "kr" / "시험법"
    d.mkdir(parents=True, exist_ok=True)
    (d / "법률.md").write_text(LAW, encoding="utf-8")


def stop_daemon(cfg) -> None:
    """Stop the daemon of a test workspace, whoever started it, and wait until its process is gone."""
    try:
        pid = json.loads((cfg.out / "daemon.json").read_text(encoding="utf-8"))["pid"]
        proc = psutil.Process(pid)
    except (OSError, ValueError, KeyError, psutil.Error):
        return
    client = daemon_client.discover(cfg, "test")
    if client is None:                       # a stale daemon.json: that pid may be anyone's by now
        return
    try:
        client.post("/v1/shutdown")
        proc.wait(timeout=30)
    except (daemon_client.DaemonError, psutil.TimeoutExpired):
        proc.kill()                          # the daemon that just answered for this temporary workspace
    finally:
        client.close()


def processes_of(root: Path) -> list[psutil.Process]:
    """Daemons, workers and port forwards still running for a workspace under ``root`` (a test's own temporary directory)."""
    found = []
    for p in psutil.process_iter(["name"]):        # the name first: command lines are slow to read for every process
        if not (p.info["name"] or "").lower().startswith("python"):
            continue
        try:
            if not any(x in " ".join(p.cmdline()) for x in ("lawlean.daemon", "fakes.py", "fake_ssh.py")):
                continue
            ws = p.environ().get("LAWLEAN_WORKSPACE")
        except psutil.Error:
            continue
        if ws and Path(ws).is_relative_to(root):
            found.append(p)
    return found


class Daemon:
    """A daemon subprocess on a free port."""

    def __init__(self):
        self.proc = self.client = None

    def start(self):
        cfg = config.load()
        (cfg.out / "daemon.json").unlink(missing_ok=True)
        self.proc = daemon_client.spawn(cfg, [sys.executable, str(FAKES), "daemon", "--port", "0"])
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            self.client = daemon_client.discover(cfg, "test")
            if self.client:
                return self.client
            assert self.proc.poll() is None, (cfg.out / "logs" / "daemon.log").read_text(encoding="utf-8")
            time.sleep(0.1)
        raise AssertionError("daemon did not start")

    def stop(self):
        if self.proc and self.proc.poll() is None:
            try:
                self.client.post("/v1/shutdown")
                self.proc.wait(timeout=30)
            except Exception:  # noqa: BLE001
                self.proc.kill()           # our own child, by its handle
                self.proc.wait(timeout=30)

    def kill(self):
        self.proc.kill()
        self.proc.wait(timeout=30)

    def wait_jobs(self, ids, timeout=900, status=("succeeded", "failed", "cancelled", "interrupted")):
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            jobs = {j["job_id"]: j for j in self.client.get("/v1/jobs?limit=500")["items"]}
            if all(jobs[i]["status"] in status for i in ids):
                return [jobs[i] for i in ids]
            time.sleep(0.2)
        raise AssertionError(f"jobs not finished: {[(j['status'], j['error']) for j in jobs.values()]}")


CLOCK = 1_000.0


def make_app(client, cfg=None):
    """A TUI whose time is the test's: no refresh timer (the tests refresh by hand) and a fixed clock for ages on screen."""
    from lawlean.tui.app import Lawlean
    app = Lawlean(client, refresh=3600, cfg=cfg)
    app.clock = lambda: CLOCK
    return app


async def settle(pilot, ready, timeout: float = 120.0, delay: float = 0) -> None:
    """Let the app process its messages until `ready()` holds, or fail at the deadline. The deadline is only a ceiling for
    a hung test; a loaded machine just takes longer. `delay` is the poll interval when `ready` asks the daemon."""
    deadline = time.monotonic() + timeout
    while not ready():
        if time.monotonic() > deadline:
            raise AssertionError("the screen did not reach the expected state")
        await pilot.pause(delay) if delay else await pilot.pause()


def until_state(ready, timeout: float = 120.0, poll: float = 0.02):
    """Wait (outside an event loop) until `ready()` returns something true; fail at the deadline."""
    deadline = time.monotonic() + timeout
    while True:
        got = ready()
        if got:
            return got
        if time.monotonic() > deadline:
            raise AssertionError("the state did not arrive before the deadline")
        time.sleep(poll)
