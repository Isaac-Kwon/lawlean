#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""N3: the 재검토기한 clause of administrative rules, rolling or fixed, and the deadlines that passed

  python scripts/official_local_review_deadline.py --units <stage 01b output dir> [--date YYYYMMDD] [--laws L ...] [--sample N] [--plain]

Reads the stage 01b tables in --units (no request is made). Writes rows.jsonl, summary.json, README.md, snapshot.jsonl,
steps/, sample.jsonl (up to N rows per class, default 30), the extra tables and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_local.review_deadline import review_deadline  # noqa: E402
from lawlean.official_local.common import add_sample  # noqa: E402
from lawlean.official_net import run  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_sample(ap)
    run.add_date(ap)
    return run.main("official_local_review_deadline", "Review deadlines of administrative rules", review_deadline, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
