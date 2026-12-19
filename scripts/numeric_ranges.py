#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Numeric variance and hierarchy ranges (XK11+XK13). Reads, never calls a model.

  python scripts/numeric_ranges.py ranges --graph <graph run> [--unit-dates <run>] [--no-distributions] [--seed N]
  python scripts/numeric_ranges.py sample --run <numeric-ranges run> [--seed N]

`ranges`: finds the statutory ranges on delegation edges ("N년 이내에서 대통령령으로 정하는 기간") and compares the values of
the decree or rule that refers to the delegating unit: in_range, partial_overlap, out_of_range (disjoint intervals only),
not_comparable (with the reason). It also writes per-concept distribution tables across laws, split by in-force status
(`--unit-dates`: the per-unit in-force flag of an official_article_dates run; without it the law-level date decides).
`sample`: draws 30 items per class (seeded) from a finished run for an independent judge; nothing is judged here.
Periods are never converted (1년 stays 1년); they meet as intervals of days and only disjoint intervals are flagged.
Annex (별표) values are not read yet (TODO, waits for the annex run). Results are review candidates, not errors.
Progress: one status line per phase on stderr (plain; no terminal UI needed).
"""
from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.platform import runfiles, runs                            # noqa: E402
from lawlean.quality import runio                                      # noqa: E402
from lawlean.survey import common                                      # noqa: E402
from lawlean.survey.numvar import run as numrun, sampling              # noqa: E402

SEED = 20261213
STAGES = {"ranges": "numeric_ranges", "sample": "numeric_ranges_sample"}


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("ranges", help="decree values against statutory ranges, and per-concept distributions (XK11+XK13)")
    p.add_argument("--graph", required=True, help="graph run (id under out/runs or directory)")
    p.add_argument("--unit-dates", help="official_article_dates run with unit_dates.jsonl (per-unit in-force flag, XK1); optional")
    p.add_argument("--no-distributions", action="store_true", help="only the delegation ranges (skips the per-concept tables)")
    p.add_argument("--judgements", type=Path, help="json file with the hand judgement of the 30-row samples")
    q = sub.add_parser("sample", help="seeded sample of 30 items per class from a finished run, for an independent judge")
    q.add_argument("--run", required=True, help="numeric-ranges run (id under out/runs or directory)")
    for x in (p, q):
        x.add_argument("--seed", type=int, default=SEED, help="seed of every sampling step")
        x.add_argument("--out", type=Path, help="write the outputs here instead of a new run")
        x.add_argument("--plain", "--no-tui", action="store_true", help="status lines (the default; kept for the stage wrapper)")
    return ap


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    ws = runio.workspace()
    with runfiles.Views(ws, a.out) as views:
        if a.cmd == "sample":
            return sample(a, views.run(a.run, required=("range_values.tsv",)))
        graph = views.graph(a.graph, required=("laws.jsonl", "units.jsonl", "edges.jsonl"))
        dates = views.run(a.unit_dates, required=("unit_dates.jsonl",)) if a.unit_dates else None
        return ranges(a, graph, dates)


def printer(stage: str):
    t0, last = time.monotonic(), [0.0]

    def progress(phase: str, done: int = 0, total: int = 0) -> None:
        now = time.monotonic()
        if done and now - last[0] < 10:
            return
        last[0] = now
        tail = f": {done:,}/{total:,}" if total else (f": {done:,}" if done else "")
        print(f"[{int(now - t0):4d}s] {stage} {phase}{tail}", file=sys.stderr, flush=True)
    return progress


def ranges(a, graph: Path, dates: Path | None) -> int:
    stage = STAGES["ranges"]
    judged = json.loads(a.judgements.read_text(encoding="utf-8")) if a.judgements else None
    ctx = common.Ctx(graph, None, None, a.seed, judged, printer("XK11"))
    inputs = [graph / f for f in ("laws.jsonl", "units.jsonl", "edges.jsonl")]
    if dates:
        inputs.append(dates / "unit_dates.jsonl")
    if a.judgements:
        inputs.append(a.judgements)
    params = {"graph_run": common.run_id_of(graph), "unit_dates_run": common.run_id_of(dates) if dates else None, "seed": a.seed,
              "distributions": not a.no_distributions, "command": "numeric_ranges.py ranges", "code": runs.code_info(),
              "judgements_sha256": runio.sha256(a.judgements) if a.judgements else None}
    try:
        with common.lifecycle(stage, params, inputs, a.out) as life:
            opts = {"unit_dates": dates / "unit_dates.jsonl" if dates else None, "distributions": not a.no_distributions}
            stats = numrun.run(ctx, life, opts)
            if judged and stats.get("judged"):
                life.precision = common.precision(stats["judged"], judged)
            life.write_view(stage, "XK11 numeric ranges", summary="Decree values against statutory ranges and per-concept distributions",
                            phases=ctx.phases)
            where = life.dir
    except KeyboardInterrupt:
        print("stopped; the output is incomplete", file=sys.stderr)
        return 130
    print(where)
    print(json.dumps(life.counts, ensure_ascii=False))
    return 0


def sample(a, run: Path) -> int:
    stage = STAGES["sample"]
    progress = printer("XK11")
    inputs = [run / f for f in ("range_values.tsv", "outliers.tsv") if (run / f).exists()]
    params = {"numeric_ranges_run": common.run_id_of(run), "seed": a.seed, "per_class": common.SAMPLE_N,
              "command": "numeric_ranges.py sample", "code": runs.code_info()}
    with common.lifecycle(stage, params, inputs, a.out) as life:
        progress("draw")
        rows = sampling.draw(run, a.seed)
        common.write_tsv(life.out("samples.tsv"), sampling.SAMPLE_COLS, [sampling.flat(s) for s in rows])
        life.counts = {"samples": len(rows), **{f"class_{g}": sum(1 for s in rows if s["group"] == g) for g in sampling.CLASSES}}
        where = life.dir
    print(where)
    print(json.dumps(life.counts, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
