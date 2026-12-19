#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Numeric anchor check and translation status per unit (XK6 step 1, XK9). Reads, never calls a model.

  python scripts/quantity_anchor.py anchor --graph <graph run> --sym <sym_run directory> [--out DIR]
  python scripts/quantity_anchor.py status --graph <graph run> --sym <sym_run directory> [--out DIR]

Per unit (an article, the key of a sym answer): the typed values of the statute text against the typed values of the
accepted IR/Lean (symbol names and formula literals), and the status typed / structural_only / opaque / unsplit /
skipped(kind). Definitions: lawlean/survey/quantities/anchor.py. Results are review candidates, not errors.
Files: units.tsv (one row per unit), laws.tsv (per law), status.tsv (counts by status and anchor coverage; `status`
only), counts.json, and the run manifest with every input (run id or path, sha256), the commit and the parameters.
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

from lawlean.platform import runfiles, runs                               # noqa: E402
from lawlean.quality import runio                                      # noqa: E402
from lawlean.survey import common                                      # noqa: E402
from lawlean.survey.quantities import anchor                           # noqa: E402

STAGES = {"anchor": "quantity_anchor", "status": "translation_status"}
UNIT_COLS = ["unit", "law", "status", "skip_kind", "norms", "skips", "text_numbers", "ir_numbers", "both", "text_only",
             "ir_only", "kept_names", "coverage", "text_only_values", "ir_only_values"]
LAW_COLS = ["law", "units", *anchor.STATUSES, "units_with_numbers", "units_fully_anchored", "text_numbers",
            "ir_numbers", "both", "text_only", "ir_only", "coverage"]


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, help_ in (("anchor", "numbers of the text against the numbers of the IR/Lean, per unit and law (XK6 step 1)"),
                        ("status", "translation status per unit with numeric anchor coverage (XK9)")):
        p = sub.add_parser(name, help=help_, description=help_)
        p.add_argument("--graph", required=True, help="graph run (id under out/runs or directory)")
        p.add_argument("--sym", required=True, type=Path, help="sym run directory with answers.jsonl")
        p.add_argument("--out", type=Path, help="write the outputs here instead of a new run")
        p.add_argument("--plain", "--no-tui", action="store_true", help="status lines (the default; kept for the stage wrapper)")
    return ap


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    ws = runio.workspace()
    with runfiles.Views(ws, a.out) as views:
        graph = views.graph(a.graph, required=("units.jsonl", "law_nodes.csv"))
        return run(a, graph)


def run(a, graph: Path) -> int:
    stage = STAGES[a.cmd]
    t0 = [time.monotonic()]

    def progress(phase, done=0, total=0, **_):
        now = time.monotonic()
        if done and now - t0[0] < 10 and done != total:
            return
        t0[0] = now
        tail = f": {done:,}/{total:,}" if total else (f": {done:,}" if done else "")
        print(f"[{stage}] {phase}{tail}", file=sys.stderr, flush=True)

    inputs = [graph / "units.jsonl", graph / "law_nodes.csv", a.sym / "answers.jsonl"]
    params = {"graph_run": common.run_id_of(graph), "sym_dir": a.sym.name, "command": f"quantity_anchor.py {a.cmd}", "code": runs.code_info()}
    with common.lifecycle(stage, params, inputs, a.out) as life:
        res = anchor.audit(a.sym, graph / "units.jsonl", graph / "law_nodes.csv", progress)
        units = res["units"]
        common.write_tsv(life.out("units.tsv"), UNIT_COLS, units)
        common.write_tsv(life.out("laws.tsv"), LAW_COLS, anchor.law_rows(units))
        if a.cmd == "status":
            common.write_tsv(life.out("status.tsv"), ["status", "numeric_anchor", "units"], anchor.status_rows(units))
        if res["errors"]:
            common.write_json(life.out("emit_errors.json"), res["errors"])
        tn = sum(u["text_numbers"] for u in units)
        life.counts.update({"units": len(units), "units_with_numbers": sum(1 for u in units if u["text_numbers"]),
                            "text_numbers": tn, "both": sum(u["both"] for u in units),
                            "text_only": sum(u["text_only"] for u in units), "ir_only": sum(u["ir_only"] for u in units),
                            "groups_not_emitted": len(res["errors"])})
        for s in anchor.STATUSES:
            life.counts["status_" + s] = sum(1 for u in units if u["status"] == s)
        where = life.dir
    print(where)
    print(json.dumps(life.counts, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
