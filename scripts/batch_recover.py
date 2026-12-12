#!/usr/bin/env python3
"""Recover Message Batch results from the Anthropic account. Owner-only tool: `list` and `fetch-all` need
ANTHROPIC_API_KEY. Results can be downloaded for 29 days after a batch was created.

  python scripts/batch_recover.py list [--since 2026-12-09] [--json]
  python scripts/batch_recover.py fetch-all [--since …]          # → out/runs/<id>-batch-recover-xxxx/batches/
  python scripts/batch_recover.py plan --out PIPELINE_OUT         # regenerate the plans only (no key)
  python scripts/batch_recover.py map --out PIPELINE_OUT [--recheck]   # custom_id → article (no key)

fetch-all and map work on the newest *-batch-recover run unless --run-dir or --new says otherwise.
map writes <run>/recover_report.md and <run>/sym_run/<name>/ (plan.tsv, answers.jsonl, batch_state.json,
batches/); --recheck then validates each with 13_sym_run.py --recheck. --config FILE replaces the default run
list (haiku_laws, haiku_rest): a JSON list of {"name", "kinds", "exclude_kinds", "scope", "max_articles",
"seed_from"}.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.llmops import recover  # noqa: E402


def api():
    from lawlean.claude import Claude
    return Claude()


def cmd_list(a) -> None:
    rows = recover.list_batches(api().client, a.since)
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=1))
        return
    print("id\tcreated_at\tstatus\trequest_counts\tended_at\tresults_expire_at")
    for d in rows:
        counts = ",".join(f"{k}={v}" for k, v in d["request_counts"].items() if v)
        exp = "expired" if d["archived"] else d["results_expire_at"]
        print("\t".join((d["id"], d["created_at"], d["status"], counts, d["ended_at"], exp)))
    print(f"{len(rows)} batches", file=sys.stderr)


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("--since", default="", help="created at or after (ISO date or time)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_list)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
