#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""A5: how many local governments have an ordinance linked to each delegating statute article

  python scripts/official_local_coverage.py --units <stage 01 output> [--cache <dir>] [--laws LAW]... [--sample N] [--plain]

Reads the pinned law table and the cached law.go.kr answers (lsDelegated, lnkLsOrdJo, ordinList; no request is made).
Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, governments.jsonl, matrix.jsonl, missing.jsonl and
view.json. The ordinance data is partial: the summary reports its coverage. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.local_coverage import local_coverage  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    return run.main("official_local_coverage", "Local implementation coverage of delegating statute articles",
                    local_coverage, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
