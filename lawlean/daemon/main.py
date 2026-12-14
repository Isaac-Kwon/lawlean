# SPDX-License-Identifier: Apache-2.0
"""lawleand: one daemon per workspace on 127.0.0.1 (daemon-api.md §1)."""
from __future__ import annotations

import argparse
import json
import os
import secrets
import socket
import sys
import time

import uvicorn

from lawlean.platform import config, runs

from .app import API_VERSION, create_app
from .manager import Manager

DEFAULT_PORT = 8765
DEFAULT_ORIGINS = ["app://lawlean"]      # the GUI's own origin


def bind(port: int) -> socket.socket:
    """The wanted port, else any free one. IPv4 loopback only."""
    for candidate in (port, 0):
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        if sys.platform == "win32":
            s.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        else:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            s.bind(("127.0.0.1", candidate))
            return s
        except OSError:
            s.close()
            if candidate == 0:
                raise
    raise AssertionError("unreachable")


def detach(cfg, port: int | None) -> int:
    """``lawleand --detach``: start a daemon in the background, wait until it answers, say where."""
    from . import client
    found = client.discover(cfg, "lawleand")
    if found:
        print(f"a daemon already serves {cfg.workspace} on port {found.port}", file=sys.stderr)
        found.close()
        return 0
    argv = [sys.executable, "-m", "lawlean.daemon.main"] + (["--port", str(port)] if port is not None else [])
    proc = client.spawn(cfg, argv)
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        found = client.discover(cfg, "lawleand")
        if found:
            print(f"lawleand started on port {found.port}", file=sys.stderr)
            found.close()
            return 0
        if proc.poll() not in (None, 0):
            break
        time.sleep(0.2)
    print(f"the daemon did not start; see {cfg.out / 'logs' / 'daemon.log'}", file=sys.stderr)
    return 1


def main(argv: list[str] | None = None, worker_argv: list[str] | None = None) -> int:
    from lawlean.cli.main import version
    ap = argparse.ArgumentParser(prog="lawleand", description="Local job daemon (127.0.0.1 only).")
    ap.add_argument("--port", type=int, help=f"default {DEFAULT_PORT}; a free port if taken")
    ap.add_argument("--detach", action="store_true",
                    help="start the daemon in the background (no console, output to out/logs/daemon.log) and return once it answers")
    a = ap.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    cfg = config.load()
    cfg.out.mkdir(parents=True, exist_ok=True)
    if a.detach:
        return detach(cfg, a.port)
    single = runs.Lock(cfg.out / "daemon.lock")
    if not single.acquire():
        print(f"a daemon already serves {cfg.workspace} (see {cfg.out / 'daemon.json'})", file=sys.stderr)
        return 0
    sock = bind(a.port if a.port is not None else int(cfg.daemon.get("port", DEFAULT_PORT)))
    port = sock.getsockname()[1]
    health = {"name": "lawleand", "version": version(), "api_version": API_VERSION,
              "commit": runs.code_info()["commit"], "workspace": str(cfg.workspace)}
    manager = Manager(cfg, worker_argv=worker_argv)
    server = None

    def shutdown():
        server.should_exit = True

    token = secrets.token_urlsafe(24)       # for a client that arrives through an SSH port forward; kept in out/daemon.json only
    app = create_app(manager, port, [*DEFAULT_ORIGINS, *cfg.daemon.get("origins", [])], health, shutdown, token)
    server = uvicorn.Server(uvicorn.Config(app, log_level="warning", lifespan="off", server_header=False,
                                           timeout_graceful_shutdown=3))
    info = cfg.out / "daemon.json"
    try:
        manager.start()
        runs.atomic_write(info, json.dumps({"pid": os.getpid(), "port": port, "version": health["version"],
                                            "api_version": API_VERSION, "started_at": runs.now(), "token": token}) + "\n")
        try:
            os.chmod(info, 0o600)
        except OSError:
            pass
        print(f"lawleand on http://127.0.0.1:{port} for {cfg.workspace}", file=sys.stderr, flush=True)
        server.run(sockets=[sock])
    except KeyboardInterrupt:
        pass
    finally:
        manager.stop()
        info.unlink(missing_ok=True)
        single.release()
    return 0


if __name__ == "__main__":
    sys.exit(main())
