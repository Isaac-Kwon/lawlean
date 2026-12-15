#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""A2: delegation agreement per class against the graph

  python scripts/official_delegation_agreement.py --units <stage 01 output> --graph <stage 02 output> [--cache <dir>] [--laws LAW]... [--sample N] [--plain]

Reads the pinned corpus tables and the cached law.go.kr answers (no request is made). Writes rows.jsonl, summary.json,
README.md, snapshot.jsonl (the cache files read), steps/ and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.delegation import agreement  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    run.add_graph(ap)
    return run.main("official_delegation_agreement", "Delegation agreement per class", agreement, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
