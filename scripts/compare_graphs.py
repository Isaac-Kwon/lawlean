#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Compare two stage-02 graph runs (review candidates, not errors).

  python scripts/compare_graphs.py --old <graph run> --new <graph run> [--out <workspace>/out/runs] [--to DIR]
                                   [--seed 0] [-q | -v] [--no-tui]

Writes a run directory (stage graph-compare) with report.md, counts.json, changes.jsonl (every edge the two runs
place or resolve differently) and samples.jsonl (seeded, per class of change, for hand checking). Labels in
lawlean/verify/labels/compare.jsonl are matched to the rows and fill the report's precision columns; rerun after
labelling. Progress shows as bars on a terminal and as plain lines otherwise.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lawlean.llmops import runs  # noqa: E402
from lawlean.llmops.lawgo_net import write_json, write_jsonl  # noqa: E402
from lawlean.platform import log, runfiles  # noqa: E402
from lawlean.verify import compare  # noqa: E402

STAGE = "graph-compare"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ws = runs.workspace()
    ap.add_argument("--old", required=True, type=Path)
    ap.add_argument("--new", required=True, type=Path)
    ap.add_argument("--out", type=Path, default=ws / "out" / "runs")
    ap.add_argument("--to", type=Path, help="write into this directory instead of a new run directory")
    ap.add_argument("--seed", type=int, default=0)
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    with runfiles.Views(ws, args.to) as views:
        args.old = views.graph(args.old, required=("edges.jsonl", "law_nodes.csv"))
        args.new = views.graph(args.new, required=("edges.jsonl", "law_nodes.csv", "units.jsonl"))
        return compare_runs(args)


def compare_runs(args) -> int:
    track = lambda xs, d: log.track(xs, desc=d)  # noqa: E731
    res = compare.compare(args.old, args.new, seed=args.seed, track=track)
    log.say(1, f"{len(res['rows'])} changed edges; reading the texts of {len(res['picked'])} samples")
    compare.attach_text(res["picked"], args.new / "units.jsonl")
    labels = compare.read_labels()
    rd = args.to or runs.new_run_dir(args.out, STAGE)
    rd.mkdir(parents=True, exist_ok=True)
    (rd / "report.md").write_text("\n".join(compare.report(res, args.old.name, args.new.name, labels)) + "\n",
                                  encoding="utf-8", newline="\n")
    outputs = [rd / "report.md",
               write_json(rd / "counts.json", {"counts": res["counts"], "classes": res["classes"],
                                               "parents": res["parents"]}),
               write_jsonl(rd / "changes.jsonl", res["rows"]), write_jsonl(rd / "samples.jsonl", res["picked"])]
    inputs = [p for g in (args.old, args.new) for p in (g / "edges.jsonl", g / "law_nodes.csv")]
    inputs += [compare.LABELS] if compare.LABELS.exists() else []
    runs.write_manifest(rd, STAGE, params={"old": str(runfiles.real(args.old)), "new": str(runfiles.real(args.new)), "seed": args.seed},
                        inputs=[{"file": p.as_posix(), "sha256": runs.sha256(p)} for p in map(runfiles.real, inputs)], outputs=outputs)
    print(rd)
    print(json.dumps(dict(res["classes"].most_common()), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
