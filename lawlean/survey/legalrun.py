# SPDX-License-Identifier: Apache-2.0
"""Stage 03d (statute-specific structures: periods, deeming, 준용, 경과규정, 헌법재판소 annotations) on an adopted graph run.

The executor cannot take the graph run `g74a` as an input (its manifest was written outside the executor), so this
subcommand does what the executor does: the graph run's files are hard-linked into a new run, scripts/03d_legal_checks.py
runs there unchanged, and the run lists every input file with its sha256. PA8 reads `legal/periods.jsonl`.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from lawlean.quality import runio

from .common import Ctx

GRAPH_FILES = ("units.jsonl", "edges.jsonl", "terms.jsonl", "term_uses.jsonl", "law_edges.csv")
GRAPH_DIRS = ("parsed",)
OUTPUTS = ("periods.jsonl", "mutatis.jsonl", "deeming.jsonl", "transitional.jsonl", "cc_decisions.jsonl",
           "term_scope_conflicts.csv", "ultra_vires.csv", "summary.md")


def _link(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


def run(ctx: Ctx, life) -> dict:
    work = life.dir
    for name in ("laws.jsonl", *GRAPH_FILES):
        _link(ctx.graph / name, work / name)
    for d in GRAPH_DIRS:
        for f in sorted((ctx.graph / d).iterdir()):
            _link(f, work / d / f.name)
    ctx.progress("03d")
    repo = runio.workspace() / "data" / "legalize-kr"
    script = Path(__file__).resolve().parents[2] / "scripts" / "03d_legal_checks.py"
    env = {**os.environ, "PYTHONUTF8": "1"}
    r = subprocess.run([sys.executable, str(script), "--out", str(work), "--repo", str(repo)], env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    (work / "03d.log").write_text((r.stdout or "") + (r.stderr or ""), encoding="utf-8")
    if r.returncode:
        raise RuntimeError(f"03d_legal_checks failed ({r.returncode}); see 03d.log in {work}")
    counts = {}
    for n in OUTPUTS:
        p = life.out(f"legal/{n}", "analysis")
        if p.is_file() and p.suffix == ".jsonl":
            counts[n.split(".")[0]] = sum(1 for _ in p.open(encoding="utf-8"))
    life.out("03d.log", "log")
    life.counts = counts
    return counts
