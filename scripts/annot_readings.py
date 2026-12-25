#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the reading table vocab/readings.tsv against the annotation store (docs/contracts/readings.md). No model is called.

  python scripts/annot_readings.py [--store RUN] [--table FILE] [--json]

A RUN is an annot_import run directory or a records.jsonl file; the newest successful run by default. The check fails
(exit status 1) when a label in the store has no row or more than one, or a row is malformed, and names the labels. Rows
without a label in the store are listed and are not an error. Nothing is written. On a terminal a dashboard is drawn
(q stops); --plain prints status lines.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.annot import irscore_view, readings, store   # noqa: E402
from lawlean.quality import runio                         # noqa: E402


def records_path(ws: Path, value: str | None) -> Path:
    if not value:
        run = store.latest_run(ws)
        if run is None:
            raise SystemExit("no annot_import run found; give --store")
        return run / store.RECORDS
    for p in (Path(value), ws / "out" / "runs" / value):
        if p.is_dir():
            return p.resolve() / store.RECORDS
        if p.is_file():
            return p.resolve()
    raise SystemExit(f"annotation store not found: {value}")


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--store", help="annotation store: an annot_import run directory or a records.jsonl file")
    ap.add_argument("--table", type=Path, default=readings.TABLE, help="reading table (default vocab/readings.tsv)")
    ap.add_argument("--json", action="store_true", help="print the whole result as JSON")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    a = ap.parse_args(argv)
    path = records_path(runio.workspace().resolve(), a.store)
    try:
        rows = readings.read_rows(a.table)
    except (OSError, readings.TableError) as e:
        print(e, file=sys.stderr)
        return 1
    with irscore_view.View("Reading table check", a.plain) as view:
        view.say("count the store")
        with path.open(encoding="utf-8") as fh:
            total = sum(1 for ln in fh if ln.strip())

        def records():
            for n, r in enumerate(store.read_records(path), 1):
                if n % 2000 == 0 or n == total:
                    view.step("read records", n, total)
                yield r
        res = readings.check(rows, records())
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(f"rows {res['rows']} (draft {res['draft_rows']}), labels in the store {res['store_labels']}")
        for s, v in res["sources"].items():
            print(f"  {s}: {v['records']} records, {v['labels']} labels, {v['records_none']} records on a row without reading")
        for title, key in (("labels without a row", "missing"), ("labels with several rows", "repeated"),
                           ("malformed rows", "malformed"), ("rows without a label in the store (not an error)", "unused_rows")):
            print(f"{title}: {len(res[key])}" + "".join(f"\n  {x}" for x in res[key]))
        print("ok" if res["ok"] else "FAILED")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
