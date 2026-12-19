#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Deterministic structure baseline against the symbolic IR (XK8). Reads, never calls a model.

  python scripts/structure_baseline.py --graph <graph run> --sym <sym_run directory> [--laws L011357,L001706] [--out DIR]

Splits each 본문/항 with the Kiwi clause code into condition / exception / effect / ending class and compares it per
unit with the norm fields of the accepted IR (kind, cond, exempt, alt). Definitions: lawlean/survey/structure/baseline.py.
Results are review candidates, not errors. Files: units.tsv (one row per unit), disagreements.tsv (units with a code),
laws.tsv, summary.tsv (agreement per dimension and code counts), rerun_candidates.txt (unit ids with a strong code, input
for a selective rerun), counts.json, and the run manifest with every input (run id or path, sha256), the commit and the
parameters. Progress: one status line per phase on stderr (plain; no terminal UI needed).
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
from lawlean.survey.structure import baseline                          # noqa: E402

STAGE = "structure_baseline"
UNIT_COLS = ["unit", "law", "answered", "chars", "b_cond", "b_exc", "b_ending", "b_proviso_ending", "b_enum", "ir_norms",
             "ir_kinds", "ir_cond_rich", "ir_exempt", "ir_alt", "ir_deemings", "ir_skips", "kind", "cond", "exc", "codes",
             "strong", "text"]
LAW_COLS = ["law", "units", "kind_agree", "kind_disagree", "kind_agreement", "cond_text_only", "exc_text_only", "rerun_candidates"]


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--graph", required=True, help="graph run (id under out/runs or directory)")
    ap.add_argument("--sym", required=True, type=Path, help="sym run directory with answers.jsonl")
    ap.add_argument("--laws", default="", help="Comma-separated law uids to work on.")
    ap.add_argument("--out", type=Path, help="write the outputs here instead of a new run")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines (the default; kept for the stage wrapper)")
    return ap


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    ws = runio.workspace()
    with runfiles.Views(ws, a.out) as views:
        graph = views.graph(a.graph, required=("units.jsonl",))
        return run(a, graph)


def run(a, graph: Path) -> int:
    t0 = [time.monotonic()]

    def progress(phase, done=0, total=0, **_):
        now = time.monotonic()
        if done and now - t0[0] < 10 and done != total:
            return
        t0[0] = now
        tail = f": {done:,}/{total:,}" if total else (f": {done:,}" if done else "")
        print(f"[{STAGE}] {phase}{tail}", file=sys.stderr, flush=True)

    laws = {x.strip() for x in a.laws.split(",") if x.strip()} or None
    inputs = [graph / "units.jsonl", a.sym / "answers.jsonl"]
    params = {"graph_run": common.run_id_of(graph), "sym_dir": a.sym.name, "laws": sorted(laws or []),
              "command": "structure_baseline.py", "code": runs.code_info()}
    with common.lifecycle(STAGE, params, inputs, a.out) as life:
        units = baseline.audit(a.sym, graph / "units.jsonl", laws, progress)["units"]
        common.write_tsv(life.out("units.tsv"), UNIT_COLS, units)
        common.write_tsv(life.out("disagreements.tsv"), UNIT_COLS, [u for u in units if u["codes"]])
        common.write_tsv(life.out("laws.tsv"), LAW_COLS, baseline.law_rows(units))
        summ = baseline.summary_rows(units)
        common.write_tsv(life.out("summary.tsv"), ["dimension", "value", "n"], summ)
        life.out("rerun_candidates.txt").write_text("".join(u["unit"] + "\n" for u in units if u["strong"]), encoding="utf-8")
        ans = [u for u in units if u["answered"]]
        life.counts.update({"units": len(units), "answered": len(ans), "rerun_candidates": sum(u["strong"] for u in ans)})
        for r in summ:
            if r["dimension"] in ("kind", "cond", "exc", "code"):
                if r["value"] != "agreement_rate":
                    life.counts[f"{r['dimension']}_{r['value']}".replace(" ", "_")] = r["n"]
        where = life.dir
    print(where)
    print(json.dumps(life.counts, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
