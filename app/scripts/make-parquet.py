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
units = {}
for f in (tree / "laws" / "L011357").glob("units*.jsonl"):
    for line in f.read_text(encoding="utf-8").splitlines():
        u = json.loads(line)
        units[u["uid"]] = u["text"]


def clause(uid, n, phrase, subject, obj, target, verb, modality):
    start = units[uid].index(phrase)
    return (uid, n, start, start + len(phrase), subject, obj, target, verb, modality)


rows = [
    clause("L011357.A15.P1", 0, "개인정보처리자는 다음 각 호의 어느 하나에 해당하는 경우에는 개인정보를 수집할 수 있으며",
           "개인정보처리자", "개인정보", "경우", "수집하다", "may"),
    clause("L011357.A15.P1", 1, "그 수집 목적의 범위에서 이용할 수 있다.", None, None, None, "이용하다", "may"),
    clause("L011357.A15.P2", 0, "개인정보처리자는 제1항제1호에 따른 동의를 받을 때에는 다음 각 호의 사항을 정보주체에게 알려야 한다.",
           "개인정보처리자", "동의; 다음 각 호의 사항", "정보주체", "알리다", "obligation"),
]
target = tree / "parquet" / "clauses.parquet"
db = duckdb.connect()
db.execute('CREATE TABLE clauses (uid VARCHAR, clause INTEGER, start INTEGER, "end" INTEGER, subject VARCHAR, '
           "object VARCHAR, target VARCHAR, verb VARCHAR, modality VARCHAR)")
db.executemany("INSERT INTO clauses VALUES (?,?,?,?,?,?,?,?,?)", rows)
db.execute(f"COPY clauses TO '{target.as_posix()}' (FORMAT parquet, COMPRESSION zstd)")
listing = json.loads((tree / "parquet" / "tables.json").read_text(encoding="utf-8"))
listing.append({"table": "clauses", "files": ["parquet/clauses.parquet"], "rows": len(rows), "bytes": target.stat().st_size})
(tree / "parquet" / "tables.json").write_bytes((json.dumps(listing, indent=1) + "\n").encode("utf-8"))
