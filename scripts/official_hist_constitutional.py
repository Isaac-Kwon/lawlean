#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""N1: constitutional decisions (헌법불합치, 위헌) cited by amendments, with the lag and any quoted deadline.

  python scripts/official_hist_constitutional.py --units <stage 01 output> [--cache <dir>] [--laws L ...] [--sample N] [--workers N] [--plain]

Reads the cached eflawList and the eflaw bodies (개정문, 제개정이유); no request is made. Writes rows.jsonl, summary.json,
README.md, snapshot.jsonl, steps/, sample.jsonl (up to --sample rows per class, default 30), per_law.jsonl, per_year.jsonl,
lag_distribution.jsonl and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_hist import run  # noqa: E402
from lawlean.official_hist.constitutional import constitutional  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    return run.main("official_constitutional", "Constitutional decisions cited by amendments", constitutional, run.parser(__doc__), argv)


if __name__ == "__main__":
    sys.exit(main())
