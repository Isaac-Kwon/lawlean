#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Outside validation of the review signals (N8) and official Q&A as candidate cases (E4); no network, no model.

  python scripts/signals_check.py --item validation --graph <graph run or directory> [--interp-index RUN ...]
  python scripts/signals_check.py --item cases      --graph <graph run or directory> [--targets pipa,pilot]

--item: validation (N8: Spearman rank correlation and top-decile lift of each signal against outside evidence, with seeded
bootstrap 95% intervals; association, not precision) or cases (E4: interpretations that cite the PIPA bundle or the pilot laws
as candidate test cases). The earlier stages are read by run (--complexity, --delegation-scope, --boilerplate, --verify,
--term-conflicts, --interp-index, --amendment-content, --hist-n1, --hist-n7: a run id or directory; default the current run of
the stage). An input that is not there is skipped with a plain message. Without --dest the outputs go to a new run under
<workspace>/out/runs/ with a manifest. Rows are review candidates, not errors. Screen: progress per phase and counts (q stops);
status lines without a terminal, with --plain or LAWLEAN_TUI=0.
"""
from __future__ import annotations

import argparse
import importlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.platform import runfiles                                    # noqa: E402
from lawlean.quality import runio                                        # noqa: E402
from lawlean.quality.stagerun import stage_run                           # noqa: E402
from lawlean.signals import registry                                     # noqa: E402
from lawlean.signals.job import REFERENCE_DATE, IJob                     # noqa: E402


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
    ap.add_argument("--sample", type=int, default=None, help="rows per class written to sample.jsonl (default 30, 0 for none)")
    ap.add_argument("--settle", type=float, default=120.0, help="skip cache files written within this many seconds")
    for name in registry.RUNS:
        ap.add_argument("--" + name.replace("_", "-"), help=registry.PARAMS[name][1].split(" (run id")[0] + "; run id or directory")
    ap.add_argument("--years", type=int, help="window of the amendment outcome in years (default 5)")
    ap.add_argument("--scope", choices=["in_force", "all"], help="laws in scope (default in_force)")
    ap.add_argument("--reps", type=int, help="bootstrap resamples (default 200)")
    ap.add_argument("--seed", type=int, help="seed of the bootstrap and the samples (default 20261219)")
    ap.add_argument("--targets", help="target laws of the cases: group names (pipa, pilot) or law uids, comma separated")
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
    for name in ("snapshot", *registry.RUNS):               # a run id becomes the run's directory
        v = getattr(a, name, None)
        if v and not Path(v).exists() and (a.runs / v).exists():
            setattr(a, name, str(a.runs / v))
    with runfiles.Views(ws, a.dest) as views:
        graph = views.graph(a.graph, required=("laws.jsonl", "units.jsonl"))
        return analyse(a, item, ws, graph)


def analyse(a, item, ws: Path, graph: Path) -> int:
    func = getattr(importlib.import_module("lawlean.signals." + item.module), item.func)
    snapshot = Path(a.snapshot) if a.snapshot else None
    kw = dict(cache=a.cache or a.data / "collection" / "lawgo-api", data=a.data, date=a.date, laws=a.laws, sample=0,
              settle=a.settle, snapshot=snapshot, plain=a.plain, title=item.title, runs=a.runs)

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
                sr.counts = {"unit": "row", "total": int(job.counts.get("rows", job.counts.get("pairs", 0)))}
            where = sr.dir
    except KeyboardInterrupt:
        print("stopped; the output is incomplete", file=sys.stderr)
        return 130
    print(where)
    print(json.dumps(job.counts, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
