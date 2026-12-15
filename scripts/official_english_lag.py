#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""C4: how far the English versions lag the Korean text.

  python scripts/official_english_lag.py --units <stage 01 output> [--cache <dir>] [--date YYYYMMDD] [--laws L ...] [--sample N] [--plain]

Reads the cached elawList, elaw bodies and eflawList (no request is made). Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/ and view.json.
Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402
from lawlean.official_net.english_lag import english_lag  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    run.add_date(ap)
    add_scope(ap)
    return run.main("official_english_lag", "Lag of the English versions", english_lag, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
