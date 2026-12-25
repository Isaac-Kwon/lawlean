#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""One record for every annex (별표) of the pinned corpus: identity, the article it belongs to, source file and blocks.

  python scripts/annex_text.py --units <stage 01 output> [--graph <stage 02 output>] [--corpus <legalize-kr>]
         [--cache <dir>] [--files <dir>] [--workers N] [--laws L ...] [--sample N] [--plain]

Reads the front matter of the pinned statute files, the licbyl answers and the collected annex files. Makes no request,
writes only under the run directory: annexes.jsonl (all records with paragraphs and tables), rows.jsonl (the same
without blocks, one status per annex), summary.json, README.md, snapshot.jsonl, view.json.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.annex.build import annex_text  # noqa: E402
from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402
from lawlean.platform import config  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    run.add_graph(ap)
    ap.add_argument("--corpus", type=Path, help="pinned legalize-kr checkout; default: <data>/legalize-kr")
    ap.add_argument("--files", type=Path, help="directory of the collected annex files; default: <cache>/files")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="reader processes")
    ap.set_defaults(corpus=config.load().data / "legalize-kr")
    return run.main("annex_text", "Annex text of the pinned corpus", annex_text, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
