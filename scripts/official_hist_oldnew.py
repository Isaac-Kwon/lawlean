#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""B7: our history diff (legalize-kr git history) against the official old/new article tables (oldAndNew).

  python scripts/official_hist_oldnew.py --units <stage 01 output> [--cache <dir>] [--legalize <legalize-kr checkout>] [--laws L ...] [--sample N] [--workers N] [--plain]

Reads the cached oldAndNew answers and the full git history of the legalize-kr checkout (a shallow clone is refused); no request is made.
Writes rows.jsonl (one per law), summary.json, README.md, snapshot.jsonl, steps/, sample.jsonl (up to --sample rows per class, default 30),
per_kind.jsonl, jaccard.jsonl, article_disagreements.jsonl and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_hist import run  # noqa: E402
from lawlean.official_hist.oldnew_agreement import oldnew_agreement  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    ap.add_argument("--legalize", type=Path, help="the legalize-kr checkout (with its full git history); default: <data>/legalize-kr")
    return run.main("official_oldnew_agreement", "Our history diff against the official old/new tables", oldnew_agreement, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
