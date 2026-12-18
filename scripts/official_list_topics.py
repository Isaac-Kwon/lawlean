#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""E7: topics of the titles of list-only ministry interpretations (moef, nts), from a pinned keyword table.

  python scripts/official_list_topics.py --units <stage 01 output> [--cache <dir>] [--laws WORD ...] [--sample N] [--plain]

Reads the cached `*CgmExpcList` lists (no request is made); `--laws` keeps titles that contain the given words.
Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, by_year.jsonl and view.json. Rows are review candidates.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402
from lawlean.official_net.list_topics import list_topics  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    return run.main("official_list_topics", "Topics of list-only interpretations", list_topics, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
