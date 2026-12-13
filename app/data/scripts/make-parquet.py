# SPDX-License-Identifier: Apache-2.0
"""Query tables of the fixture tree: parquet/ built the way the Pages workflow does it, plus a small clauses table.

    python scripts/make-parquet.py [path to lawlean-data]     (run after `npm run fixtures`; needs duckdb)
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import duckdb

root = Path(__file__).resolve().parents[1]
tree = root / "fixtures" / "export"
data_repo = Path(sys.argv[1]) if len(sys.argv) > 1 else root.parent / "lawlean-data"
subprocess.run([sys.executable, str(data_repo / "scripts" / "build_parquet.py"), str(tree)], check=True)

# Clause rows in the shape of the catalog table (export.md §7); illustrative, like the fixture's sym content.
rows = [tuple(r) for r in json.loads((root / "fixtures" / "clauses.json").read_text(encoding="utf-8"))]
target = tree / "parquet" / "clauses.parquet"
db = duckdb.connect()
db.execute('CREATE TABLE clauses (uid VARCHAR, clause INTEGER, start INTEGER, "end" INTEGER, subject VARCHAR, '
           "object VARCHAR, target VARCHAR, verb VARCHAR, modality VARCHAR)")
db.executemany("INSERT INTO clauses VALUES (?,?,?,?,?,?,?,?,?)", rows)
db.execute(f"COPY clauses TO '{target.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
listing = json.loads((tree / "parquet" / "tables.json").read_text(encoding="utf-8"))
listing.append({"table": "clauses", "files": ["parquet/clauses.parquet"], "rows": len(rows), "bytes": target.stat().st_size})
(tree / "parquet" / "tables.json").write_bytes((json.dumps(listing, indent=1) + "\n").encode("utf-8"))
