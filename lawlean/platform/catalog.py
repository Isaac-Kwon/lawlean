# SPDX-License-Identifier: Apache-2.0
"""Analytic catalog out/index/lawlean.duckdb, rebuilt from runs (export.md §7 table names).

For each artifact the source is: an explicitly given run, else current/<producing stage>, else the newest usable
imported run that has it. `catalog_sources` records the choice.
"""
from __future__ import annotations

import json
import os
import shutil
from pathlib import Path

import duckdb

from lawlean.corpus.parents import fix_parents
from lawlean.graph import closure

from . import pins, runs
from .config import Config

# artifact -> stages whose current run may provide it
PRODUCERS = {"laws": ("01_enumerate",), "units": ("01_enumerate",), "edges": ("02_build_graph",),
             "terms": ("02_build_graph",), "term_uses": ("02_build_graph",), "law_dates": (), "clauses": (),
             "sym_answers": ("15_sym_merge", "13_sym_run")}
CORE = ("laws", "units", "edges")

TABLES = {
    "laws": "law_uid VARCHAR, law_id VARCHAR, mst BIGINT, title VARCHAR, kind VARCHAR, status VARCHAR, "
            "promulgated DATE, effective DATE, issued DATE, parent_uid VARCHAR",
    "units": "uid VARCHAR, parent VARCHAR, law_uid VARCHAR, article VARCHAR, kind VARCHAR, label_ko VARCHAR, "
             "title VARCHAR, text VARCHAR, deleted BOOLEAN",
    "edges": "src VARCHAR, src_law VARCHAR, dst VARCHAR, dst_law VARCHAR, kind VARCHAR, via VARCHAR, "
             "surface VARCHAR, ambiguous BOOLEAN",
    "terms": "term_id VARCHAR, term VARCHAR, law_uid VARCHAR, defined_in VARCHAR, form VARCHAR, scope VARCHAR",
    "term_uses": "term_id VARCHAR, src VARCHAR",
    "law_dates": "law_uid VARCHAR, mst BIGINT, promulgated DATE, effective DATE, issued DATE, number VARCHAR, "
                 "status VARCHAR",
    "sym_norms": "article VARCHAR, law_uid VARCHAR, norm_id VARCHAR, slot VARCHAR, kind VARCHAR, subject VARCHAR, "
                 "cond VARCHAR, act VARCHAR, exempt VARCHAR, alt VARCHAR, tgt VARCHAR, tgt_class VARCHAR, "
                 "obj VARCHAR, obj_class VARCHAR, run_id VARCHAR",
    "sym_symbols": "grp VARCHAR, name VARCHAR, kind VARCHAR, arity INTEGER, src VARCHAR",
    "clauses": "uid VARCHAR, clause INTEGER, start INTEGER, \"end\" INTEGER, subject VARCHAR, object VARCHAR, "
               "target VARCHAR, verb VARCHAR, modality VARCHAR",
}


class CatalogError(Exception):
    pass


def db_path(cfg: Config) -> Path:
    return cfg.out / "index" / "lawlean.duckdb"


def select_sources(cfg: Config, explicit: list[str] | None = None) -> dict[str, tuple[runs.Run, dict]]:
    store = runs.Store(cfg.out, cfg.workspace)
    pinned = pins.pinned()
    given = [store.get(r) for r in explicit or []]
    imported = [r for r in store.all()[::-1] if r.m["origin"] == "imported" and not store.adoption_problem(r, pinned)]
    found = {}
    for artifact, producers in PRODUCERS.items():
        current = [c for s in producers if (c := store.current(s))]
        for run in (*given, *current, *imported):
            out = run.outputs(artifact)
            if out:
                found[artifact] = (run, out[0])
                break
    missing = [a for a in CORE if a not in found]
    if missing:
        raise CatalogError(f"no run provides {', '.join(missing)}; run 01/02 or `lawlean-cli legacy import`")
    return found


def _sql_str(p) -> str:
    return "'" + str(p).replace("\\", "/").replace("'", "''") + "'"


def _json_source(path: Path, columns: dict[str, str]) -> str:
    cols = ", ".join(f"'{k}': '{v}'" for k, v in columns.items())
    return (f"read_json({_sql_str(path)}, format='newline_delimited', maximum_object_size=67108864, "
            f"columns={{{cols}}})")


def _load_rule_tables(con, src) -> None:
    def path(a):
        run, out = src[a]
        return run.path(out)

    s, i, b = "VARCHAR", "BIGINT", "BOOLEAN"
    con.execute("INSERT INTO laws SELECT uid, law_id, mst, title, kind, status, try_cast(promulgated AS DATE), "
                "try_cast(effective AS DATE), NULL, parent_uid FROM " + _json_source(path("laws"), {
                    "uid": s, "law_id": s, "mst": i, "title": s, "kind": s, "status": s, "promulgated": s,
                    "effective": s, "parent_uid": s}))
    with path("laws").open(encoding="utf-8") as fh:                     # the file of an older run may name the wrong
        changed = fix_parents(json.loads(line) for line in fh if line.strip())      # namesake as parent
    for uid, key, _, new in changed:
        if key == "parent_uid":
            con.execute("UPDATE laws SET parent_uid = ? WHERE law_uid = ?", [new, uid])
    con.execute("INSERT INTO units SELECT uid, parent, split_part(uid, '.', 1), "
                "nullif(regexp_extract(uid, '^[^.]+\\.A[^.]+'), ''), kind, label_ko, title, text, deleted FROM "
                + _json_source(path("units"), {"uid": s, "parent": s, "kind": s, "label_ko": s, "title": s,
                                               "text": s, "deleted": b}))
    con.execute("INSERT INTO edges SELECT src, split_part(src, '.', 1), dst, "
                "coalesce(dst_law, split_part(dst, '.', 1)), kind, via, surface, ambiguous FROM "
                + _json_source(path("edges"), {"src": s, "dst": s, "dst_law": s, "kind": s, "via": s,
                                               "surface": s, "ambiguous": b}))
    if "terms" in src:
        con.execute("INSERT INTO terms SELECT id, term, law_uid, defined_in, form, scope FROM " + _json_source(
            path("terms"), {"id": s, "term": s, "law_uid": s, "defined_in": s, "form": s, "scope": s}))
    if "term_uses" in src:
        con.execute("INSERT INTO term_uses SELECT term_id, src FROM "
                    + _json_source(path("term_uses"), {"term_id": s, "src": s}))
    if "law_dates" in src:
        con.execute("INSERT INTO law_dates SELECT uid, try_cast(mst AS BIGINT), try_cast(promulgated_iso AS DATE), "
                    "try_cast(effective_iso AS DATE), try_cast(issued AS DATE), number, status FROM " + _json_source(
                        path("law_dates"), {"uid": s, "mst": s, "promulgated_iso": s,
                                            "effective_iso": s, "issued": s, "number": s, "status": s}))


def _text(v):
    return v if v is None or isinstance(v, str) else json.dumps(v, ensure_ascii=False)


def _load_clauses(con, path: Path) -> None:
    rows = []
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            c = json.loads(line)
            roles = {r: "; ".join(x["text"] for x in c.get("candidates", []) if x["role"] == r) or None
                     for r in ("subject", "object", "target")}
            rows.append((c["uid"], c["c"], c["start"], c["end"], roles["subject"], roles["object"], roles["target"],
                         (c.get("predicate") or {}).get("lemma"), _text(c.get("modality"))))
    if rows:
        con.executemany("INSERT INTO clauses VALUES (?,?,?,?,?,?,?,?,?)", rows)


def _load_sym(con, path: Path, run_id: str) -> None:
    """The last accepted answer per article of an answers.jsonl."""
    last = {}
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            if r.get("ok") and r.get("part"):
                last[r["key"]] = r
    parent = dict(con.execute("SELECT law_uid, parent_uid FROM laws").fetchall())
    norms, symbols = [], {}
    for key, r in sorted(last.items()):
        law = r["law"]
        for n in r["part"].get("norms") or []:
            axes = n.get("axes") or {}
            norms.append((key, law, n.get("id"), _text(n.get("slot")), n.get("kind"),
                          *[_text(n.get(f)) for f in ("subject", "cond", "act", "exempt", "alt")],
                          *[_text(n.get(f) or axes.get(f)) for f in ("tgt", "tgt_class", "obj", "obj_class")], run_id))
        grp = parent.get(law) or law
        for v in r["part"].get("vocab") or []:
            symbols.setdefault((grp, v["name"]), (grp, v["name"], v.get("kind"), v.get("arity"), v.get("src")))
    if norms:
        con.executemany(f"INSERT INTO sym_norms VALUES ({','.join('?' * 15)})", norms)
    if symbols:
        con.executemany("INSERT INTO sym_symbols VALUES (?,?,?,?,?)", list(symbols.values()))


def _build_closure(con, cfg: Config, src, say) -> None:
    """closure_edges and name_index, with the graph rules of lawlean.graph.closure.build (18_closure.py)."""
    work = cfg.out / "index" / "work"
    shutil.rmtree(work, ignore_errors=True)          # our own hard links only
    work.mkdir(parents=True)
    for artifact, name in (("laws", "laws.jsonl"), ("units", "units.jsonl"), ("edges", "edges.jsonl"),
                           ("terms", "terms.jsonl"), ("term_uses", "term_uses.jsonl")):
        if artifact in src:
            run, out = src[artifact]
            try:
                os.link(run.path(out), work / name)
            except OSError:
                shutil.copyfile(run.path(out), work / name)
    sym = None
    if "sym_answers" in src:
        run, out = src["sym_answers"]
        sym = run.path(out)
    g = closure.build(work, sym, say=say)
    dump = work / "closure_edges.jsonl"
    with dump.open("w", encoding="utf-8", newline="\n") as fh:
        for a, edges in g.fwd.items():
            for rel, b in edges:
                fh.write(json.dumps({"src": a, "rel": rel, "dst": b}, ensure_ascii=False) + "\n")
    s = "VARCHAR"
    con.execute("CREATE TABLE closure_edges AS SELECT DISTINCT src, rel, dst FROM "
                + _json_source(dump, {"src": s, "rel": s, "dst": s}) + " ORDER BY src, rel, dst")
    con.execute("CREATE TABLE name_index AS "
                "WITH nodes AS (SELECT src AS node FROM closure_edges UNION SELECT dst FROM closure_edges) "
                "SELECT CASE WHEN node LIKE 'term:%' THEN substr(node, strpos(node, '#') + 1) "
                "WHEN node LIKE 'sym:%' THEN split_part(node, ':', 3) ELSE split_part(node, ':', 2) END AS name, "
                "node, split_part(node, ':', 1) AS kind FROM nodes "
                "WHERE regexp_matches(node, '^(term|sym|base):') "
                "UNION ALL SELECT title, law_uid, 'law' FROM laws ORDER BY name, node")
    shutil.rmtree(work)


SWAP_TRIES = 50          # times 0.1 s: how long a build waits for readers to close the catalog


def _pending(target: Path) -> Path:
    """A finished build that could not replace the catalog because a reader held it open (Windows)."""
    return target.with_name(target.name + ".new")


def build(cfg: Config, explicit: list[str] | None = None, with_closure: bool = True, say=print) -> Path:
    """Write the catalog to a temporary file and replace the old one when complete."""
    src = select_sources(cfg, explicit)
    target = db_path(cfg)
    target.parent.mkdir(parents=True, exist_ok=True)
    tmp = target.with_name(target.name + ".tmp")
    tmp.unlink(missing_ok=True)
    con = duckdb.connect(str(tmp))
    try:
        for name, cols in TABLES.items():
            con.execute(f"CREATE TABLE {name} ({cols})")
        say("loading tables")
        _load_rule_tables(con, src)
        if "clauses" in src:
            run, out = src["clauses"]
            _load_clauses(con, run.path(out))
        if "sym_answers" in src:
            run, out = src["sym_answers"]
            _load_sym(con, run.path(out), run.id)
        con.execute("CREATE VIEW law_versions AS SELECT law_uid, mst, promulgated, effective, status FROM laws")
        con.execute("CREATE TABLE catalog_sources (artifact VARCHAR, run_id VARCHAR, sha256 VARCHAR)")
        con.executemany("INSERT INTO catalog_sources VALUES (?,?,?)",
                        [(a, r.id, o["sha256"]) for a, (r, o) in sorted(src.items())])
        if with_closure:
            say("building the closure index")
            _build_closure(con, cfg, src, say)
    finally:
        con.close()
    new = _pending(target)
    try:
        runs.replace(tmp, new, SWAP_TRIES)
    except PermissionError:
        raise CatalogError(f"a reader holds {new}; close it and build again") from None
    try:
        runs.replace(new, target, SWAP_TRIES)
    except PermissionError:
        say(f"the catalog is open elsewhere: the new one stays at {new.name} until it is closed")
        return new
    return target


# ---------- queries ----------

def connect(cfg: Config, limits: dict | None = None) -> duckdb.DuckDBPyConnection:
    """Read-only, no file or network access, and the setting cannot be turned back on."""
    p = db_path(cfg)
    new = _pending(p)
    if new.is_file():
        try:
            os.replace(new, p)
        except OSError:
            if new.is_file():
                p = new                     # still held: read the newer build where it is
    if not p.is_file():
        raise CatalogError("no catalog; run `lawlean-cli index build`")
    con = duckdb.connect(str(p), read_only=True, config={"enable_external_access": False, **(limits or {})})
    try:
        con.execute("SET lock_configuration = true")
    except duckdb.InvalidInputException as e:
        if "lock_configuration" not in str(e) and "has been locked" not in str(e):
            raise
        # newer DuckDB shares one instance per file in a process and it is already locked
    return con


def query(con, sql: str, params: list | None = None, limit: int = 1000) -> tuple[list[str], list[tuple], bool]:
    """One SELECT (or WITH) statement -> (columns, rows, truncated)."""
    stmts = duckdb.extract_statements(sql)
    if len(stmts) != 1 or stmts[0].type != duckdb.StatementType.SELECT:
        raise CatalogError("only a single SELECT statement is allowed")
    cur = con.execute(stmts[0], params or [])
    rows = cur.fetchmany(limit + 1)
    return [c[0] for c in cur.description], rows[:limit], len(rows) > limit


def search_sql(include: list[str], exclude: list[str], norm_kind: str | None = None,
               law: str | None = None) -> tuple[str, list]:
    """Articles whose text (all sub-units together) holds every `include` phrase and no `exclude` phrase."""
    where, params = ["article IS NOT NULL", "NOT deleted"], []
    if law:
        where.append("law_uid = ?")
        params.append(law)
    if norm_kind:
        where.append("article IN (SELECT article FROM sym_norms WHERE kind = ?)")
        params.append(norm_kind)
    having = []
    for phrase in include:
        having.append("bool_or(contains(text, ?))")
        params.append(phrase)
    for phrase in exclude:
        having.append("NOT bool_or(contains(text, ?))")
        params.append(phrase)
    sql = f"SELECT article, law_uid FROM units WHERE {' AND '.join(where)} GROUP BY article, law_uid"
    if having:
        sql += " HAVING " + " AND ".join(having)
    return sql, params
