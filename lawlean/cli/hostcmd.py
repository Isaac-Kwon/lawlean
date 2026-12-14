# SPDX-License-Identifier: Apache-2.0
"""``--host``: the daemon-backed commands against a remote host over SSH, and the commands about hosts themselves
(``host list|connect|disconnect``, ``runs pull``, ``validate``, ``jobs logs|watch``). The transport is lawlean/daemon/remote.py."""
from __future__ import annotations

import json
import os
import sys
import time
from types import SimpleNamespace

from lawlean.daemon import remote
from lawlean.daemon.client import DaemonError
from lawlean.platform import executor, hosts

HOST_HELP = "run against the daemon of this remote host (alias of hosts.local.toml; `local` is this computer; default LAWLEAN_HOST)"
COMMIT_HELP = "submit although this checkout and the host's differ in commit"


def add_host(p, submit: bool = False) -> None:
    p.add_argument("--host", metavar="ALIAS", help=HOST_HELP)
    if submit:
        p.add_argument("--allow-commit-mismatch", action="store_true", help=COMMIT_HELP)


def host_of(a) -> str | None:
    """The alias a command goes to, None for this computer."""
    alias = getattr(a, "host", None) or os.environ.get("LAWLEAN_HOST") or None
    return None if alias in (None, "", hosts.LOCAL) else alias


def client_for(cfg, a, start: bool = True, submit: bool = False):
    """The client of the remote daemon of ``a.host``; the forward closes when the command ends (``remote.close_all``)."""
    return remote.connect(cfg, host_of(a), "cli", start=remote.ask_on_terminal if start else None, check=submit,
                          allow_mismatch=getattr(a, "allow_commit_mismatch", False)).client


def lookup_of(client):
    """``job_requests`` looks runs up by id: on a host, through its daemon."""
    return lambda ref: SimpleNamespace(id=ref, m=client.get(f"/v1/runs/{ref}"))


# ---------- the commands of a host ----------

def cmd_host_list(cfg, a) -> int:
    rows = []
    for h in hosts.load(cfg.workspace).values():
        state = remote.load_state(cfg.out, h.alias)
        up = bool(state and remote._alive(state))
        rows.append({"alias": h.alias, "profile": h.profile, "forward": "open" if up else "closed",
                     **({"local_port": state["local_port"]} if up else {})})
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return 0
    if not rows:
        print("(no hosts defined: add [hosts.NAME] to hosts.local.toml in the workspace)", file=sys.stderr)
    for r in rows:
        print(f"{r['alias']}\t{r['profile'] or '-'}\t{r['forward']}" + (f"\t{r['local_port']}" if "local_port" in r else ""))
    return 0


def cmd_host_connect(cfg, a) -> int:
    """Open (or find) the forward to the daemon of a host and leave it open; print where it is. The token is in the output
    only when asked for (--json), for a program that talks to the daemon (the GUI's main process); keep it in memory."""
    r = remote.connect(cfg, a.alias, "cli", start=remote.ask_on_terminal if not a.no_start else None, persist=True)
    doc = {"alias": r.host.alias, "profile": r.host.profile, "port": r.local_port, "url": f"http://127.0.0.1:{r.local_port}",
           "token": r.token, "commit": r.health.get("commit"), "version": r.health.get("version"),
           "api_version": r.health.get("api_version")}
    if a.json:
        print(json.dumps(doc, ensure_ascii=False, indent=1))
    else:
        print(f"{doc['alias']}: forward on {doc['url']} (close it with `lawlean-cli host disconnect {doc['alias']}`)")
    return 0


def cmd_host_disconnect(cfg, a) -> int:
    hosts.get(cfg.workspace, a.alias)
    print("closed" if remote.disconnect(cfg.out, a.alias) else "no forward was open")
    return 0


# ---------- runs and jobs of a host ----------

def cmd_runs_ls_remote(cfg, a) -> int:
    from lawlean.cli.main import table
    client = client_for(cfg, a, start=False)
    q = "/v1/runs?limit=200" + (f"&stage={a.stage}" if a.stage else "")
    items = client.get(q)["items"]
    table([(r["run_id"], r["status"], r["origin"], "*" if r.get("current") else "", r["created_at"]) for r in items],
          ("run_id", "status", "origin", "cur", "created"))
    return 0


def cmd_runs_show_remote(cfg, a) -> int:
    from lawlean.platform import runs
    print(runs.dumps(client_for(cfg, a, start=False).get(f"/v1/runs/{a.run}")), end="")
    return 0


def cmd_runs_pull(cfg, a) -> int:
    if host_of(a) is None:
        raise executor.StageError("runs pull needs --host ALIAS (or LAWLEAN_HOST)")
    r = remote.connect(cfg, host_of(a), "cli", start=None)
    done = remote.pull_run(cfg, r, a.run, say=lambda t: print(t, file=sys.stderr) if not a.quiet else None)
    if a.json:
        print(json.dumps(done, ensure_ascii=False, indent=1))
    else:
        print(f"{done['run_id']}: {done['files']} files, {done['bytes']} bytes from {done['profile']} into out/runs/")
    return 0


def cmd_validate(cfg, a) -> int:
    """Pull the run (--host), check it here and write a validation run. Exit 1 when any check differs."""
    from lawlean.platform import validate
    if a.workers < 1:
        raise executor.StageError("--workers must be at least 1")
    rem = remote.connect(cfg, host_of(a), "cli", start=None) if host_of(a) else None
    argv = [a.run, *(["--lean-build"] if a.lean_build else [])]
    doc = validate.validate(cfg, a.run, rem, lean_build=a.lean_build, workers=a.workers, plain=a.plain or a.json, quiet=a.quiet,
                            argv=argv)
    if a.json:
        print(json.dumps(doc, ensure_ascii=False, indent=1))
    else:
        for c in doc["checks"]:
            print(f"{c['status']:8}{c['id']:16}{c['note']}")
            for d in c["details"][:5]:
                print(f"{'':10}{d}")
            if c["n_details"] > 5:
                print(f"{'':10}… {c['n_details'] - 5} more in the report")
        s = doc["summary"]
        print(f"{doc['run']}: {s['ok']} ok, {s['differs']} differ, {s['not_run']} not run")
        print(f"report: out/runs/{doc['validation_run']}/report.md")
    return 1 if doc["summary"]["differs"] else 0


def cmd_choices_remote(cfg, a, over: dict) -> dict:
    """The answer of ``/v1/cli/choices`` of the host for ``choices GROUP COMMAND OPTION``."""
    from urllib.parse import urlencode
    client = client_for(cfg, a, start=False)
    q = {"group": a.group, "command": a.name, "option": a.option, "limit": a.limit or 1000, **over}
    if a.filter:
        q["filter"] = a.filter
    return client.get("/v1/cli/choices?" + urlencode(q))


TERMINAL = ("succeeded", "failed", "cancelled", "interrupted")


def cmd_jobs_logs(cfg, a) -> int:
    from lawlean.cli.main import _target
    client = _target(cfg, a, start=False)
    offset = 0
    out = sys.stdout.buffer
    while True:
        job = client.get(f"/v1/jobs/{a.job}")
        if not job.get("run_id"):
            if not a.follow or job["status"] in TERMINAL:
                raise executor.StageError(f"job {a.job} has no run ({job['status']}); there is no log yet")
            time.sleep(1.0)
            continue
        try:
            r = client.http.get(f"/v1/runs/{job['run_id']}/files/logs/stage.log", headers={"Range": f"bytes={offset}-"})
        except Exception as e:  # noqa: BLE001
            raise DaemonError(f"daemon not reachable: {e}") from None
        if r.status_code in (200, 206):
            data = r.content if r.status_code == 206 or offset == 0 else r.content[offset:]
            if data:
                out.write(data)
                out.flush()
                offset += len(data)
        elif r.status_code == 416:
            pass                                           # nothing new yet
        elif r.status_code != 404:
            raise DaemonError(f"HTTP {r.status_code} reading the log")
        if not a.follow or job["status"] in TERMINAL:
            if r.status_code == 404 and not offset:
                print("(no log yet)", file=sys.stderr)
            return 0
        time.sleep(1.0)
