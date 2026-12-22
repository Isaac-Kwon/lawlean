# SPDX-License-Identifier: Apache-2.0
"""TX4: the reader and drafter view of a tax chain (synthetic fixtures; amounts come from the rows given, not from code)."""
from __future__ import annotations

import json

from lawlean.tax import readerview as rv

N = [
    {"id": "a", "korean": "가금액", "kind": "amount", "stage": "income", "law": "법", "found_by": "pilot_quantities", "status": "in_force",
     "defined_at": [{"uid": "L1.A1.P1", "label": "제1조제1항", "kind": "법률", "status": "in_force"}]},
    {"id": "b", "korean": "나금액", "kind": "amount", "stage": "base", "law": "법", "found_by": "pilot_quantities", "status": "in_force",
     "defined_at": [{"uid": "L1.A2.P1", "label": "제2조제1항", "kind": "법률", "status": "in_force"}]},
    {"id": "c", "korean": "다세액", "kind": "amount", "stage": "tax", "law": "법", "found_by": "pilot_quantities", "status": "in_force",
     "defined_at": [{"uid": "L1.A3", "label": "제3조", "kind": "법률", "status": "in_force"}]},
    {"id": "x", "korean": "정의어", "kind": "defined_term", "stage": None, "law": "법", "found_by": "definition_scan", "defined_at": []},
]
E = [
    {"id": "op1", "kind": "operation", "unit": "L1.A2.P1", "label": "제2조제1항", "file": "법/법률", "operations": ["minus"],
     "operands": [{"node": "a"}], "result": "b", "guard": None, "text": "나금액은 가금액에서 공제한 금액으로 한다.", "status": "in_force",
     "confidence": "alias_match", "cross_status": False},
    {"id": "op2", "kind": "operation", "unit": "L1.A3", "label": "제3조", "file": "법/법률", "operations": ["times"],
     "operands": [{"node": "b"}], "result": "c", "text": "다세액은 나금액에 세율을 곱한다.", "status": "in_force"},
    {"id": "d1", "kind": "delegation", "unit": "L1.A1.P1", "phrase": "대통령령으로 정하는 금액", "context": "ctx", "nodes_near": ["a"],
     "to_units": ["L2.A5"], "to_count": 1, "match": "paragraph", "delegate": "대통령령", "status": "in_force"},
    {"id": "ov1", "kind": "overlay", "overlay": "reduction", "unit": "L9.A6", "file": "특례/법률", "label": "제6조", "heading": "감면",
     "to_node": "c", "status": "in_force"},
]
T = [
    {"id": "table:L1.A3", "unit": "L1.A3", "label": "제3조", "heading": "세율", "status": "in_force", "parse": "parsed", "quantity": None,
     "rows": [{"lower": None, "upper": 100, "text": {"bracket": "100 이하", "tax": "6/100"}, "base": 0, "threshold": 0, "rate_num": 6, "rate_den": 100},
              {"lower": 100, "upper": None, "text": {"bracket": "100 초과", "tax": "6+"}, "base": 6, "threshold": 100, "rate_num": 15, "rate_den": 100}]},
    {"id": "table:U", "unit": "L1.A9", "label": "제9조", "heading": "표", "status": "in_force", "parse": "unparsed", "rows": [], "quantity": None},
]


def view():
    return rv.build(N, E, T)


def test_spine_is_in_stage_order_and_skips_defined_terms():
    v = view()
    assert [s["id"] for s in v["spine"]] == ["a", "b", "c"]
    assert v["notice"].startswith("Review aid, not tax advice")


def test_computed_by_carries_operands_and_article_link():
    b = next(s for s in view()["spine"] if s["id"] == "b")
    assert b["computed_by"][0]["operands"] == ["a"] and b["computed_by"][0]["article"] == "L1.A2"
    assert b["computed_by"][0]["unit"] == "L1.A2.P1"


def test_delegated_amount_overlay_and_table_are_attached():
    v = view()
    a = next(s for s in v["spine"] if s["id"] == "a")
    assert a["delegated"][0]["to_units"] == ["L2.A5"] and a["delegated"][0]["phrase"] == "대통령령으로 정하는 금액"
    c = next(s for s in v["spine"] if s["id"] == "c")
    assert c["tables"] == ["table:L1.A3"] and c["overlays"][0]["article"] == "L9.A6"
    # amounts come straight from the extracted rows
    assert v["tables"][0]["rows"][1]["rate_num"] == 15 and v["tables"][0]["rows"][1]["base"] == 6
    assert v["counts"]["tables_unparsed"] == 1 and len(v["tables"]) == 1


def test_article_impact_runs_downstream_along_operations():
    imp = view()["impact"]
    assert [d["node"] for d in imp["L1.A1"]["downstream"]] == ["b", "c"]
    assert [d["depth"] for d in imp["L1.A1"]["downstream"]] == [1, 2]
    assert imp["L1.A3"]["downstream"] == []
    assert {"node": "c", "roles": ["computes", "defines", "table"]} in imp["L1.A3"]["direct"]
    assert imp["L9.A6"]["direct"] == [{"node": "c", "roles": ["overlay"]}]


def test_reader_impact_adjacency_is_reused():
    radj = {"L1.A1": [("L7.A1", "ref", "x")], "L7.A1": [("L1.A3", "basis", "y")]}
    d = rv.build(N, E, T, radj=radj)["impact"]["L1.A1"]["dependents"]
    assert d == [{"depth": 1, "n": 1, "in_chain": 0}, {"depth": 2, "n": 1, "in_chain": 1}]


def test_view_is_json_and_deterministic(tmp_path):
    a, b = rv.build(N, E, T), rv.build(N, E, T)
    assert json.dumps(a, sort_keys=True) == json.dumps(b, sort_keys=True)
    rv.write(a, tmp_path / "t" / "chain.json")
    assert json.loads((tmp_path / "t" / "chain.json").read_text(encoding="utf-8"))["schema"] == rv.SCHEMA


def test_no_advice_wording_in_view_notice():
    for bad in ("you should", "recommend", "advise you"):
        assert bad not in rv.NOTICE.lower()
