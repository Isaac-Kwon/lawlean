#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""F3: annex counts per law, rule and ordinance, tables against forms.

  python scripts/official_annex_stats.py --units <stage 01 output> [--cache <dir>] [--laws L ...] [--sample N] [--plain]

Reads the cached licbyl, admbyl and ordinbyl lists (no request is made). Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, by_corpus.jsonl and view.json.
Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402
from lawlean.official_net.annex_stats import annex_stats  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    return run.main("official_annex_stats", "Annex counts per instrument", annex_stats, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
