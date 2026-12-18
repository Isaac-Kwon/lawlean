#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""A8: our parent links against the law.go.kr hierarchy tree (lsStmd), and the parentless non-statutes by kind.

  python scripts/official_hierarchy.py --units <stage 01 or 02 output> [--cache <dir>] [--laws L ...] [--sample N] [--plain]

Reads laws.jsonl and the cached lsStmd answers; makes no request.
Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, kinds.jsonl and view.json. Rows are review candidates.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402
from lawlean.official_net.hierarchy import hierarchy  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    return run.main("official_hierarchy", "Law hierarchy against law.go.kr lsStmd", hierarchy, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
