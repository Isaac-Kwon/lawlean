#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""I1 and I2: our parse of the pinned statutes against the law.go.kr bodies of the same MST (no network, no model).

  python scripts/official_parse_check.py --item parse-vs-official --graph <graph run or directory> [--sample 30]

--item: parse-vs-official (I1: 조/항/호/목 segmentation and text unit by unit), unit-hashes (I2: unit text hash agreement).
Reads the pinned graph run (laws.jsonl, units.jsonl) and the cached eflaw bodies. Without --dest the outputs go to a new run
under <workspace>/out/runs/ with a manifest. Results are review candidates, not errors. Screen: progress per phase (q stops);
status lines without a terminal, with --plain or LAWLEAN_TUI=0.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.official_parse import cli  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    return cli.main(__doc__, "official_parse_check.py", argv)


if __name__ == "__main__":
    sys.exit(main())
