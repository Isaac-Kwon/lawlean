#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Structured rules from the prose general rules (일반기준, 비고) of the annexes, by fixed patterns; no model.

  python scripts/annex_rules.py --tables <annex_tables run id, directory or annex_tables.jsonl>
                                --text <annex_text run id, directory or annexes.jsonl> [--reading RUN ...]
                                [--laws L ...] [--plain]

--reading adds the records of a finished model reading of unread sentences (a run directory with key.jsonl and
out/*.jsonl); no model is called.

Writes under the run directory: annex_rules.jsonl (one record per annex that has general rules or remarks),
model_checks.jsonl and model_controls.jsonl (empty without --reading), rows.jsonl (counts per annex), summary.json,
README.md, view.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.annex.rules_run import annex_rules  # noqa: E402
from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    ap.add_argument("--tables", help="annex_tables.jsonl of an annex_tables run (run id, directory or file); default: in --units")
    ap.add_argument("--text", help="annexes.jsonl of an annex_text run (run id, directory or file); default: in --units")
    ap.add_argument("--reading", action="append", metavar="RUN",
                    help="run id or directory of a model reading of unread sentences; repeat for several")
    ap.set_defaults(units=Path("."))
    return run.main("annex_rules", "Annex general rules", annex_rules, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
