#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Typed tables of the annexes: header rows, row keys, exact values with units, ranges, 일반기준 and 비고.

  python scripts/annex_tables.py --text <annex_text run id, directory or annexes.jsonl> [--laws L ...] [--plain]

Reads annexes.jsonl only. Writes under the run directory: annex_tables.jsonl (one record per read annex), rows.jsonl
(counts per annex), summary.json, README.md, view.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.annex.build import annex_tables  # noqa: E402
from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    ap.add_argument("--text", help="annexes.jsonl of an annex_text run (run id, directory or file); default: in --units")
    ap.set_defaults(units=Path("."))
    return run.main("annex_tables", "Typed annex tables", annex_tables, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
