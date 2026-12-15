#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""B2: pinned laws that the current law list does not have, with why and since when.

  python scripts/official_repealed.py --units <stage 01/02 output> [--cache <dir>] [--plain]

Reads the pinned corpus tables and the cached law.go.kr answers (no request is made). Writes rows.jsonl, summary.json,
README.md, snapshot.jsonl (the cache files read), steps/ and view.json. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.versions import gone_laws  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    run.add_date(ap)
    return run.main("official_repealed", "Pinned laws missing from the current law list", gone_laws, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
