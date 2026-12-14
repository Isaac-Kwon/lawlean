#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Extract by rule what needs no model: sanction records, admin-rule delegation edges, 준용 records, fixed
wordings, and rule-filled copies of model answers measured with the coverage gate. No LLM, no network. Every
record says it was made by rule; findings are review candidates, not errors.

  python scripts/extract_rules.py --graph <graph run> --gate <ml_gate run> --answers <recovery run>
      [--corpus DIR] [--ml DIR] [--cache DIR] [--admrule DIR] [--out <workspace>/out/runs] [--workers 6]
      [--seed 20261212] [--no-tui]

--corpus is the corpus the model answers were made from (laws.jsonl, parsed/). The run directory holds one jsonl
per record type, report.md, counts.json, filled.jsonl, gate_rows.jsonl and seeded samples (samples/*.jsonl);
hand labels in lawlean/extract/labels/*.jsonl give the precision figures.
Terminal view: p pause, r resume, + / - workers, q stop; plain lines when not a terminal.
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.extract import run  # noqa: E402
from lawlean.llmops import runs  # noqa: E402
from lawlean.platform import log, runfiles  # noqa: E402
from lawlean.verify import dash  # noqa: E402


def _ml_default(ws: Path) -> Path:
    """lawlean-ml is ml/ of this repository; a sibling lawlean-ml checkout is the fallback."""
    from lawlean.platform import mlpath
    return mlpath.ml_dir(ws) or ws / "lawlean-ml"


def main(argv: list[str] | None = None) -> int:
    ws = runs.workspace()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--graph", required=True, type=Path, help="stage 02 run directory")
    ap.add_argument("--gate", required=True, type=Path, help="ml_gate run (best.jsonl, articles.jsonl)")
    ap.add_argument("--answers", required=True, type=Path, help="batch recovery run")
    ap.add_argument("--name", default="haiku_laws", help="sym run inside <answers>/sym_run")
    ap.add_argument("--corpus", type=Path, default=ws / "lawlean" / "out")
    ap.add_argument("--ml", type=Path, default=_ml_default(ws))
    ap.add_argument("--cache", type=Path, default=ws / "data" / "collection" / "lawgo-api")
    ap.add_argument("--admrule", type=Path, default=ws / "data" / "admrule-kr")
    ap.add_argument("--out", type=Path, default=ws / "out" / "runs")
    ap.add_argument("--to", type=Path, help="write into this directory instead of a new run directory")
    ap.add_argument("--workers", type=int, default=min(6, os.cpu_count() or 1))
    ap.add_argument("--seed", type=int, default=20261212)
    ap.add_argument("--profile", default="local", help="compute profile name recorded in the manifest")
    log.add_args(ap)
    args = ap.parse_args(argv)
    log.setup(args)
    args.repo, args.workspace = ROOT, ws
    # recorded in the manifest: paths relative to the workspace
    args.argv = [a.replace(str(ws), "<W>") for a in (argv if argv is not None else sys.argv[1:])]
    with runfiles.Views(ws, args.to) as views, dash.Dash("extract_rules", tui=not args.no_tui, workers=args.workers) as view:
        resolve_args(args, views)
        try:
            rd = run.run(args, view)
        except (dash.Stopped, KeyboardInterrupt):
            view.log("stopped; the run directory is incomplete (no manifest)")
            return 130
    print(rd)
    return 0


def resolve_args(args, views: runfiles.Views) -> None:
    """Run arguments (id or directory) become directories holding the files the extraction reads."""
    args.graph = views.graph(args.graph, required=("laws.jsonl", "units.jsonl", "edges.jsonl", "parsed/"))
    args.gate = views.run(args.gate, required=("articles.jsonl", "best.jsonl"), subdirs=("tool", "gate"))
    answers = f"sym_run/{args.name}/answers.jsonl"
    args.answers = views.run(args.answers, required=(answers,), subdirs=("tool", "recover"),
                             alts={answers: ("answers.jsonl",)})          # a 13_sym_run run keeps them at its root
    if args.corpus != args.workspace / "lawlean" / "out":
        args.corpus = views.graph(args.corpus, required=("laws.jsonl", "parsed/"))


if __name__ == "__main__":
    sys.exit(main())
