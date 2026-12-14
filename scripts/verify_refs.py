#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the graph's article references (review candidates, not errors).

  python scripts/verify_refs.py --graph <graph run> [--cache <data>/collection/lawgo-api] [--network RUN]
                                [--out <workspace>/out/runs] [--to DIR] [--workers 4] [--seed 0] [--broken-csv broken_refs.csv]
                                [--snapshot FILE] [--no-tui]

Cross-law article citations are compared with law.go.kr (the API network is rebuilt from the response cache, so
answers collected since the last run are picked up; the API is never called). References inside one law are
checked by independent rules, and reference-like text without an edge is listed. The run directory holds
report.md, counts.json, the rows (*.jsonl) and seeded samples for hand checking (samples/*.jsonl). Hand labels in
lawlean/verify/labels/*.jsonl are matched to the rows and give the precision figures of the report; the 208 labels of
broken.jsonl (G7) say whether each audited broken-reference row is still flagged.
Terminal view: p pause, r resume, + / - workers, q stop; plain lines when not a terminal.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lawlean.llmops import runs  # noqa: E402
from lawlean.platform import log, runfiles  # noqa: E402
from lawlean.verify import dash, run  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ws = runs.workspace()
    ap.add_argument("--graph", required=True, type=Path, help="stage 02 run directory")
    ap.add_argument("--cache", type=Path, default=ws / "data" / "collection" / "lawgo-api")
    ap.add_argument("--network", type=Path, help="use this lawgo-network run instead of rebuilding from the cache")
    ap.add_argument("--out", type=Path, default=ws / "out" / "runs")
    ap.add_argument("--to", type=Path, help="write into this directory instead of a new run directory")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--broken-csv", type=Path, help="analysis/broken_refs.csv of the matching 03 run: adds precision per grade")
    ap.add_argument("--snapshot", type=Path, help="read only the cache files this list names (default: the graph's "
                                                     "lawgo_snapshot.jsonl if it has one)")
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    with runfiles.Views(ws, args.to) as views, dash.Dash("verify_refs", tui=not args.no_tui, workers=args.workers) as view:
        args.graph = views.graph(args.graph, required=("laws.jsonl", "units.jsonl", "edges.jsonl", "law_edges.csv"))
        if args.network:
            args.network = views.run(args.network, required=("edges.jsonl", "covered.json"), subdirs=("network", "tool"))
        if args.broken_csv and args.broken_csv.is_dir():
            args.broken_csv = runfiles.find_file(args.broken_csv, "analysis/broken_refs.csv")
        try:
            rd = run.run(args.graph, args.cache, args.out, view, network=args.network, to=args.to, seed=args.seed,
                         broken_csv=args.broken_csv, snapshot=args.snapshot)
        except (dash.Stopped, KeyboardInterrupt):
            view.log("stopped; nothing written")
            return 130
    print(rd)
    return 0


if __name__ == "__main__":
    sys.exit(main())
