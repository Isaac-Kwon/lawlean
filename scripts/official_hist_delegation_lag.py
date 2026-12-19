#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""N2: lag between a statute's delegation clause and the decree or rule article that carries it out.

  python scripts/official_hist_delegation_lag.py --units <stage 01 output> [--cache <dir>] [--date YYYYMMDD] [--laws L ...] [--sample N] [--workers N] [--plain]

Reads the cached eflawList, lsDelegated and the eflaw bodies of the statutes and their delegates; no request is made. Writes rows.jsonl,
summary.json, README.md, snapshot.jsonl, steps/, sample.jsonl (up to --sample rows per class, default 30), per_ministry.jsonl,
per_delegate_ministry.jsonl, per_year.jsonl, lag_distribution.jsonl, open_delegations.jsonl and view.json. Rows are review candidates.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_hist import run  # noqa: E402
from lawlean.official_hist.delegation_lag import delegation_lag  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    return run.main("official_delegation_lag", "Delegated legislation lag", delegation_lag, run.parser(__doc__, date=True), argv)


if __name__ == "__main__":
    sys.exit(main())
