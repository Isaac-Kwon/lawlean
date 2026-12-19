#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""N5a: ordinance fines above the 1,000만원 ceiling of 지방자치법 제34조, in the text and in the annex tables.

  python scripts/annex_ordinance_fines.py --units <stage 01 + 01b output> [--cache <dir>] [--files <dir>] [--cap WON]
         [--laws L ...] [--sample N] [--plain]

Reads docs_ordinance.jsonl and units_ordinance.jsonl (stage 01b), the annex list ordinbyl and the annex files under
<cache>/files. Hangul numerals (이천만원, 천만원) are read as amounts. Makes no request.
Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, sample.jsonl (per class) and view.json.
Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.annex.ordinance_fines import CAP, SAMPLE_PER_CLASS, ordinance_fines  # noqa: E402
from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    ap.add_argument("--files", type=Path, help="directory of the collected annex files; default: <cache>/files")
    ap.add_argument("--cap", type=int, default=CAP, help="ceiling in won (default 10,000,000: 지방자치법 제34조)")
    ap.set_defaults(sample=SAMPLE_PER_CLASS)
    return run.main("annex_ordinance_fines", "Ordinance fines above the ceiling", ordinance_fines, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
