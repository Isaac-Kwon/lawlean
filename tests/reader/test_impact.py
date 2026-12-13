# SPDX-License-Identifier: Apache-2.0
import json

import pytest

from lawlean.reader import graphio, impact

from .conftest import ANALYSES, GRAPH, real

TODAY = "2026-12-09"


@pytest.fixture(scope="module")
def g(tiny):
    return graphio.load_graph(tiny["graph"])


def rows(g, **kw):
    out = {}
    for r in impact.build(g, TODAY, kw.get("max_depth", 3), kw.get("cap", 300)):
        if "uid" in r:
            out[r["uid"]] = r
        else:
            out["_stats"] = r
    return out


def test_graph_load_counts(g):
    assert g.counts["articles"] == 8
    assert g.counts["ref_same_article"] == 1          # P2 -> P1 of the same article is not a dependent
    assert g.counts["ref_law_level"] == 1
    assert g.counts["ref_unresolved"] == 1
    assert g.arts["L000001.A5"].deleted and g.arts["L000001.A3"].label == "제3조"


def test_direct_dependents_with_kind_and_unit(g):
    r = rows(g)["L000001.A3"]
    d1 = {(e["article"], e["kind"]) for e in r["entries"] if e["depth"] == 1}
    assert d1 == {("L000001.A4", "ref"), ("L000001.A4", "mutatis"), ("L000002.A1", "basis"), ("L000003.A1", "ref")}
    basis = next(e for e in r["entries"] if e["kind"] == "basis")
    assert basis["src_units"] == ["L000002.A1"] and basis["target_units"] == ["L000001.A3.P1"] and basis["via"] == ["parent"]
    assert r["counts"]["1"] == {"all": 3, "later": 1}                # 갑법 제4조, 시행령 제1조, 을법 제1조 (later text)
    assert r["laws_d1"] == 3


def test_depth_two_follows_the_chain(g):
    r = rows(g)["L000001.A3"]
    d2 = [e for e in r["entries"] if e["depth"] == 2]
    assert [(e["article"], e["from"], e["kind"]) for e in d2] == [("L000002.A2", "L000002.A1", "ref")]
    assert r["counts"]["2"]["all"] == 1 and "3" not in r["counts"]


def test_lower_rules_down_to_admrule_and_ordinance(g):
    r = rows(g)["L000001.A3"]
    levels = [x["level"] for x in r["lower"]]
    assert levels.count("law") == 1 and levels.count("admrule") == 1
    assert levels.count("ordinance") == 20                           # sample is capped, the count is not
    assert r["lower_counts"]["ordinance"] == 30
    assert next(x for x in r["lower"] if x["level"] == "law")["dst"] == "L000002"
    adm = next(x for x in r["lower"] if x["level"] == "admrule")
    assert adm["dst"] == "R100" and adm["unit"] == "L000001.A3.P2"   # points to the delegating unit


def test_row_hooks_and_lineage(g):
    r = rows(g)["L000001.A3"]
    assert r["bodies"] is None                                        # hook for PA9
    assert r["lineage"]["graph_run"] == g.run_id and r["lineage"]["rule"] == "reader_impact/1"
    assert r["later_text"] is False


def test_cap_marks_truncation(g):
    r = rows(g, cap=2)["L000001.A3"]
    assert len(r["entries"]) == 2 and r["entries_truncated"] is True and r["counts"]["1"]["all"] == 3


def test_deterministic(g):
    a = json.dumps(list(rows(g).values()), ensure_ascii=False, sort_keys=True)
    b = json.dumps(list(rows(g).values()), ensure_ascii=False, sort_keys=True)
    assert a == b


def test_stats_split_by_in_force_status(g):
    st = rows(g)["_stats"]
    assert st["sizes"]["in_force"]["d1"]["n"] + st["sizes"]["later_text"]["d1"]["n"] == st["articles"]
    assert st["sizes"]["later_text"]["d1"]["n"] == 1


def test_unit_rows_list_cited_subunits(g):
    u = {r["uid"]: r for r in impact.unit_rows(g)}
    assert "L000001.A3.P1" in u and u["L000001.A3.P1"]["entries"][0]["src"] == "L000002.A1"


def test_naive_scan_agrees_with_the_index(g):
    h = impact.hand_check(g, "L000001.A3", "tiny")
    assert h["match"] and h["naive"] == {"basis": 1, "mutatis": 1, "ref": 2}


def test_run_writes_files_and_report(tiny, tmp_path):
    cfg = {"graph": tiny["graph"], "analyses": None, "max_depth": 3, "cap": 300, "today": TODAY,
           "checks": [("L000001.A3", "tiny")]}
    res = impact.run(cfg, lambda n: tmp_path / n, {}, lambda s: None)
    assert res["counts"]["rows"] > 0
    for n in res["outputs"]:
        assert (tmp_path / n).exists()
    assert "in_force" in (tmp_path / "impact_report.md").read_text(encoding="utf-8")
    assert res["stats"]["hand_checks"][0]["match"]


# ---- the adopted run: the five hand-picked articles and the cross-checks ----------------------------------------------

@pytest.fixture(scope="module")
def real_rows():
    g = graphio.load_graph(GRAPH)
    out = {r["uid"]: r for r in impact.build(g, TODAY, 3, 300) if "uid" in r}
    return g, out


@real
@pytest.mark.parametrize("uid,why", impact.HAND_PICKED)
def test_hand_picked_articles_match_an_independent_scan(real_rows, uid, why):
    g, _ = real_rows
    h = impact.hand_check(g, uid, why)
    assert h["match"], h["diff"]


@real
def test_gongjeung_13_dependents_by_hand(real_rows):
    """공증법 제13조: cited by 제9조 and applied with 준용 by 제17조, 제22조, 제27조, 제32조 (read in the statute)."""
    _, rows_ = real_rows
    r = rows_["L000004.A13"]
    d1 = {(e["article"], e["kind"]) for e in r["entries"] if e["depth"] == 1}
    assert {a for a, k in d1 if k == "mutatis"} == {"L000004.A17", "L000004.A22", "L000004.A27", "L000004.A32"}
    assert ("L000004.A9", "ref") in d1


@real
def test_top_of_the_ranking_is_stable(real_rows):
    g, rows_ = real_rows
    best = max((r["counts"]["1"]["all"], u) for u, r in rows_.items() if not r["later_text"] and "1" in r["counts"])
    assert best[1] == "L009199.A36"                                   # 전자정부법 제36조
