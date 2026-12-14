# SPDX-License-Identifier: Apache-2.0
"""The daemon of another machine, over SSH (docs/contracts/daemon-api.md section 2a).

Nothing here listens on a network address: the remote daemon stays on its own 127.0.0.1, and an ``ssh -N -L`` process forwards
a loopback port of this computer to it. The port and a per-start token are read from the remote ``out/daemon.json`` over SSH
each time; the token is kept in memory only, never in a file here.

* ``connect`` finds (or, after a confirmation, starts) the remote daemon and returns a ``Remote`` whose ``client`` talks to it.
* ``inline`` runs a CLI command on the remote host and streams its output back (no daemon needed).
* ``pull_run`` copies a run directory to the local ``out/runs/``: the manifest first, then the files, resumable.
* A forward that ``host connect`` made stays up (state in ``out/hosts/<alias>.json``) until ``host disconnect``; every other forward
  is closed when the command ends (``close_all``).

The ssh program is ``ssh`` (``LAWLEAN_SSH`` replaces it; the tests use a stand-in). On systems that have it, the ssh calls share one
connection (ControlMaster). A message never shows the ssh destination or a remote path (``Host.redact``).
"""
from __future__ import annotations

import json
import os
import re
import shlex
import socket
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import quote

import httpx

from lawlean.platform import hosts, runs

from .client import Client, DaemonError

_cleanups: list = []
READY_SECONDS = 20.0
RUN_ID = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]{0,199}[A-Za-z0-9_-])?")       # no trailing dot: Windows would drop it
TOKEN = re.compile(r"[A-Za-z0-9_-]{1,128}")          # secrets.token_urlsafe; anything else never goes into a header
OWN_FILES = ("manifest.json", "ref.json", ".lock")    # written here, never taken from a host


class RemoteError(DaemonError):
    """The host cannot be reached, or does not answer as a daemon of this code."""


class NoDaemon(RemoteError):
    """The host answers, but runs no daemon."""


def close_all() -> None:
    """Close every forward this process opened (the persistent ones of ``host connect`` are left alone)."""
    while _cleanups:
        fn = _cleanups.pop()
        try:
            fn()
        except Exception:  # noqa: BLE001  (closing must not hide the result of the command)
            pass


# ---------- ssh ----------

def ssh_program() -> list[str]:
    raw = os.environ.get("LAWLEAN_SSH", "").strip()
    if not raw:
        return ["ssh"]
    if raw.startswith("["):
        return [str(x) for x in json.loads(raw)]
    return shlex.split(raw, posix=sys.platform != "win32")


def ssh_args(h: hosts.Host, control: bool = True) -> list[str]:
    args = [*ssh_program(), "-o", "BatchMode=yes", "-o", "ConnectTimeout=20"]
    if control and sys.platform != "win32" and not os.environ.get("LAWLEAN_SSH"):
        args += ["-o", "ControlMaster=auto", "-o", f"ControlPath={tempfile.gettempdir()}/lawlean-ssh-%C", "-o", "ControlPersist=120"]
    return args + list(h.ssh_options)


def remote_env(h: hosts.Host) -> list[str]:
    out = [f"LAWLEAN_WORKSPACE={h.workspace}"]
    if h.out:
        out.append(f"LAWLEAN_OUT={h.out}")
    return ["env", *out]


def run(h: hosts.Host, argv: list[str], input: bytes | None = None, timeout: float = 120.0) -> subprocess.CompletedProcess:
    """One command on the host. A failure of ssh itself (exit 255) is an error; the exit code of the command is returned."""
    try:
        r = subprocess.run([*ssh_args(h), h.ssh, shlex.join(argv)], input=input, capture_output=True, timeout=timeout)
    except FileNotFoundError:
        raise RemoteError("ssh is not installed (or LAWLEAN_SSH names a program that is not there)") from None
    except subprocess.TimeoutExpired:
        raise RemoteError(f"{h.alias}: the ssh command did not finish in {timeout:g} s") from None
    if r.returncode == 255:
        raise RemoteError(f"cannot reach {h.alias} over ssh: {h.redact(r.stderr.decode('utf-8', 'replace').strip())[-400:]}")
    return r


def inline(h: hosts.Host, argv: list[str]) -> int:
    """Run ``lawlean-cli argv`` on the host; its output streams to this terminal. The exit code is the command's."""
    cmd = [*ssh_args(h), "-T", h.ssh, shlex.join([*remote_env(h), "LAWLEAN_TUI=0", *shlex.split(h.cli), *argv])]
    try:
        return subprocess.call(cmd)
    except FileNotFoundError:
        raise RemoteError("ssh is not installed (or LAWLEAN_SSH names a program that is not there)") from None


def read_info(h: hosts.Host) -> dict | None:
    """The remote out/daemon.json (port, token, pid, ...), or None when there is none."""
    r = run(h, ["cat", f"{h.out_dir}/daemon.json"], timeout=60)
    if r.returncode != 0:
        return None
    try:
        info = json.loads(r.stdout.decode("utf-8"))
        int(info["port"])
        return info
    except (ValueError, KeyError, TypeError):
        return None


# ---------- the forward ----------

def free_port() -> int:
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


def port_open(port: int) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", port), timeout=1.0):
            return True
    except OSError:
        return False


@dataclass
class Forward:
    host: hosts.Host
    remote_port: int
    log: Path
    local_port: int = 0
    proc: subprocess.Popen | None = None
    detached: bool = False

    def start(self) -> "Forward":
        self.local_port = self.local_port or free_port()
        # no connection sharing, whatever ~/.ssh/config says: the forward must end when this process is terminated
        cmd = [*ssh_args(self.host, control=False), "-N", "-o", "ControlMaster=no", "-o", "ControlPath=none",
               "-o", "ExitOnForwardFailure=yes", "-L",
               f"127.0.0.1:{self.local_port}:127.0.0.1:{self.remote_port}", self.host.ssh]
        self.log.parent.mkdir(parents=True, exist_ok=True)
        kw: dict = {"stdin": subprocess.DEVNULL, "stdout": subprocess.DEVNULL, "close_fds": True}
        with self.log.open("wb") as fh:
            kw["stderr"] = fh
            if self.detached and sys.platform != "win32":
                kw["start_new_session"] = True
            elif self.detached:
                kw["creationflags"] = subprocess.CREATE_NO_WINDOW | subprocess.CREATE_NEW_PROCESS_GROUP
            try:
                self.proc = subprocess.Popen(cmd, **kw)
            except FileNotFoundError:
                raise RemoteError("ssh is not installed (or LAWLEAN_SSH names a program that is not there)") from None
        if not self.detached:
            _cleanups.append(self.close)        # at once: a command that ends while the forward starts still closes it
        deadline = time.monotonic() + READY_SECONDS
        while time.monotonic() < deadline:
            if self.proc.poll() is not None:
                text = self.log.read_text(encoding="utf-8", errors="replace").strip()
                raise RemoteError(f"the port forward to {self.host.alias} did not start: {self.host.redact(text)[-400:]}")
            if port_open(self.local_port):
                return self
            time.sleep(0.1)
        self.close()
        raise RemoteError(f"the port forward to {self.host.alias} was not ready in {READY_SECONDS:g} s")

    def close(self) -> None:
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
                self.proc.wait(timeout=5)


def _state_path(out: Path, alias: str) -> Path:
    return out / "hosts" / f"{alias}.json"


def load_state(out: Path, alias: str) -> dict | None:
    try:
        return json.loads(_state_path(out, alias).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _alive(state: dict) -> bool:
    import psutil
    try:
        p = psutil.Process(int(state["pid"]))
        return abs(p.create_time() - float(state["created"])) < 1.0 and port_open(int(state["local_port"]))
    except (psutil.Error, KeyError, ValueError, TypeError):
        return False


def disconnect(out: Path, alias: str) -> bool:
    """Close the forward that ``host connect`` left up. True when one was running."""
    import psutil
    state = load_state(out, alias)
    _state_path(out, alias).unlink(missing_ok=True)
    if not state:
        return False
    try:
        p = psutil.Process(int(state["pid"]))
        if abs(p.create_time() - float(state["created"])) >= 1.0:
            return False
        p.terminate()
        p.wait(5)
    except psutil.TimeoutExpired:
        p.kill()
    except (psutil.Error, KeyError, ValueError, TypeError):
        return False
    return True


# ---------- connecting ----------

@dataclass
class Remote:
    host: hosts.Host
    client: Client
    local_port: int
    remote_port: int
    token: str | None
    health: dict
    forward: Forward | None = field(default=None, repr=False)

    def close(self) -> None:
        self.client.close()
        if self.forward is not None:
            self.forward.close()


def ask_on_terminal(question: str) -> bool:
    """A yes/no question on standard error, answered on the terminal; False when there is none."""
    from lawlean.cli.groups import open_terminal
    tty = open_terminal()
    if tty is None:
        return False
    print(f"{question} [y/N] ", end="", file=sys.stderr, flush=True)
    try:
        return tty.readline().strip().lower() in ("y", "yes")
    finally:
        if tty is not sys.stdin:
            tty.close()


def _attach(cfg, h: hosts.Host, info: dict, name: str, persist: bool) -> Remote:
    port = int(info["port"])
    token = info.get("token")
    if token is not None and not (isinstance(token, str) and TOKEN.fullmatch(token)):
        raise RemoteError(f"{h.alias}: the daemon.json there holds a malformed token")
    state = load_state(cfg.out, h.alias)
    fwd = None
    if state and state.get("remote_port") == port and _alive(state):
        local = int(state["local_port"])
    else:
        if state:
            disconnect(cfg.out, h.alias)
        fwd = Forward(h, port, cfg.out / "hosts" / f"{h.alias}.forward.log", detached=persist).start()
        local = fwd.local_port
        if persist:
            import psutil
            _state_path(cfg.out, h.alias).parent.mkdir(parents=True, exist_ok=True)
            _state_path(cfg.out, h.alias).write_text(json.dumps({
                "pid": fwd.proc.pid, "created": psutil.Process(fwd.proc.pid).create_time(), "local_port": local,
                "remote_port": port}) + "\n", encoding="utf-8")
            fwd = None                                  # it outlives this process: not ours to close
    client = Client(local, name, token)
    try:
        health = client.get("/v1/health")
    except DaemonError:
        client.close()
        if fwd is not None:
            fwd.close()
        elif persist or state:
            disconnect(cfg.out, h.alias)
        raise
    if health.get("name") != "lawleand":
        client.close()
        raise RemoteError(f"{h.alias}: the port answered, but not as a lawleand")
    _cleanups.append(client.close)
    return Remote(h, client, local, port, token, health, fwd)


def check_commit(h: hosts.Host, health: dict, allow: bool) -> None:
    """Refuse to submit when this checkout and the host's differ, unless told to go on."""
    try:
        local = runs.code_info()["commit"]
    except runs.RunError:
        local = "unknown"
    there = health.get("commit") or "unknown"
    if local != there and not allow:
        raise RemoteError(f"the code differs: this checkout is at {local[:12]}, {h.alias} is at {there[:12]}; "
                          "update one of them, or pass --allow-commit-mismatch to submit anyway")


def connect(cfg, alias: str, name: str = "cli", *, start=None, check: bool = False, allow_mismatch: bool = False,
            persist: bool = False) -> Remote:
    """The daemon of ``alias``. ``start`` is a function that asks whether to start one (None: never start).
    ``check`` compares the commits (for commands that submit work)."""
    h = hosts.get(cfg.workspace, alias)
    info = read_info(h)
    remote = None
    if info:
        try:
            remote = _attach(cfg, h, info, name, persist)
        except RemoteError:
            raise
        except DaemonError:
            pass                                        # a stale daemon.json: nothing answers on that port
    if remote is None:
        if start is None or not start(f"No daemon is running on {h.alias}. Start one there?"):
            raise NoDaemon(f"no daemon runs on {h.alias} (start one with `lawlean-cli daemon start --host {h.alias}`, "
                              "or run the command without --job to run it there directly)")
        remote = _start_and_attach(cfg, h, name, persist, info)
    if check:
        try:
            check_commit(h, remote.health, allow_mismatch)
        except RemoteError:
            remote.close()
            raise
    return remote


def start_daemon(h: hosts.Host) -> None:
    r = run(h, [*remote_env(h), *shlex.split(h.daemon), "--detach"], timeout=120)
    if r.returncode != 0:
        raise RemoteError(f"{h.alias}: starting the daemon failed: "
                          f"{h.redact(r.stderr.decode('utf-8', 'replace').strip())[-400:]}")


def _start_and_attach(cfg, h: hosts.Host, name: str, persist: bool, before: dict | None) -> Remote:
    start_daemon(h)
    deadline = time.monotonic() + 60
    last: Exception | None = None
    while time.monotonic() < deadline:
        info = read_info(h)
        if info and info != before:
            try:
                return _attach(cfg, h, info, name, persist)
            except DaemonError as e:
                last = e
        time.sleep(0.5)
    raise RemoteError(f"{h.alias}: the daemon was started but does not answer" + (f" ({last})" if last else ""))


# ---------- pulling a run ----------

TERMINAL = ("succeeded", "failed", "cancelled", "interrupted")


def _safe_rel(rel: str) -> Path:
    """A file name the host sent, as a path below the run directory (the daemon's own path rules, plus our own files)."""
    from .app import safe_parts
    from .manager import ApiError
    try:
        parts = safe_parts(str(rel))
    except ApiError:
        parts = None
    if parts is None or (len(parts) == 1 and parts[0].lower() in OWN_FILES):
        raise RemoteError(f"the host named an unsafe file path: {rel!r}")
    return Path(*parts)


def _download(client: Client, run_id: str, rel: str, dest: Path, size: int) -> None:
    """One file, resumable: bytes arrive in ``dest.part`` and the file appears when it is complete."""
    if dest.is_file() and dest.stat().st_size == size:
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_name(dest.name + ".part")
    have = part.stat().st_size if part.is_file() else 0
    if have > size:
        part.unlink()
        have = 0
    url = f"/v1/runs/{run_id}/files/{quote(rel)}"
    if have < size or size == 0:
        headers = {"Range": f"bytes={have}-"} if have else {}
        try:
            with client.http.stream("GET", url, headers=headers) as r:
                if r.status_code >= 400:
                    raise RemoteError(f"the host refused {rel}: HTTP {r.status_code}")
                if have and r.status_code != 206:       # the host sent it all again: start over
                    have = 0
                with part.open("ab" if have else "wb") as fh:
                    for chunk in r.iter_bytes(1 << 20):
                        fh.write(chunk)
        except httpx.HTTPError as e:
            raise RemoteError(f"the transfer of {rel} broke off ({type(e).__name__}); run the pull again to resume") from None
    if part.stat().st_size != size:
        raise RemoteError(f"{rel}: got {part.stat().st_size} of {size} bytes; run the pull again to resume")
    part.replace(dest)


def pull_run(cfg, remote: Remote, run_id: str, say=lambda text: None) -> dict:
    """Copy run ``run_id`` of the host into ``out/runs/``: the manifest first, then every output and log. Safe to repeat: finished
    files are kept, a broken transfer resumes. The local manifest says it was pulled, from which profile, and whether it is complete."""
    from .app import DEVICES
    if not RUN_ID.fullmatch(run_id) or DEVICES.match(run_id):
        raise RemoteError(f"{run_id!r} is not a run id")
    client, h = remote.client, remote.host
    m = client.get(f"/v1/runs/{run_id}")
    if m.get("run_id") != run_id:
        raise RemoteError(f"{h.alias} answered with the manifest of another run")
    if m.get("origin") == "imported":
        raise RemoteError(f"{run_id} is a by-reference import on {h.alias}; pull the run it points at")
    if m.get("status") not in TERMINAL:
        raise RemoteError(f"{run_id} is {m.get('status')} on {h.alias}; pull it when it has ended")
    dest = cfg.out / "runs" / run_id
    mine = runs.read(dest / "manifest.json", cfg.workspace)
    if mine and not mine.m.get("pulled"):
        raise RemoteError(f"{run_id} exists here and was not pulled; it is not overwritten")
    stamp = {"profile": h.profile or "remote", "at": runs.now(), "complete": False}
    local = {**m, "host": h.profile or "remote", "pulled": stamp}
    (dest / "logs").mkdir(parents=True, exist_ok=True)
    run = runs.Run(dest, local, dest)
    run.save()                                          # the manifest first: a half-pulled run is visible as such
    say(f"manifest of {run_id} written")
    items = client.get(f"/v1/runs/{run_id}/files")["items"]
    sha = {o["path"]: o.get("sha256") for o in m.get("outputs", []) if not o["path"].endswith("/")}
    total = sum(int(i["bytes"]) for i in items)
    done = 0
    for it in items:
        rel = _safe_rel(it["path"])
        _download(client, run_id, it["path"], dest / rel, int(it["bytes"]))
        want = sha.get(it["path"])
        if want and runs.sha256_file(dest / rel) != want:
            (dest / rel).unlink()
            raise RemoteError(f"{it['path']}: the copy does not match the checksum of the manifest; run the pull again")
        done += int(it["bytes"])
        say(f"{it['path']} ({done}/{total} bytes)")
    local["pulled"] = {**stamp, "complete": True, "files": len(items), "bytes": total}
    run.m = local
    run.save()
    return {"run_id": run_id, "files": len(items), "bytes": total, "profile": stamp["profile"]}
