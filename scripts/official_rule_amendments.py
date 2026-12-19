#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""B10: classify the old/new article pairs of the latest amendment of each administrative rule (partial data).

  python scripts/official_rule_amendments.py --units <stage 01 output> [--cache <dir>] [--laws L ...] [--sample N] [--plain]

Reads the cached admrulOldAndNew answers (and the admrulOldAndNewList for coverage); makes no request.
Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, amend_laws.jsonl and view.json. Rows are review candidates.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402
from lawlean.official_net.rule_amend import CFG, rule_amendments  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    return run.main(CFG["stage"], CFG["title"], rule_amendments, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
