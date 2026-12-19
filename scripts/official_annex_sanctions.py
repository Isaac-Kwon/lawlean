#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""F2: duties that are sanctioned through an annex (title of a sanction annex of the law or its decree/rule).

  python scripts/official_annex_sanctions.py --units <stage 01 output> --graph <stage 03 output dir> [--cache <dir>]
         [--laws L ...] [--sample N] [--plain]

Needs analysis/unsanctioned_duties.csv under --graph and the cached licbyl list; makes no request.
Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, annex_laws.jsonl and view.json. Rows are review candidates.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.annex_sanctions import annex_sanctions  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    run.add_graph(ap)
    add_scope(ap)
    return run.main("official_annex_sanctions", "Duties sanctioned through an annex", annex_sanctions, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
