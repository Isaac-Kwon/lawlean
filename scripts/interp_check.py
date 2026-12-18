#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Analyses of the collected official interpretations (no network, no model).

  python scripts/interp_check.py --item index --graph <graph run or directory> [--sample 30]

--item: index (E1 article-level interpretation index), findings (E2 review candidates on interpreted provisions),
questions (E3 interpretations for the open questions of a review sheet), stale (E5 interpretations the law has outrun),
bodies (E6 interpreting bodies against the ministries of the cited laws), bai (E8 audit-office pre-consulting opinions). Files a graph run does not hold itself (laws, units) are read from the run it was built from. Without --dest the
outputs go to a new run under <workspace>/out/runs/ with a manifest. Results are review candidates, not errors. Screen:
progress per phase and counts (q stops); status lines without a terminal, with --plain or LAWLEAN_TUI=0.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.interp import registry                                      # noqa: E402
from lawlean.interp.job import REFERENCE_DATE, IJob                      # noqa: E402
from lawlean.platform import runfiles                                    # noqa: E402
from lawlean.quality import runio                                        # noqa: E402
from lawlean.quality.stagerun import stage_run                           # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--item", required=True, choices=sorted(registry.BY_NAME), help="which analysis to run")
    ap.add_argument("--graph", required=True, help="graph run (id under out/runs or directory)")
    ap.add_argument("--data", type=Path, help="data directory; default: <workspace>/data")
    ap.add_argument("--dest", type=Path, help="write the outputs here instead of a new run")
    ap.add_argument("--cache", type=Path, help="law.go.kr cache; default: <data>/collection/lawgo-api")
    ap.add_argument("--snapshot", help="run id or directory whose list of cache files is read again")
    ap.add_argument("--date", default=REFERENCE_DATE, help="reference date, YYYY-MM-DD")
    ap.add_argument("--laws", action="append", help="restrict to this law (uid or title); repeat for several")
    ap.add_argument("--sample", type=int, default=0, help="seeded rows written to sample.jsonl")
    ap.add_argument("--settle", type=float, default=120.0, help="skip cache files written within this many seconds")
    ap.add_argument("--fields", help="interpretation fields the citations are read from, comma separated")
    ap.add_argument("--threshold", type=int, help="interpretations that make a provision contested (default 10)")
    ap.add_argument("--index", help="reuse the citations of an interpretation-index run (run id or directory)")
    ap.add_argument("--findings", action="append", help="run or file of review candidates to join; repeat for several")
    ap.add_argument("--questions", type=Path, help="review sheet with the open questions; default: pipa/REVIEW.md of the checkout")
    ap.add_argument("--top", type=int, help="candidate interpretations kept per question (default 5)")
    ap.add_argument("--min-amendments", type=int, help="amendments after the interpretation that make it a candidate (default 1)")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    return ap


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    ws = runio.workspace()
    item = registry.BY_NAME[a.item]
    a.data = a.data or ws / "data"
    a.runs = ws / "out" / "runs"
    for name in ("snapshot", "index"):                      # a run id becomes the run's directory
        v = getattr(a, name)
        if v and not Path(v).exists() and (a.runs / v).exists():
            setattr(a, name, str(a.runs / v))
    with runfiles.Views(ws, a.dest) as views:
        graph = views.graph(a.graph, required=("laws.jsonl", "units.jsonl"))
        return analyse(a, item, ws, graph)


def analyse(a, item, ws: Path, graph: Path) -> int:
    func = getattr(importlib.import_module("lawlean.interp." + item.module), item.func)
    snapshot = Path(a.snapshot) if a.snapshot else None
    kw = dict(cache=a.cache or a.data / "collection" / "lawgo-api", data=a.data, date=a.date, laws=a.laws, sample=a.sample,
              settle=a.settle, snapshot=snapshot, plain=a.plain, title=item.title)

    def run(dest: Path) -> IJob:
        with IJob(dest, graph, **kw) as job:
            job.args = a
            func(job)
        return job

    try:
        if a.dest:
            job, where = run(a.dest), a.dest
        else:
            files = [runfiles.real(graph / f"{n}.jsonl") for n, _, _ in item.graph if (graph / f"{n}.jsonl").is_file()]
            params = {"item": item.name, "date": a.date, "laws": a.laws or [], "sample": a.sample,
                      **{p: getattr(a, p) for p in item.params if getattr(a, p, None) not in (None, [])}}
            pins = runio.pins(ws / "data", ("legalize-kr",))
            with stage_run(ws, item.stage, params, files, pins) as sr:
                job = run(sr.dir / "tool")
                sr.artifacts.append(("tool", "tool_output"))
                sr.counts = {"unit": "row", "total": int(job.counts.get("rows", 0))}
            where = sr.dir
    except KeyboardInterrupt:
        print("stopped; the output is incomplete", file=sys.stderr)
        return 130
    print(where)
    print(json.dumps(job.counts, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
