#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""A7: delegations from a statute of one ministry to an instrument of another.

  python scripts/official_cross_ministry.py --units <stage 01/02 output> [--cache <dir>] [--plain]

Reads the pinned corpus tables and the cached law.go.kr answers (no request is made). Writes rows.jsonl, summary.json,
README.md, snapshot.jsonl (the cache files read), steps/ and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.links import cross_ministry  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    return run.main("official_cross_ministry", "Delegation across ministries", cross_ministry, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
