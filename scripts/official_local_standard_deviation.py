#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""N6: numbers of ordinances with the same name compared across governments; the governments far from the majority

  python scripts/official_local_standard_deviation.py --units <stage 01b output dir> [--laws L ...] [--sample N] [--plain]

Reads the stage 01b tables in --units (no request is made). Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/,
sample.jsonl (up to N rows per class, default 30), the extra tables and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_local.standard_deviation import standard_deviation  # noqa: E402
from lawlean.official_local.common import add_sample  # noqa: E402
from lawlean.official_net import run  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_sample(ap)
    return run.main("official_local_standard_deviation", "Deviation from the standard ordinance", standard_deviation, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
