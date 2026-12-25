#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The statutory maxima behind the article references of the annex general rules. No model is called.

  python scripts/annex_ceilings.py --rules <annex_rules run id, directory or annex_rules.jsonl>
      --tables <annex_tables run id, directory or annex_tables.jsonl> --units <01_enumerate run> [--laws L ...] [--plain]

Writes under the run directory: annex_ceilings.jsonl, rows.jsonl, summary.json, README.md, view.json.
"""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from lawlean.annex.ceilings_run import annex_ceilings  # noqa: E402
from lawlean.official_net import run  # noqa: E402
from lawlean.official_net.article_dates import add_scope  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = run.parser(__doc__)
    add_scope(ap)
    ap.add_argument("--rules", help="annex_rules.jsonl of an annex_rules run (run id, directory or file); default: in --units")
    ap.add_argument("--tables", help="annex_tables.jsonl of an annex_tables run; default: in --units")
    return run.main("annex_ceilings", "Statutory maxima of the annexes", annex_ceilings, ap, argv)


if __name__ == "__main__":
    sys.exit(main())
