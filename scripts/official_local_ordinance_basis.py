#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""N5b: ordinance articles with duty or penalty wording and no statute article linked or cited

  python scripts/official_local_ordinance_basis.py --units <stage 01b output dir> [--cache <dir>] [--laws L ...] [--sample N] [--plain]

Reads the stage 01b tables in --units and the cached lnkLsOrdJo answers (no request is made). Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/,
sample.jsonl (up to N rows per class, default 30), the extra tables and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_local.ordinance_basis import ordinance_basis  # noqa: E402
from lawlean.official_local.common import add_sample  # noqa: E402
from lawlean.official_net import run  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_sample(ap)
    # no extra options
    return run.main("official_local_ordinance_basis", "Ordinance articles without a statutory basis", ordinance_basis, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
