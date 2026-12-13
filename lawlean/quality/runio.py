# SPDX-License-Identifier: Apache-2.0
"""Run directories and manifests for lane Q outputs (PLAN §0.2, §1.3), plus corpus pin lookup.

Outputs go to <workspace>/out/runs/<YYYYMMDD-HHMMSS>-<stage>-<4hex>/ with a manifest.json. The workspace is
the first parent directory that holds data/legalize-kr, or $LAWLEAN_WORKSPACE. The manifest follows the
fields named in PLAN C1.1; switch to the platform run library (P2.3) once it exists.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import secrets
import subprocess
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
CORPORA = ("legalize-kr", "admrule-kr", "ordinance-kr")


def workspace() -> Path:
    env = os.environ.get("LAWLEAN_WORKSPACE")
    if env:
        return Path(env)
    for p in (ROOT, *ROOT.parents):
        if (p / "data" / "legalize-kr").is_dir():
            return p
    return ROOT.parent


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or f"git {' '.join(args)} failed")
    return r.stdout.strip()


def pins(data: Path, names: tuple[str, ...] = CORPORA, lock: Path | None = None) -> dict[str, dict]:
    """Per corpus: the pinned commit, the checkout HEAD, and whether the pinned commit is present.
    Readers that take content from git objects at the pin stay correct even if a checkout has moved; a moved
    HEAD is still reported so the maintainer can restore it. Raises if a pinned commit is not in the clone."""
    lock = lock or ROOT / "corpus.lock.json"
    pinned = {c["name"]: c["commit"] for c in json.loads(lock.read_text(encoding="utf-8"))["corpora"]}
    out = {}
    for n in names:
        git(data / n, "cat-file", "-e", pinned[n] + "^{commit}")
        head = git(data / n, "rev-parse", "HEAD")
        out[n] = {"pin": pinned[n], "head": head, "head_matches_pin": head == pinned[n]}
    return out


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


class Run:
    """with Run("q1-dates", params=…) as run: write files under run.dir; manifest.json is written on exit."""

    def __init__(self, stage: str, params: dict | None = None, inputs: list[Path] | None = None,
                 corpora: dict[str, dict] | None = None, root: Path | None = None) -> None:
        now = dt.datetime.now()
        self.run_id = f"{now:%Y%m%d-%H%M%S}-{stage}-{secrets.token_hex(2)}"
        self.dir = (root or workspace() / "out" / "runs") / self.run_id
        self.dir.mkdir(parents=True)
        self.stage, self.params = stage, params or {}
        self.inputs = [Path(p) for p in inputs or []]
        self.corpora = corpora or {}
        self.started = now.isoformat(timespec="seconds")
        self.stats: dict[str, Any] = {}

    def __enter__(self) -> "Run":
        return self

    def __exit__(self, et, ev, tb) -> None:
        self.write("failed" if et else "ok")

    def write(self, status: str) -> None:
        try:
            commit = git(ROOT, "rev-parse", "HEAD")
            dirty = bool(git(ROOT, "status", "--porcelain", "--untracked-files=no"))
        except (RuntimeError, OSError):
            commit, dirty = "", False
        lock = ROOT / "corpus.lock.json"
        m = {
            "schema": "lawlean.run/v1", "run_id": self.run_id, "stage": self.stage, "stage_id": self.stage, "status": status,
            "started": self.started, "finished": dt.datetime.now().isoformat(timespec="seconds"),
            "inputs": [{"file": str(p), "sha256": sha256(p)} for p in self.inputs if p.is_file()],
            "corpus_pins": self.corpora, "corpus_lock_sha256": sha256(lock) if lock.is_file() else None,
            "params": self.params, "code_commit": commit, "code_dirty": dirty, "model": None,
            "outputs": [{"file": p.name, "sha256": sha256(p), "bytes": p.stat().st_size}
                        for p in sorted(self.dir.iterdir()) if p.is_file() and p.name != "manifest.json"],
            "stats": self.stats,
        }
        (self.dir / "manifest.json").write_text(json.dumps(m, ensure_ascii=False, indent=2), encoding="utf-8")
