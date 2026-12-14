# SPDX-License-Identifier: Apache-2.0
"""Client of the daemon for the CLI and TUI: find it through out/daemon.json, start it detached when asked."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import httpx

from lawlean.platform import config


class DaemonError(Exception):
    def __init__(self, message: str, code: str = ""):
        super().__init__(message)
        self.code = code


class Unreachable(DaemonError):
    """No answer at all (not an error the daemon sent)."""


class Client:
    def __init__(self, port: int, name: str, token: str | None = None):
        """``token`` is for a daemon reached through an SSH port forward (it is kept in memory only; see remote.py)."""
        self.port, self.name = port, name
        headers = {"Lawlean-Client": name, **({"Lawlean-Token": token} if token else {})}
        self.http = httpx.Client(base_url=f"http://127.0.0.1:{port}", headers=headers, timeout=60.0, trust_env=False)

    def request(self, method: str, path: str, body: dict | None = None, headers: dict | None = None):
        try:
            r = self.http.request(method, path, json=body, headers=headers)
        except httpx.HTTPError as e:
            raise Unreachable(f"daemon not reachable: {e}") from None
        is_json = r.headers.get("content-type", "").startswith("application/json")
        if r.status_code >= 400:
            err = r.json().get("error", {}) if is_json else {}
            raise DaemonError(err.get("message") or f"HTTP {r.status_code}", err.get("code", ""))
        return r.json() if r.content and is_json else None

    def get(self, path: str):
        return self.request("GET", path)

    def post(self, path: str, body: dict | None = None, headers: dict | None = None):
        return self.request("POST", path, {} if body is None else body, headers)

    def put(self, path: str, body: dict):
        return self.request("PUT", path, body)

    def delete(self, path: str):
        return self.request("DELETE", path)

    def close(self) -> None:
        self.http.close()


def discover(cfg: config.Config, name: str) -> Client | None:
    """The live daemon of this workspace, or None (a stale daemon.json is ignored)."""
    try:
        port = int(json.loads((cfg.out / "daemon.json").read_text(encoding="utf-8"))["port"])
    except (OSError, ValueError, KeyError):
        return None
    client = Client(port, name)
    try:
        health = client.http.get("/v1/health", timeout=3.0).json()
        if health.get("name") == "lawleand" and Path(health["workspace"]).resolve() == cfg.workspace.resolve():
            return client
    except (httpx.HTTPError, ValueError, KeyError):
        pass
    client.close()
    return None


def spawn(cfg: config.Config, argv: list[str] | None = None) -> subprocess.Popen:
    """Start the daemon detached: no console, outside the caller's job object, output to out/logs/daemon.log."""
    log = cfg.out / "logs" / "daemon.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    root = str(config.repo_root())
    path = os.environ.get("PYTHONPATH")
    env = {**os.environ, "PYTHONUTF8": "1", "LAWLEAN_WORKSPACE": str(cfg.workspace), "LAWLEAN_OUT": str(cfg.out),
           "LAWLEAN_DATA": str(cfg.data), "PYTHONPATH": root + (os.pathsep + path if path else "")}
    argv = argv or [sys.executable, "-m", "lawlean.daemon.main"]
    with log.open("ab") as fh:
        kw = {"stdin": subprocess.DEVNULL, "stdout": fh, "stderr": subprocess.STDOUT, "cwd": root, "env": env,
              "close_fds": True}
        if sys.platform != "win32":
            return subprocess.Popen(argv, start_new_session=True, **kw)
        flags = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
        try:
            return subprocess.Popen(argv, creationflags=flags | subprocess.CREATE_BREAKAWAY_FROM_JOB, **kw)
        except OSError:                                                         # the job forbids breakaway
            return subprocess.Popen(argv, creationflags=flags, **kw)


def ensure(cfg: config.Config, name: str, wait: float = 30.0) -> Client:
    """The live daemon, starting one if there is none."""
    client = discover(cfg, name)
    if client:
        return client
    proc = spawn(cfg)
    deadline = time.monotonic() + wait
    while time.monotonic() < deadline:
        client = discover(cfg, name)
        if client:
            return client
        if proc.poll() not in (None, 0):
            break
        time.sleep(0.2)
    raise DaemonError(f"the daemon did not start; see {cfg.out / 'logs' / 'daemon.log'}")
