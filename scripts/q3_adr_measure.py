#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""PLAN Q3.2: the measurements quoted in docs/adr/0001-0003. No LLM calls.

Input: a full stage-01/02 output (laws.jsonl, units.jsonl, terms.jsonl) and sym/examples/*.sym.json.
Output (out/runs/<id>-q3_adr_measure/): measurements.json, report.md.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lawlean.lean.symir import Parser  # noqa: E402
from lawlean.quality import adr_measure as am  # noqa: E402
from lawlean.quality.runio import ROOT, pins, workspace  # noqa: E402
from lawlean.quality.stagerun import stage_run, write_text  # noqa: E402
from lawlean.quality.units import own_texts  # noqa: E402

SAMPLE_UNITS, SEED = 4000, 20261212


def main() -> None:
    ws = workspace()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--statutes", type=Path, default=ws / "lawlean" / "out")
    args = ap.parse_args()
    paths = [args.statutes / n for n in ("laws.jsonl", "units.jsonl", "terms.jsonl")]
    params = {"sample_units": SAMPLE_UNITS, "seed": SEED}
    with stage_run(ws, "q3_adr_measure", params, paths, pins(ws / "data", ("legalize-kr",))) as sr:
        laws = [json.loads(x) for x in paths[0].open(encoding="utf-8")]
        families = {l["uid"]: am.family(l["title"]) for l in laws}
        with paths[2].open(encoding="utf-8") as fh:
            definitions = am.definitions_table(map(json.loads, fh), families)

        # 0003 uses a reservoir sample of the same pass
        rng, sample = random.Random(SEED), []

        def texts():
            for i, row in enumerate(own_texts(paths[1])):
                if i < SAMPLE_UNITS:
                    sample.append(row)
                elif (j := rng.randrange(i + 1)) < SAMPLE_UNITS:
                    sample[j] = row
                yield row

        stats, bare = am.outside_terms(texts(), definitions, families)
        outside = {**stats, "defined_terms": len(definitions),
                   "terms_defined_by_2_or_more_statutes": sum(len(v) > 1 for v in definitions.values()),
                   "of_those_with_differing_text": sum(len(v) > 1 and len(set().union(*v.values())) > 1
                                                       for v in definitions.values()),
                   "top_bare_terms": [[t, n, len(set().union(*definitions[t].values()))] for t, n in bare.most_common(15)]}

        formulas = []
        for p in sorted((ROOT / "sym" / "examples").glob("*.sym.json")):
            formulas += list(am.formula_strings(json.loads(p.read_text(encoding="utf-8"))))
        sizes = am.format_sizes(formulas, lambda f: Parser(f).parse())

        from lawlean.nlp.clauses import analyze, kiwi
        spans = []
        for _uid, _law, text in sorted(sample):
            for clause in analyze(text):
                for c in clause["candidates"]:
                    spans.append((text[c["start"]:c["end"]].strip(), text[c["head_start"]:c["end"]].strip()))
        grain = am.granularity(spans, kiwi().tokenize)

        result = {"outside_definitions": outside, "formula_format": sizes, "granularity": grain}
        sr.output("measurements.json", "adr_measurements").write_text(
            json.dumps(result, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        write_text(sr.output("report.md", "report"),
                   ["# Q3.2 measurements", "", "```json", json.dumps(result, ensure_ascii=False, indent=1), "```"])
        print(json.dumps(result, ensure_ascii=False, indent=1))
        print(sr.dir)


if __name__ == "__main__":
    main()
