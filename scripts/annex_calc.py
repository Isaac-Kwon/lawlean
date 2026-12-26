#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Annex tables as lookups and calculations: a value, a range, or a refusal with a reason. No model is called.

  python scripts/annex_calc.py --tables <annex_tables run id, directory or annex_tables.jsonl>
      [--rules <annex_rules run id, directory or annex_rules.jsonl>]
      [--ceilings <annex_ceilings run id, directory or annex_ceilings.jsonl>]
      [--text <annex_text run id, directory or annexes.jsonl>] [--queries queries.jsonl]
      [--laws L ...] [--plain]

The queries file holds one JSON object per line (format: lawlean/annex/calc.py and calc_rules.py). Without it the run
reports how many typed cells of every annex can be stated. Writes under the run directory: calc_answers.jsonl,
rows.jsonl, summary.json, README.md, view.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.annex.calc_run import annex_calc  # noqa: E402
from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    ap.add_argument("--tables", help="annex_tables.jsonl of an annex_tables run (run id, directory or file); default: in --units")
    ap.add_argument("--rules", help="annex_rules.jsonl of an annex_rules run: the general rules to apply")
    ap.add_argument("--ceilings", help="annex_ceilings.jsonl of an annex_ceilings run: the statutory maxima")
    ap.add_argument("--text", help="annexes.jsonl of an annex_text run: the text a query may quote constants from")
    ap.add_argument("--queries", help="queries to answer, one JSON object per line (or a JSON array)")
    ap.set_defaults(units=Path("."))
    return run.main("annex_calc", "Annex table calculator", annex_calc, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
