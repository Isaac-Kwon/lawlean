#!/usr/bin/env python3
"""뷰어용 색인 만들기: 파이프라인 OUT 디렉터리 → SQLite 한 파일.

파이프라인 파일(jsonl/csv/lean)을 읽기만 한다. 고치지 않는다.
결과 파일 하나(viewer.sqlite)를 데스크톱 앱(Electron)과 웹 서버 모드가 같이 쓴다.

사용:
  python viewer/indexer/build_index.py --out out                    # → out/viewer.sqlite
  python viewer/indexer/build_index.py --out out --db /tmp/v.sqlite --fts law,admrule
  python viewer/indexer/build_index.py --out out --lean-root lean   # Lean Gen 파일까지

본문 전문검색(FTS5 trigram)은 코퍼스별로 켠다. 기본은 law 만 (자치법규까지 켜면 수 GB).
제목 검색은 모든 문서에 대해 항상 된다.
표준 라이브러리만 쓴다 (sqlite3 에 FTS5 가 있어야 함: 파이썬 기본 배포판은 대부분 포함).
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import sqlite3
import sys
import time
from pathlib import Path

SCHEMA_VERSION = 1
CORPORA = ("admrule", "ordinance", "precedent")
UID_RE = re.compile(r"^[LROJ][0-9A-Za-z_]+(@\d+)?(\.[A-Z]\d+(_\d+)?)*$")

SCHEMA = """
CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
CREATE TABLE docs(
  uid TEXT PRIMARY KEY, corpus TEXT, title TEXT, title_norm TEXT, kind TEXT, status TEXT,
  effective TEXT, issuer TEXT, parent_uid TEXT, n_units INTEGER, extra TEXT);
CREATE TABLE units(
  ord INTEGER PRIMARY KEY, uid TEXT UNIQUE, doc_uid TEXT, parent TEXT, kind TEXT,
  label_ko TEXT, title TEXT, text TEXT, deleted INTEGER, path TEXT, tags TEXT);
CREATE TABLE edges(
  id INTEGER PRIMARY KEY, src TEXT, src_doc TEXT, dst TEXT, dst_doc TEXT, kind TEXT, via TEXT,
  surface TEXT, ambiguous INTEGER, missing INTEGER, extra TEXT);
CREATE TABLE terms(
  id TEXT PRIMARY KEY, term TEXT, doc_uid TEXT, defined_in TEXT, form TEXT, scope TEXT, definition_text TEXT);
CREATE TABLE term_uses(src TEXT, term_id TEXT);
CREATE TABLE llm(task TEXT, doc_uid TEXT, key TEXT, ok INTEGER, result TEXT, error TEXT, PRIMARY KEY(task, key));
CREATE TABLE lean_files(doc_uid TEXT PRIMARY KEY, path TEXT, code TEXT, errors TEXT);
CREATE TABLE analysis_rows(file TEXT, rownum INTEGER, row TEXT, PRIMARY KEY(file, rownum));
CREATE TABLE analysis_refs(uid TEXT, file TEXT, rownum INTEGER, col TEXT);
CREATE TABLE open_texture(unit TEXT, doc_uid TEXT, phrase TEXT, category TEXT, lean TEXT, precedents TEXT);
"""

INDEXES = """
CREATE INDEX docs_title ON docs(title_norm);
CREATE INDEX docs_parent ON docs(parent_uid);
CREATE INDEX units_doc ON units(doc_uid);
CREATE INDEX edges_src ON edges(src);
CREATE INDEX edges_dst ON edges(dst);
CREATE INDEX edges_src_doc ON edges(src_doc);
CREATE INDEX edges_dst_doc ON edges(dst_doc);
CREATE INDEX terms_doc ON terms(doc_uid);
CREATE INDEX terms_term ON terms(term);
CREATE INDEX term_uses_src ON term_uses(src);
CREATE INDEX term_uses_term ON term_uses(term_id);
CREATE INDEX llm_doc ON llm(doc_uid);
CREATE INDEX analysis_refs_uid ON analysis_refs(uid);
CREATE INDEX ot_unit ON open_texture(unit);
"""


def say(msg: str) -> None:
    print(msg, file=sys.stderr, flush=True)


def jl(path: Path):
    if not path.exists():
        return
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue


def doc_of(uid: str | None) -> str | None:
    return uid.split(".")[0] if uid else None


def norm(s: str) -> str:
    return re.sub(r"\s+", "", (s or "")).replace("·", "ㆍ")


def batched(conn, sql: str, rows, n: int = 20000) -> int:
    buf, total = [], 0
    for r in rows:
        buf.append(r)
        if len(buf) >= n:
            conn.executemany(sql, buf)
            total += len(buf)
            buf.clear()
    if buf:
        conn.executemany(sql, buf)
        total += len(buf)
    return total


def load_docs(conn, out: Path) -> None:
    def rows():
        for d in jl(out / "laws.jsonl"):
            yield (d["uid"], "law", d.get("title"), d.get("title_norm") or norm(d.get("title")), d.get("kind"),
                   d.get("status"), d.get("effective"), ", ".join(d.get("ministries") or []), d.get("parent_uid"),
                   d.get("n_units"), json.dumps({k: d.get(k) for k in ("law_id", "mst", "promulgated", "original_title", "file")}, ensure_ascii=False))
        for c in CORPORA:
            for d in jl(out / f"docs_{c}.jsonl"):
                title = d.get("title") or d.get("case_no") or d["uid"]
                if c == "precedent":
                    title = " ".join(x for x in (d.get("court"), d.get("decided"), d.get("case_no"), d.get("title")) if x)
                extra = {k: v for k, v in d.items() if k not in ("uid", "title", "kind", "status", "effective", "issuer", "parent_uid", "n_units")}
                yield (d["uid"], c, title, norm(title), d.get("kind") or d.get("case_type"), d.get("status"),
                       d.get("effective") or d.get("decided"), d.get("issuer") or d.get("court"), d.get("parent_uid"),
                       d.get("n_units"), json.dumps(extra, ensure_ascii=False, default=str))
        for d in jl(out / "versions" / "docs_versions.jsonl"):
            yield (d["uid"], "version", d.get("title"), norm(d.get("title")), d.get("kind"), "옛 판본",
                   d.get("effective"), None, None, d.get("n_units"), json.dumps(d, ensure_ascii=False, default=str))
    n = batched(conn, "INSERT OR REPLACE INTO docs VALUES (?,?,?,?,?,?,?,?,?,?,?)", rows())
    say(f"  문서 {n:,}")


def load_units(conn, out: Path) -> None:
    files = [out / "units.jsonl"] + [out / f"units_{c}.jsonl" for c in CORPORA] + [out / "versions" / "units_versions.jsonl"]

    def rows():
        for f in files:
            for u in jl(f):
                yield (u["uid"], u.get("law_uid") or doc_of(u["uid"]), u.get("parent"), u.get("kind"), u.get("label_ko"),
                       u.get("title") or "", u.get("text") or "", int(bool(u.get("deleted"))),
                       json.dumps(u.get("path"), ensure_ascii=False) if u.get("path") else None,
                       json.dumps(u.get("tags"), ensure_ascii=False) if u.get("tags") else None)
    n = batched(conn, "INSERT OR IGNORE INTO units(uid,doc_uid,parent,kind,label_ko,title,text,deleted,path,tags) VALUES (?,?,?,?,?,?,?,?,?,?)", rows())
    say(f"  단위 {n:,}")


EDGE_KEYS = {"src", "dst", "kind", "via", "surface", "ambiguous", "dst_missing"}


def load_edges(conn, out: Path) -> None:
    files = [out / "edges.jsonl"] + [out / f"edges_{c}.jsonl" for c in CORPORA]

    def rows():
        for f in files:
            for e in jl(f):
                dst = e.get("dst") or None
                # 위임은 dst 가 없고 dst_law 로 법령만 가리킨다
                dst_doc = doc_of(dst) or e.get("dst_law") or None
                extra = {k: v for k, v in e.items() if k not in EDGE_KEYS and v not in (None, False, "")}
                yield (e["src"], doc_of(e["src"]), dst, dst_doc, e.get("kind"), e.get("via"), e.get("surface"),
                       int(bool(e.get("ambiguous"))), int(bool(e.get("dst_missing"))),
                       json.dumps(extra, ensure_ascii=False) if extra else None)
    n = batched(conn, "INSERT INTO edges(src,src_doc,dst,dst_doc,kind,via,surface,ambiguous,missing,extra) VALUES (?,?,?,?,?,?,?,?,?,?)", rows())
    say(f"  간선 {n:,}")


def load_terms(conn, out: Path) -> None:
    tf = [out / "terms.jsonl"] + [out / f"terms_{c}.jsonl" for c in CORPORA]
    uf = [out / "term_uses.jsonl"] + [out / f"term_uses_{c}.jsonl" for c in CORPORA]
    n = batched(conn, "INSERT OR IGNORE INTO terms VALUES (?,?,?,?,?,?,?)",
                ((t["id"], t.get("term"), t.get("law_uid"), t.get("defined_in"), t.get("form"), t.get("scope"),
                  t.get("definition_text")) for f in tf for t in jl(f)))
    m = batched(conn, "INSERT INTO term_uses VALUES (?,?)", ((u["src"], u["term_id"]) for f in uf for u in jl(f)))
    say(f"  정의어 {n:,}, 사용 {m:,}")


def load_llm(conn, out: Path) -> None:
    base = out / "llm"
    if not base.exists():
        say("  llm/ 없음 (LLM 단계 전)")
        return
    total = 0
    for tdir in sorted(p for p in base.iterdir() if p.is_dir() and not p.name.startswith("_") and p.name != "lean_errors"):
        def rows(tdir=tdir):
            for f in sorted(tdir.glob("*.jsonl")):
                for r in jl(f):
                    if "key" not in r:
                        continue
                    yield (tdir.name, f.stem, r["key"], int(bool(r.get("ok"))),
                           json.dumps(r.get("result"), ensure_ascii=False) if r.get("ok") else None, r.get("error"))
        # 같은 key 가 재시도로 여러 줄이면 마지막 성공을 남기도록: 실패는 IGNORE, 성공은 REPLACE
        n = 0
        for row in rows():
            conn.execute("INSERT OR REPLACE INTO llm VALUES (?,?,?,?,?,?)" if row[3] else
                         "INSERT OR IGNORE INTO llm VALUES (?,?,?,?,?,?)", row)
            n += 1
        say(f"  llm/{tdir.name}: {n:,}")
        total += n


def load_lean(conn, out: Path, lean_root: Path | None) -> None:
    errdir = out / "llm" / "lean_errors"
    gen = lean_root / "Lawlean" / "Gen" if lean_root else None
    n = 0
    if gen and gen.exists():
        for f in sorted(gen.glob("*.lean")):
            err = errdir / f"{f.stem}.json"
            conn.execute("INSERT OR REPLACE INTO lean_files VALUES (?,?,?,?)",
                         (f.stem, str(f), f.read_text(encoding="utf-8"), err.read_text(encoding="utf-8") if err.exists() else None))
            n += 1
    say(f"  Lean Gen 파일 {n:,}" + ("" if gen else " (--lean-root 미지정)"))


def load_analyses(conn, out: Path) -> None:
    n_rows = n_refs = 0
    for d in ("analysis", "analysis_ext", "open_texture"):
        for f in sorted((out / d).glob("*.csv")) if (out / d).exists() else []:
            name = f"{d}/{f.name}"
            with f.open(encoding="utf-8", newline="") as fh:
                rd = csv.DictReader(fh)
                rows, refs = [], []
                for i, row in enumerate(rd):
                    rows.append((name, i, json.dumps(row, ensure_ascii=False)))
                    for col, val in row.items():
                        if not val or not isinstance(val, str):
                            continue
                        for tok in re.split(r"[;,\s]+", val):
                            if UID_RE.match(tok):
                                refs.append((tok, name, i, col))
                    if len(rows) >= 20000:
                        conn.executemany("INSERT OR REPLACE INTO analysis_rows VALUES (?,?,?)", rows)
                        conn.executemany("INSERT INTO analysis_refs VALUES (?,?,?,?)", refs)
                        n_rows += len(rows); n_refs += len(refs); rows, refs = [], []
                conn.executemany("INSERT OR REPLACE INTO analysis_rows VALUES (?,?,?)", rows)
                conn.executemany("INSERT INTO analysis_refs VALUES (?,?,?,?)", refs)
                n_rows += len(rows); n_refs += len(refs)
    say(f"  분석 행 {n_rows:,}, 단위 연결 {n_refs:,}")
    reg = out / "open_texture" / "registry.jsonl"
    n = batched(conn, "INSERT INTO open_texture VALUES (?,?,?,?,?,?)",
                ((r.get("unit"), r.get("doc") or doc_of(r.get("unit")), r.get("phrase"), r.get("category"), r.get("lean"),
                  json.dumps(r.get("precedents") or [], ensure_ascii=False)) for r in jl(reg)))
    say(f"  불확정개념 출현 {n:,}")


def build_fts(conn, corpora: set[str]) -> None:
    conn.execute("CREATE VIRTUAL TABLE units_fts USING fts5(text, content='units', content_rowid='ord', tokenize='trigram')")
    if corpora:
        q = ",".join("?" * len(corpora))
        conn.execute(f"""INSERT INTO units_fts(rowid, text)
                         SELECT u.ord, u.text FROM units u JOIN docs d ON d.uid = u.doc_uid
                         WHERE d.corpus IN ({q})""", sorted(corpora))
    n = conn.execute("SELECT count(*) FROM units_fts").fetchone()[0]
    say(f"  본문 색인 {n:,} 단위 ({', '.join(sorted(corpora)) or '없음'})")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path, help="파이프라인 출력 디렉터리")
    ap.add_argument("--db", type=Path, help="기본: OUT/viewer.sqlite")
    ap.add_argument("--lean-root", type=Path, help="lean/ 디렉터리 (Lawlean/Gen/*.lean 를 읽음)")
    ap.add_argument("--fts", default="law", help="본문 전문검색 코퍼스: law,admrule,ordinance,precedent,version 또는 all / none")
    args = ap.parse_args()

    out: Path = args.out
    if not (out / "laws.jsonl").exists():
        raise SystemExit(f"{out}/laws.jsonl 없음: 01_enumerate 를 먼저 돌리세요")
    db = args.db or out / "viewer.sqlite"
    tmp = db.with_suffix(db.suffix + ".building")
    tmp.unlink(missing_ok=True)
    fts = {"law", "admrule", "ordinance", "precedent", "version"} if args.fts == "all" else \
        set() if args.fts == "none" else {c.strip() for c in args.fts.split(",") if c.strip()}

    t0 = time.time()
    conn = sqlite3.connect(tmp)
    conn.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA temp_store=MEMORY;")
    conn.executescript(SCHEMA)
    say(f"색인 만들기: {out} → {db}")
    load_docs(conn, out)
    load_units(conn, out)
    load_edges(conn, out)
    load_terms(conn, out)
    load_llm(conn, out)
    load_lean(conn, out, args.lean_root)
    load_analyses(conn, out)
    say("  인덱스…")
    conn.executescript(INDEXES)
    build_fts(conn, fts)
    meta = {"schema_version": SCHEMA_VERSION, "built_at": time.strftime("%Y-%m-%d %H:%M:%S"), "source": str(out.resolve()),
            "fts": sorted(fts)}
    for k in ("docs", "units", "edges", "terms", "llm"):
        meta["n_" + k] = conn.execute(f"SELECT count(*) FROM {k}").fetchone()[0]
    conn.executemany("INSERT INTO meta VALUES (?,?)", [(k, json.dumps(v, ensure_ascii=False)) for k, v in meta.items()])
    conn.commit()
    conn.execute("ANALYZE")
    conn.close()
    tmp.replace(db)
    say(f"끝 ({time.time() - t0:.0f}초): {db} {db.stat().st_size / 1e6:,.0f} MB")


if __name__ == "__main__":
    main()
