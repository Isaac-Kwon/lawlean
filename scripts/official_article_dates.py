#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""B3: article-level effective dates (조문시행일자) of the versions in force and not yet in force.

  python scripts/official_article_dates.py --units <stage 01 output> [--cache <dir>] [--date YYYYMMDD] [--laws L ...]
                                           [--sample N] [--plain]

Reads the cached eflawList, eflawPendingList and eflaw bodies (no request is made). Writes rows.jsonl, summary.json,
README.md, snapshot.jsonl, steps/, unit_dates.jsonl, pending_laws.jsonl and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope, article_dates  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    run.add_date(ap)
    add_scope(ap)
    return run.main("official_article_dates", "Article-level effective dates", article_dates, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
