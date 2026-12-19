#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""N7: amendment history statistics from every version: article survival, quick fixes, penalty changes, PA2 complexity.

  python scripts/official_hist_stats.py --units <stage 01 output> [--cache <dir>] [--date YYYYMMDD] [--laws L ...] [--sample N] [--workers N] [--plain]

Reads the cached eflawList and every eflaw body; no request is made. Writes rows.jsonl (quick-fix baselines and penalty changes),
summary.json, README.md, snapshot.jsonl, steps/, sample.jsonl (up to --sample rows per class, default 30), survival.jsonl,
survival_points.jsonl, quick_fixes_by_year.jsonl, quick_fixes_by_kind.jsonl, penalty_changes_by_year.jsonl, penalty_stock.jsonl,
complexity_by_year.jsonl, complexity_per_version.jsonl and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_hist import run  # noqa: E402
from lawlean.official_hist.history_stats import history_stats  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    return run.main("official_history_stats", "Amendment history statistics", history_stats, run.parser(__doc__, date=True), argv)


if __name__ == "__main__":
    sys.exit(main())
