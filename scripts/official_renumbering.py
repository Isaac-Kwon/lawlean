#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""B4: references to an old article number after the article was moved.

  python scripts/official_renumbering.py --units <stage 01 output> --graph <stage 02 output> [--cache <dir>]
                                         [--versions latest|all] [--laws L ...] [--sample N] [--plain]

Builds the renumber map from the move marks of the cached eflaw bodies and tests the reference edges of the pinned text
against it (no request is made). Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, renumber_map.jsonl
and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402
from lawlean.official_net.renumbering import renumbering  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    run.add_date(ap)
    run.add_graph(ap)
    add_scope(ap)
    ap.add_argument("--versions", choices=["latest", "all"], default="latest",
                    help="bodies to read per law: the version in force (default) or every cached version")
    return run.main("official_renumbering", "Article renumbering", renumbering, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
