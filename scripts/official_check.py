#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Deterministic analyses of the collected law.go.kr answers (no network, no model).

  python scripts/official_check.py --item aliases --graph <graph run or directory> [--sample 30]

--item: aliases (C1 official short names), renames (C2 old law titles), term-conflicts (D2), homonyms (D4),
annex-refs (F1), definitions (D1), outside-definitions (D3), unknown-words (D5), everyday-terms (D6). Files a graph run does not hold itself (laws, units) are read from the run it was built from. Without
--dest the outputs go to a new run under <workspace>/out/runs/ with a manifest. Results are review candidates, not
errors. Screen: progress per phase and counts (q stops); status lines without a terminal, with --plain or LAWLEAN_TUI=0.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.officialcheck import job as jobs, registry                 # noqa: E402
from lawlean.platform import runfiles                                   # noqa: E402
from lawlean.quality import runio                                       # noqa: E402
from lawlean.quality.stagerun import stage_run                          # noqa: E402


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--item", required=True, choices=sorted(registry.BY_NAME), help="which analysis to run")
    ap.add_argument("--graph", required=True, help="graph run (id under out/runs or directory)")
    ap.add_argument("--data", type=Path, help="data directory; default: <workspace>/data")
    ap.add_argument("--dest", type=Path, help="write the outputs here instead of a new run")
    ap.add_argument("--cache", type=Path, help="law.go.kr cache; default: <data>/collection/lawgo-api")
    ap.add_argument("--snapshot", help="run id or directory whose list of cache files is read again")
    ap.add_argument("--date", default=jobs.REFERENCE_DATE, help="reference date, YYYY-MM-DD")
    ap.add_argument("--laws", action="append", help="restrict to this law (uid or title); repeat for several")
    ap.add_argument("--sample", type=int, default=0, help="seeded rows written to sample.jsonl")
    ap.add_argument("--settle", type=float, default=120.0, help="skip cache files written within this many seconds")
    ap.add_argument("--findings", help="unknown-words: run id, directory or file with grounding.jsonl to triage")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    return ap


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    ws = runio.workspace()
    item = registry.BY_NAME[a.item]
    data = a.data or ws / "data"
    snapshot = None
    if a.snapshot:
        snapshot = Path(a.snapshot)
        if not snapshot.exists():
            snapshot = ws / "out" / "runs" / a.snapshot
    with runfiles.Views(ws, a.dest) as views:
        need = tuple(f"{art}.jsonl" for art, _, required in item.graph if required)
        graph = views.graph(a.graph, required=need)
        return analyse(a, item, ws, data, graph, snapshot)


def analyse(a, item, ws: Path, data: Path, graph: Path, snapshot: Path | None) -> int:
    func = getattr(importlib.import_module("lawlean.officialcheck." + item.module), item.func)
    kw = dict(cache=a.cache or data / "collection" / "lawgo-api", data=data, date=a.date, laws=a.laws, sample=a.sample,
              settle=a.settle, snapshot=snapshot, plain=a.plain, title=item.title,
              findings=a.findings, runs=ws / "out" / "runs")

    def run(dest: Path) -> jobs.Job:
        with jobs.Job(dest, graph, **kw) as job:
            func(job)
        return job

    try:
        if a.dest:
            job, where = run(a.dest), a.dest
        else:
            files = [runfiles.real(graph / f"{art}.jsonl") for art, _, _ in item.graph if (graph / f"{art}.jsonl").is_file()]
            params = {"item": item.name, "date": a.date, "laws": a.laws or [], "sample": a.sample, **({"findings": a.findings} if a.findings else {})}
            pins = runio.pins(ws / "data", ("legalize-kr",))
            with stage_run(ws, item.stage, params, files, pins) as sr:
                job = run(sr.dir / "tool")
                sr.artifacts.append(("tool", "tool_output"))
                sr.counts = {"unit": "row", "total": int(job.counts.get("candidates", 0))}
            where = sr.dir
    except KeyboardInterrupt:
        print("stopped; the output is incomplete", file=sys.stderr)
        return 130
    print(where)
    print(json.dumps(job.counts, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
