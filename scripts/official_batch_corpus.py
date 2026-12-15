#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""B1: which version of each law the submitted model batches used, where it differs from the pinned corpus.

  python scripts/official_batch_corpus.py --units <stage 01/02 output> [--cache <dir>] [--plain]

Reads the pinned corpus tables and the cached law.go.kr answers (no request is made). Writes rows.jsonl, summary.json,
README.md, snapshot.jsonl (the cache files read), steps/ and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.versions import batch_corpus  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    ap.add_argument("--batch-laws", type=Path, default=ROOT / "out" / "laws.jsonl",
                    help="laws.jsonl of the corpus the batches were made from (default: the legacy out/ of the checkout)")
    ap.add_argument("--batch-plan", type=Path, help="plan.tsv of the batch run: adds the number of articles sent per law")
    return run.main("official_batch_corpus", "Corpus version of the submitted batches", batch_corpus, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
