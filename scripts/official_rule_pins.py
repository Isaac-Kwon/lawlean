#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""B9: pin freshness of administrative rules and ordinances against admrulList and ordinList.

  python scripts/official_rule_pins.py --units <stage 01 output> [--cache <dir>] [--laws L ...] [--sample N] [--plain]

Reads the docs tables of stage 01b (docs_admrule.jsonl, docs_ordinance.jsonl in --units) and the cached admrulList and ordinList (no request is made). Writes rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/ and view.json.
Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402
from lawlean.official_net.rule_pins import rule_pins  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    return run.main("official_rule_pins", "Pin freshness of rules and ordinances", rule_pins, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
