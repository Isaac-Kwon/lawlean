# SPDX-License-Identifier: Apache-2.0
"""Minimal `lawlean.run/v1` manifest for the Lean tools (docs/contracts/run.md); the shared run library may replace it."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import secrets
import subprocess
import sys
from pathlib import Path

from .header import CORPUS, ROOT, lock


def _git(*args: str) -> str:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True,
                          encoding="utf-8", check=True).stdout.strip()


def workspace() -> Path:
    """Directory that holds the main checkout (also when ROOT is a .wt/ worktree)."""
    common = Path(_git("rev-parse", "--git-common-dir"))
    return (common if common.is_absolute() else ROOT / common).resolve().parent.parent


def relpath(p: Path) -> str:
    p = p.resolve()
    for base, prefix in ((ROOT, "lawlean/"), (workspace(), "")):
        if p.is_relative_to(base):
            return prefix + p.relative_to(base).as_posix()
    return f"external/{p.name}"


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def now() -> str:
    return dt.datetime.now().astimezone().isoformat(timespec="seconds")


def write_text(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


class Run:
    """Creates out/runs/<run_id>/ (or `out`), then `finish()` writes manifest.json."""

    def __init__(self, stage: str, out: str | None = None):
        self.stage, self.started = stage, now()
        if out:
            self.dir = Path(out).resolve()
            self.id = self.dir.name
        else:
            self.id = f"{dt.datetime.now():%Y%m%d-%H%M%S}-{stage}-{secrets.token_hex(2)}"
            self.dir = workspace() / "out" / "runs" / self.id
        self.dir.mkdir(parents=True, exist_ok=True)

    def finish(self, inputs: list[Path], outputs: list[tuple[Path, str]], params: dict, counts: dict | None = None):
        lk = lock()
        data = (ROOT / "corpus.lock.json").read_bytes().replace(b"\r\n", b"\n")
        man = {
            "schema": "lawlean.run/v1", "run_id": self.id, "stage": {"id": self.stage, "version": 1},
            "origin": "executed", "status": "succeeded",
            "created_at": self.started, "started_at": self.started, "ended_at": now(),
            "command": ["python", *[Path(sys.argv[0]).name], *sys.argv[1:]],
            "inputs": [{"type": "file", "file": relpath(p), "sha256": sha256(p)} for p in inputs],
            "corpus": {"lock_sha256": hashlib.sha256(data).hexdigest(),
                       "pins": [{"name": c["name"], "commit": c["commit"]} for c in lk["corpora"]
                                if c["name"] == CORPUS["L"]]},
            "params": params,
            "code": {"repo": "lawlean", "commit": _git("rev-parse", "HEAD"),
                     "dirty": bool(_git("status", "--porcelain", "--untracked-files=no"))},
            "model": None,
            "outputs": [{"path": p.resolve().relative_to(self.dir).as_posix(), "artifact": kind,
                         "sha256": sha256(p), "bytes": p.stat().st_size} for p, kind in outputs],
            "parent_runs": [],
        }
        if counts:
            man["counts"] = counts
        write_text(self.dir / "manifest.json", json.dumps(man, ensure_ascii=False, indent=2) + "\n")
