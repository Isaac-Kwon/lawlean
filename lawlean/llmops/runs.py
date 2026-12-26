# SPDX-License-Identifier: Apache-2.0
"""Run directories and manifests under <workspace>/out/runs (PLAN §1.3, schema lawlean.run/v1)."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import secrets
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]      # repo (or worktree) root


def workspace(start: Path = ROOT) -> Path:
    """LAWLEAN_WORKSPACE when set (a platform job runs in that workspace, wherever the code is checked out); else the first
    parent holding data/legalize-kr (main checkout and .wt/ worktrees alike); else the repo's parent."""
    env = os.environ.get("LAWLEAN_WORKSPACE")
    if env:
        return Path(env)
    for p in start.parents:
        if (p / "data" / "legalize-kr").is_dir():
            return p
    return start.parent


def new_run_dir(runs: Path, stage: str) -> Path:
    d = Path(runs) / f"{dt.datetime.now():%Y%m%d-%H%M%S}-{stage}-{secrets.token_hex(2)}"
    d.mkdir(parents=True, exist_ok=False)
    return d


def latest_run_dir(runs: Path, stage: str) -> Path | None:
    """Newest run directory of a stage (names start with the time stamp)."""
    hits = sorted(p for p in Path(runs).glob(f"*-{stage}-????") if p.is_dir())
    return hits[-1] if hits else None


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with Path(path).open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def code_commit() -> str:
    def git(*a: str) -> str:
        r = subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)
        return r.stdout.strip()
    c = git("rev-parse", "HEAD")
    return c + ("+dirty" if c and git("status", "--porcelain", "--untracked-files=no") else "")


def write_manifest(rd: Path, stage: str, *, params: dict, inputs: list, outputs: list, status: str = "ok",
                   model: str = "") -> Path:
    """One manifest per run directory; later commands on the same run are appended under "history"."""
    lock = ROOT / "corpus.lock.json"
    p = rd / "manifest.json"
    old = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    history = old.pop("history", [])
    if old:
        history.append(old)
    m = {"schema": "lawlean.run/v1", "run_id": rd.name, "stage": stage, "stage_id": stage, "status": status,
         "updated": dt.datetime.now().astimezone().isoformat(timespec="seconds"),
         "code_commit": code_commit(), "model": model, "params": params, "inputs": inputs,
         "corpus_lock_sha256": sha256(lock) if lock.exists() else None,
         "outputs": [{"file": Path(f).relative_to(rd).as_posix(), "sha256": sha256(f)} for f in outputs],
         "history": history}
    p.write_text(json.dumps(m, ensure_ascii=False, indent=1), encoding="utf-8")
    return p
