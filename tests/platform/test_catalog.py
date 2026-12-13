# SPDX-License-Identifier: Apache-2.0
import json

import pytest

from lawlean.platform import catalog, closure_index, config, executor
from test_stages import corpus  # noqa: F401  (fixture)


@pytest.fixture
def built(corpus):  # noqa: F811
    cfg = config.load()
    executor.execute(cfg, "01_enumerate")
    executor.execute(cfg, "02_build_graph")
    catalog.build(cfg, say=lambda s: None)
    return cfg


def test_search_and_query(built):
    con = catalog.connect(built)
    sql, params = catalog.search_sql(["시험"], [])
    assert len(catalog.query(con, sql, params)[1]) == 2
    sql, params = catalog.search_sql(["시험"], ["신고"])
    assert [r[0] for r in catalog.query(con, sql, params)[1]] == ["L000001.A1"]
    assert catalog.query(con, "SELECT count(*) FROM laws")[1] == [(1,)]
    for bad in ("DELETE FROM laws", "SELECT 1; SELECT 2", "SET enable_external_access=true",
                "SELECT * FROM read_text('corpus.lock.json')"):
        with pytest.raises(Exception):
            catalog.query(con, bad)
    con.close()


def test_closure(built):
    con = catalog.connect(built)
    index = closure_index.ClosureIndex(con)
    assert index.resolve("시험자") == ["term:L000001#시험자"]
    nodes = [n for n, _, _ in index.query("시험자")]
    assert "L000001.A2" in nodes
    only = [n for n, _, _ in index.query("시험자", include=["신고"])]
    assert "L000001.A2" in only and "term:L000001#시험자" not in only
    without = [n for n, _, _ in index.query("시험자", exclude=["신고"])]
    assert "L000001.A2" not in without and "term:L000001#시험자" in without
    con.close()


def test_sym_and_clauses_tables(built, tmp_path):
    con = __import__("duckdb").connect()
    for name, cols in catalog.TABLES.items():
        con.execute(f"CREATE TABLE {name} ({cols})")
    f = tmp_path / "answers.jsonl"
    part = {"norms": [{"id": "n1", "slot": 0, "kind": "obligation", "subject": "s", "act": "a", "axes": {"obj": "o"}}],
            "vocab": [{"name": "s", "kind": "prim", "arity": 1, "src": "L1.A1"}]}
    f.write_text(json.dumps({"key": "L1.A1", "law": "L1", "ok": True, "part": part}) + "\n", encoding="utf-8")
    catalog._load_sym(con, f, "r")
    assert con.execute("SELECT norm_id, obj, run_id FROM sym_norms").fetchall() == [("n1", "o", "r")]
    assert con.execute("SELECT grp, name FROM sym_symbols").fetchall() == [("L1", "s")]
    c = tmp_path / "clauses.jsonl"
    c.write_text(json.dumps({"uid": "L1.A1", "c": 0, "start": 0, "end": 3, "predicate": {"lemma": "하다"},
                             "candidates": [{"role": "subject", "text": "이 법"}]}) + "\n", encoding="utf-8")
    catalog._load_clauses(con, c)
    assert con.execute("SELECT subject, verb FROM clauses").fetchall() == [("이 법", "하다")]
