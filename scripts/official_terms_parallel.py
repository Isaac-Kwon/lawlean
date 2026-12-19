#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""C3: Korean-English parallel articles and glossary candidates.

  python scripts/official_terms_parallel.py --units <stage 01 output> [--graph <stage 02 output>] [--cache <dir>] [--laws L ...] [--sample N] [--plain]

Reads the cached law.go.kr answers (no request is made). Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, sample.jsonl (up to N rows per class),
steps/ and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_terms.parallel import parallel  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    run.add_graph(ap)
    ap.set_defaults(sample=30)
    return run.main("official_parallel_articles", "Korean-English parallel articles and glossary candidates", parallel, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
