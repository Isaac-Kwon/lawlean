#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""A seeded sample of typed annex cells to check against the source files.

  python scripts/annex_check.py --tables <annex_tables run id, directory or file> [--files <dir>] [--annexes 60]
         [--cells 5] [--plain]

Writes under the run directory: cells.jsonl and rows.jsonl (the sampled cells with their row, column, literal and value),
summary.json, README.md, view.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.annex.check import annex_check  # noqa: E402
from lawlean.official_net import run  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    ap.add_argument("--tables", help="annex_tables.jsonl of an annex_tables run; default: in --units")
    ap.add_argument("--files", type=Path, help="directory of the collected annex files; default: <cache>/files")
    ap.add_argument("--annexes", type=int, default=60, help="annexes to sample")
    ap.add_argument("--cells", type=int, default=5, help="typed value cells per annex")
    ap.set_defaults(units=Path("."))
    return run.main("annex_check", "Annex cell check", annex_check, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
