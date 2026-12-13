#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Writes fixtures/runs/lawmap-a and lawmap-b: the `lawmap.json` of two runs of the lawmap stage (MP4, run diff).

Both documents are written by the stage itself (lane D's `lawlean.lawmap`), from the tiny graph of
make-analyses-fixtures.py. Run B differs from run A by a changed input: one reference is removed, two are added, one
law gets another defect and one loses its defect, so that the diff shows added and removed edges and changed findings.

    PYTHONUTF8=1 PYTHONDONTWRITEBYTECODE=1 py app/data/scripts/make-run-fixtures.py --src <lawlean checkout with the lawmap stage>

Needs lane D's lawmap stage until lane D is merged into main (see fixtures/README.md); without it the script stops
with a message.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE.parent / "fixtures" / "runs"


def load_generator():
    spec = importlib.util.spec_from_file_location("analyses_fixtures", HERE / "make-analyses-fixtures.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def code_state(src: Path) -> tuple[str, bool]:
    """The commit of the lawlean source the stage ran from, and whether tracked files differ from it. The fixtures'
    own directory is left out, so regenerating them does not make the source look dirty."""
    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(src), *args], capture_output=True, text=True, check=True).stdout.strip()
    try:
        return git("rev-parse", "HEAD"), bool(git("status", "--porcelain", "--untracked-files=no", "--", ".", ":(exclude)app/data/fixtures"))
    except (OSError, subprocess.CalledProcessError):
        raise SystemExit(f"error: {src} is not a git checkout, so the code commit of the fixtures cannot be recorded")


def build(g, name: str, src: Path) -> None:
    tmp = Path(tempfile.mkdtemp(prefix="lawlean-run-fixtures-"))
    try:
        runs = g.make_inputs(tmp)
        doc = g.lawmap_run(tmp, runs, src)
        # the real commit of the source that ran the stage (the analyses generator passes the placeholder "fixture")
        doc["run"]["code_commit"], doc["run"]["code_dirty"] = code_state(src)
        target = OUT / name
        shutil.rmtree(target, ignore_errors=True)
        target.mkdir(parents=True)
        (target / "lawmap.json").write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
        print(f"wrote {target / 'lawmap.json'}: {len(doc['nodes'])} laws, {len(doc['edges'])} edges")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", type=Path, default=HERE.parents[2], help="lawlean checkout holding the lawmap stage")
    a = ap.parse_args()
    src = a.src.resolve()
    if not (src / "lawlean" / "lawmap" / "stage.py").is_file():
        print(f"error: {src} has no lawlean/lawmap/stage.py. Regenerating these fixtures needs lane D's lawmap stage, which is not "
              "in this checkout until lane D is merged into main. Pass --src <lane D checkout>.", file=sys.stderr)
        return 2
    sys.path.insert(0, str(src))
    g = load_generator()
    build(g, "lawmap-a", src)
    # run B: another input
    g.REFS = {k: list(v) for k, v in g.REFS.items()}
    g.REFS["L900013"] = []                      # one reference removed
    g.REFS["L900022"] = ["L900020", "L900010"]  # one added (to a law of another domain)
    g.REFS["L900014"] = ["L900010", "L900012", "L011357"]  # one added
    g.DEFECTS = [d for d in g.DEFECTS if d != ("L900013", "T5")] + [("L900022", "N1"), ("L900010", "N8")]
    build(g, "lawmap-b", src)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
