#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""N4: sanction-standard annex tables (과태료·과징금 부과기준, 행정처분기준) read from the annex files and checked.

  python scripts/annex_sanction_tables.py --units <stage 01 output> [--cache <dir>] [--files <dir>] [--sanctions <run or file>]
         [--census N] [--laws L ...] [--sample N] [--plain]

Reads licbyl (annex list) and the annex files under <cache>/files (hwpx, HWP 5, text, html; PDF is not read), the pinned
units, and the sanction records of an extract_rules run. Makes no request, writes only under the run directory.
Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, sample.jsonl (per class) and view.json.
Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.annex.sanction_check import SAMPLE_PER_CLASS, sanction_check  # noqa: E402
from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    ap.add_argument("--files", type=Path, help="directory of the collected annex files; default: <cache>/files")
    ap.add_argument("--sanctions", help="sanctions.jsonl of an extract_rules run (file or run directory): adds the ceiling check")
    ap.add_argument("--census", type=int, default=0, metavar="N",
                    help="also try N seeded annex files of every list (laws, rules, ordinances) and count readable files per format")
    ap.set_defaults(sample=SAMPLE_PER_CLASS)
    return run.main("annex_sanction_tables", "Sanction-standard annex tables", sanction_check, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
