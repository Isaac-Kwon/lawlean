#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""H1: amendment reasons of ordinances, classified by rule

  python scripts/official_ordinance_reasons.py --units <stage 01 output> [--cache <dir>] [--laws L ...] [--sample N] [--plain]

Reads the cached ordinList and ordin bodies (no request is made) and vocab/ordinance_reason_rules.tsv. Writes rows.jsonl,
summary.json, README.md, snapshot.jsonl, steps/, governments.jsonl, years.jsonl, rules.jsonl and view.json. The ordinance
bodies are partial: the summary reports the coverage. Rows are review candidates, not errors.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402
from lawlean.official_net.ordinance_reasons import ordinance_reasons  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    return run.main("official_ordinance_reasons", "Amendment reasons of ordinances", ordinance_reasons, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
