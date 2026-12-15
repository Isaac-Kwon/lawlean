#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""H3: ownership and contacts of administrative rules.

  python scripts/official_rule_owners.py --units <stage 01 output> [--cache <dir>] [--laws L ...] [--sample N] [--plain]

Reads the cached admrulList and admrul bodies (no request is made). Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, owners.jsonl, ministries.jsonl and view.json.
Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402
from lawlean.official_net.rule_owners import rule_owners  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    return run.main("official_rule_owners", "Ownership and contacts of administrative rules", rule_owners, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
