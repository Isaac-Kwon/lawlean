#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""B8: amendment statistics per law, ministry and year, by kind of amendment.

  python scripts/official_amend_stats.py --units <stage 01 output> [--cache <dir>] [--date YYYYMMDD] [--laws L ...] [--sample N] [--plain]

Reads the cached eflawList (no request is made). Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, by_year.jsonl, by_ministry.jsonl and view.json.
Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402
from lawlean.official_net.amend_stats import amendment_stats  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    run.add_date(ap)
    add_scope(ap)
    return run.main("official_amend_stats", "Amendment statistics", amendment_stats, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
