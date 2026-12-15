#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""A3: delegations to admin rules (고시) and how they resolve

  python scripts/official_notice_delegation.py --units <stage 01 output> --graph <stage 02 output> [--cache <dir>] [--laws LAW]... [--sample N] [--plain]

Reads the pinned corpus tables and the cached law.go.kr answers (no request is made). Writes rows.jsonl, summary.json,
README.md, snapshot.jsonl (the cache files read), steps/ and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.delegation import notices  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    run.add_graph(ap)
    ap.add_argument("--admrule", type=Path, help="admrule-kr checkout; default: <data>/admrule-kr")
    return run.main("official_notice_delegation", "Delegations to admin rules (고시) and their resolution", notices, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
