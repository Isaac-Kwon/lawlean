#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Q2.1–Q2.5 over a recovered sym run. Each task writes its own run under <workspace>/out/runs/.

  python scripts/q2_analyze.py --run <out>/runs/<batch-recover id>/sym_run/haiku_laws --out <stage 01–02 out>
      [--tasks grounding,citations,closure,words,glossary]
The sym run and the stage outputs are only read."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.quality import q2cite, q2closure, q2data, q2ground, q2words, runio  # noqa: E402
from lawlean.quality.stagerun import stage_run  # noqa: E402

TASKS = ("grounding", "citations", "closure", "words", "glossary")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--tasks", default=",".join(TASKS))
    a = ap.parse_args()
    tasks = a.tasks.split(",")
    ws = runio.workspace()
    pins = runio.pins(ws / "data", ("legalize-kr",))
    run_dir, out = a.run.resolve(), a.out.resolve()
    params = {"sym_run": run_dir.relative_to(ws).as_posix(), "stage_out": out.relative_to(ws).as_posix(),
              "note": "stage outputs are those the batch plan was built from; see recover_report.md"}
    in_run = [run_dir / "answers.jsonl", run_dir / "plan.tsv"]
    in_out = [out / n for n in ("laws.jsonl", "units.jsonl", "edges.jsonl", "terms.jsonl", "term_uses.jsonl")]

    loaded: dict = {}

    def load(name):
        if name not in loaded:
            print(f"loading {name}", file=sys.stderr, flush=True)
            loaded[name] = {"ans": lambda: q2data.Answers(run_dir), "lean": lambda: q2data.Lean(run_dir),
                            "corpus": lambda: q2data.Corpus(out)}[name]()
        return loaded[name]

    def go(stage, inputs, fn):
        with stage_run(ws, stage, params, inputs, pins) as sr:
            res = fn(sr)
            # manifest counts take fixed keys only: the headline numbers are an output file
            sr.output("stats.json", "analysis").write_text(
                json.dumps(res["counts"], ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
        print(json.dumps({"run": str(sr.dir), **res["counts"]}, ensure_ascii=False), flush=True)

    if "closure" in tasks:     # first, before the large tables are in memory
        go("q2_closure", in_run + in_out,
           lambda sr: q2closure.run(sr, out, run_dir, set(q2data.Answers(run_dir).accepted)))
    if "grounding" in tasks:
        go("q2_grounding", in_run + in_out, lambda sr: q2ground.run(sr, load("ans"), load("corpus"), load("lean")))
    if "citations" in tasks:
        go("q2_citations", in_run + in_out, lambda sr: q2cite.run(sr, load("ans"), load("corpus"), load("lean")))
    if "glossary" in tasks:
        go("q2_glossary", in_run + in_out, lambda sr: q2words.glossary(
            sr, load("corpus"), load("lean"), ROOT / "vocab" / "glossary_candidates.tsv"))
    if "words" in tasks:
        go("q2_wordflow", in_run + in_out,
           lambda sr: q2words.flow(sr, load("ans"), load("corpus"), load("lean"), out))


if __name__ == "__main__":
    main()
