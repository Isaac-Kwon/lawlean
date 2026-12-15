#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""A11: pairs of special and general (and basic and individual) laws with the text that supports them.

  python scripts/official_lex_specialis.py --units <stage 01/02 output> [--graph <stage 02 run>] [--cache <dir>] [--plain]

Reads the pinned corpus tables and the cached law.go.kr answers (no request is made). Writes rows.jsonl, summary.json,
README.md, snapshot.jsonl (the cache files read), steps/ and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.links import lex_specialis  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    run.add_graph(ap)
    return run.main("official_lex_specialis", "Special and general law pairs", lex_specialis, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
