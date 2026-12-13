#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check that every input corpus is checked out at its pinned commit (corpus.lock.json).

  python scripts/dev/check_pins.py                     # corpora under data/<name> of the workspace
  python scripts/dev/check_pins.py --data D:/data      # other location
  python scripts/dev/check_pins.py --tree              # also require a clean working tree (slow on ordinance-kr)

Exit 0 when every corpus matches, 1 otherwise. Stages call this before running (PLAN S0.7).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def default_data() -> Path:
    """data/ beside the checkout; from a worktree (.wt/<name>) the workspace one further up."""
    return next((p / "data" for p in ROOT.parents if (p / "data" / "legalize-kr").is_dir()), ROOT.parent / "data")


def git(repo: Path, *args: str) -> str:
    r = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, encoding="utf-8")
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or f"git {' '.join(args)} failed")
    return r.stdout


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--lock", type=Path, default=ROOT / "corpus.lock.json")
    ap.add_argument("--data", type=Path, default=default_data())
    ap.add_argument("--tree", action="store_true", help="also require `git status` to be clean")
    a = ap.parse_args()
    lock = json.loads(a.lock.read_text(encoding="utf-8"))
    bad = 0
    for c in lock["corpora"]:
        repo = a.data / c["name"]
        if not (repo / ".git").exists():
            print(f"MISSING  {c['name']}: {repo}")
            bad += 1
            continue
        try:
            head = git(repo, "rev-parse", "HEAD").strip()
            dirty = git(repo, "status", "--porcelain", "--untracked-files=no").strip() if a.tree else ""
        except RuntimeError as e:
            print(f"ERROR    {c['name']}: {e}")
            bad += 1
            continue
        if head != c["commit"]:
            print(f"MISMATCH {c['name']}: HEAD {head[:12]} != pin {c['commit'][:12]}")
            bad += 1
        elif dirty:
            n = len(dirty.splitlines())
            print(f"DIRTY    {c['name']}: {n} changed/missing tracked files")
            bad += 1
        else:
            print(f"OK       {c['name']} @ {head[:12]}" + (" (tree clean)" if a.tree else ""))
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
