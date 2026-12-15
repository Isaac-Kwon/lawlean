#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""B5: references to repealed statutes, deleted units and deleted records, dated.

  python scripts/official_deleted_refs.py --units <stage 01/02 output> [--graph <stage 02 run>] [--cache <dir>] [--plain]

Reads the pinned corpus tables and the cached law.go.kr answers (no request is made). Writes rows.jsonl, summary.json,
README.md, snapshot.jsonl (the cache files read), steps/ and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.versions import deleted_refs  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    run.add_date(ap)
    run.add_graph(ap)
    return run.main("official_deleted_refs", "References to repealed or deleted instruments", deleted_refs, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
