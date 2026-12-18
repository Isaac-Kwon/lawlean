#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""G1 and G2: treaty names in the pinned statutes against the law.go.kr treaty records, and the statutes that implement treaties (no network, no model).

  python scripts/treaty_check.py --item treaty-refs --graph <graph run or directory> [--sample 30]

--item: treaty-refs (G1: quoted treaty names and articles resolved to treaty records), treaty-implementation (G2: statute-treaty link table).
Reads the pinned graph run (laws.jsonl, units.jsonl) and the cached trty, trtyList and lsDelegated answers. Without --dest the outputs go to a new run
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
    return cli.main(__doc__, "treaty_check.py", argv)


if __name__ == "__main__":
    sys.exit(main())
