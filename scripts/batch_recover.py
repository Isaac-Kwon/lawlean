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
from lawlean.llmops import recover, runs  # noqa: E402

STAGE = "batch-recover"


def api():
    from lawlean.claude import Claude
    return Claude()


def run_dir(a) -> Path:
    if a.run_dir:
        a.run_dir.mkdir(parents=True, exist_ok=True)
        return a.run_dir.resolve()
    return (not a.new and runs.latest_run_dir(a.runs, STAGE)) or runs.new_run_dir(a.runs, STAGE)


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


def cmd_fetch(a) -> None:
    c = api()
    rd = run_dir(a)
    stats = recover.fetch_all(c.client, c.download, rd, a.since)
    files = sorted((rd / "batches").glob("*.jsonl"))
    runs.write_manifest(rd, STAGE, params={"command": "fetch-all", "since": a.since, "stats": stats},
                        inputs=[{"source": "Anthropic Message Batches API"}], outputs=files + [rd / "batches.json"],
                        status="failed" if stats["failed"] else "ok")
    print(f"{stats} → {rd}")


def main(argv: list[str] | None = None) -> None:
    ws = runs.workspace()
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--runs", type=Path, default=ws / "out" / "runs")
    common.add_argument("--run-dir", type=Path, help="use this run directory")
    common.add_argument("--new", action="store_true", help="start a new run directory")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("list")
    p.add_argument("--since", default="", help="created at or after (ISO date or time)")
    p.add_argument("--json", action="store_true")
    p.set_defaults(fn=cmd_list)
    p = sub.add_parser("fetch-all", parents=[common])
    p.add_argument("--since", default="")
    p.set_defaults(fn=cmd_fetch)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
