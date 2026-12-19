#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""B6: classify the old/new article pairs of the latest amendment of each law (wording / numbering / substantive).

  python scripts/official_amendment_content.py --units <stage 01 output> [--cache <dir>] [--laws L ...] [--sample N] [--plain]

Reads the cached oldAndNew answers (and the oldAndNewList for coverage); makes no request.
Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, amend_laws.jsonl and view.json. Rows are review candidates.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.amend_content import amendment_content  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402

CFG = {"stage": "official_amendment_content", "title": "What the latest amendment changed",
       "title_ko": "최근 개정이 바꾼 내용", "target": "oldAndNew", "list_target": "oldAndNewList",
       "list_serial": "신구법일련번호", "id_key": "법령ID", "serial_key": "법령일련번호", "name_key": "법령명",
       "date_key": "공포일자", "prefix": "L"}


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    return run.main(CFG["stage"], CFG["title"], lambda a, cache, board, dest: amendment_content(a, cache, board, dest, CFG),
                    ap, argv)


if __name__ == "__main__":
    sys.exit(main())
