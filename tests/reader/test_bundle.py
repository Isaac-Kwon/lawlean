# SPDX-License-Identifier: Apache-2.0
"""One group of tests per bundle part (mutatis, terms, delegation, effective, decisions), plus budget and run."""
import json

import pytest

from lawlean.reader import bundle, graphio

from .conftest import ANALYSES, EXTRACT, GRAPH, real

TODAY = "2026-12-09"


@pytest.fixture(scope="module")
def ctx(tiny):
    g = graphio.load_graph(tiny["graph"])
    cc = bundle.scan_cc(g.laws, tiny["ws"] / "data" / "legalize-kr")
    c = bundle.Ctx(g, tiny["extract"], TODAY, set(), [], cc)
    c.load_mutatis(tiny["extract"] / "mutatis.jsonl")
    c.load_terms(tiny["graph"])
    return c


def make(ctx, uid, budget=20000):
    idx = bundle.law_buchik_index(ctx, ctx.g.arts[uid].law)
    return bundle.build_bundle(ctx, uid, {"R100": "신고 방법 고시"}, idx, budget)


# ---- part: mutatis ----------------------------------------------------------------------------------------------

def test_mutatis_target_text_and_rule_based_substitution(ctx):
    b = make(ctx, "L000001.A4")
    m = b["mutatis"][0]
    assert m["unit"] == "L000001.A4" and m["status"] == "decided"
    t = m["targets"][0]
    assert t["uid"] == "L000001.A3" and t["label"] == "제3조" and "갑은 신고하여야 한다." in t["text"]
    assert "갑은 대통령령으로 정하는 바에 따라" in t["text"]            # sub-units are part of the target text
    assert m["substitutions"] == [{"from": "갑", "to": "을", "rule_based": True}]
    assert m["substitutions_rule_based"] is True and "uncertain" not in m


def test_mutatis_without_target_is_marked_uncertain(ctx):
    ctx.g.mutatis["L000001.A1"].append({"src": "L000001.A1", "kind": "mutatis", "surface": "준용한다", "negated": False,
                                        "record": {"rule": "mutatis/1", "status": "undecided"}})
    try:
        m = make(ctx, "L000001.A1")["mutatis"][0]
        assert m["uncertain"] is True and m["targets"] == []
    finally:
        ctx.g.mutatis["L000001.A1"].clear()


# ---- part: terms ------------------------------------------------------------------------------------------------

def test_terms_used_and_defined(ctx):
    b = make(ctx, "L000001.A3")
    used = {t["term"]: t for t in b["terms"]["used"]}
    assert set(used) == {"갑"}
    assert used["갑"]["form"] == "main" and used["갑"]["defined_in"] == "L000001.A2.I1" and used["갑"]["n_uses"] == 1
    ab = b["terms"]["defines"][0]                    # 을 is an abbreviation defined in this article
    assert ab["term"] == "을" and ab["form"] == "abbr" and ab["uncertain"] is True
    assert ab["defined_at"].startswith("제3조제1항 갑은") and ab["units"] == ["L000001.A3.P2"]


def test_terms_defined_in_the_article_itself(ctx):
    b = make(ctx, "L000001.A2")
    assert [t["term"] for t in b["terms"]["defines"]] == ["갑"]


# ---- part: delegation -------------------------------------------------------------------------------------------

def test_delegation_chain_down(ctx):
    d = make(ctx, "L000001.A3")["delegation"]
    assert [(x["dst"], x["dst_title"]) for x in d["delegates"]] == [("L000002", "갑법 시행령")]
    la = {(x["article"], x["depth"]) for x in d["lower_articles"]}
    assert ("L000002.A1", 1) in la and ("L000002.A2", 2) not in la     # 제2조 cites 제1조 by plain ref, not as basis
    assert d["admrule"][0]["dst"] == "R100" and d["admrule"][0]["title"] == "신고 방법 고시"
    assert d["n_ordinance"] == 30 and len(d["ordinance"]) == bundle.LIMITS["ordinance"]


def test_delegation_upper_basis(ctx):
    d = make(ctx, "L000002.A1")["delegation"]
    assert d["upper"][0]["article"] == "L000001.A3" and d["upper"][0]["target_unit"] == "L000001.A3.P1"


# ---- part: effective dates and 부칙 -----------------------------------------------------------------------------

def test_effective_later_text_flag_and_clause(ctx):
    b = make(ctx, "L000003.A1")
    e = b["effective"]
    assert b["later_text"] is True and b["in_force"] is False and e["later_text"] is True
    assert e["effective"] == "2030-01-01" and e["reference_date"] == TODAY
    assert "2030년 1월 1일부터 시행" in e["latest_buchik"]["effective_clause"]["text"]
    assert [m["label"] for m in e["mentions"]] == ["제2조"]
    assert e["mentions"][0]["transitional"]["applies_old"] is True and e["mentions"][0]["uncertain"] is True


def test_effective_buchik_mentions_skip_other_law_amendments(ctx):
    e = make(ctx, "L000001.A3")["effective"]
    assert e["later_text"] is False
    labels = [m["label"] for m in e["mentions"]]
    assert labels == ["제2조"]                       # 제3조 (다른 법령의 개정) and 「을법」 제3조 are not ours


# ---- part: decisions --------------------------------------------------------------------------------------------

def test_decisions_from_law_text_annotation(ctx):
    d = make(ctx, "L000001.A3")["decisions"]
    assert len(d) == 1 and d[0]["kind"] == "unconstitutional" and d[0]["decided"] == "2011-06-30"
    assert d[0]["source"] == "law_text_annotation" and "헌법재판소" in d[0]["raw"]
    assert make(ctx, "L000001.A4")["decisions"] == []


# ---- budget, lineage, determinism --------------------------------------------------------------------------------

def test_budget_cuts_texts_first_and_says_so(ctx):
    full = make(ctx, "L000001.A4", 10**9)
    small = make(ctx, "L000001.A4", bundle.size_of(full) - 50)
    assert small["bytes"] <= bundle.size_of(full) - 50 and small["truncated"]
    assert small["mutatis"][0]["targets"][0]["text_truncated"] is True
    assert "truncated" not in full


def test_lineage_and_parts_and_determinism(ctx):
    a, b = make(ctx, "L000001.A4"), make(ctx, "L000001.A4")
    assert json.dumps(a, sort_keys=True, ensure_ascii=False) == json.dumps(b, sort_keys=True, ensure_ascii=False)
    assert a["lineage"]["graph_run"] == ctx.g.run_id and a["lineage"]["extract_rules_run"] == ctx.er_run
    assert set(a["lineage"]["rules"]) == set(bundle.PARTS) and "mutatis" in a["parts"]


def test_run_whole_tiny_pin_split_by_status(tiny, tmp_path):
    cfg = {"graph": tiny["graph"], "extract_rules": tiny["extract"], "analyses": None, "budget": 20000, "today": TODAY,
           "laws": None, "sample": 3, "seed": 1, "ccourt": None, "judgements": None}
    res = bundle.run(cfg, lambda n: tmp_path / n, {}, lambda s: None)
    st = res["stats"]["bundles_by_status"]
    assert st["in_force"]["bundles"] == 6 and st["later_text"]["bundles"] == 1      # 갑법 제5조 is deleted: skipped
    assert st["in_force"]["deleted_skipped"] == 1
    assert st["in_force"]["part_mutatis"] == 1 and st["later_text"]["part_effective"] == 1
    lines = (tmp_path / "bundles" / "L000001.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(x)["uid"] for x in lines] == ["L000001.A1", "L000001.A2", "L000001.A3", "L000001.A4"]
    assert (tmp_path / "sample.md").exists() and len(res["stats"]["sample"]) == 3
    assert res["stats"]["laws_later_text"] == 1


# ---- the adopted runs: judged articles ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def real_ctx():
    g = graphio.load_graph(GRAPH)
    c = bundle.Ctx(g, EXTRACT, TODAY, set(), [], {})
    c.load_mutatis(EXTRACT / "mutatis.jsonl")
    c.load_terms(GRAPH)
    return c


@real
def test_real_mutatis_with_substitution(real_ctx):
    """통신비밀보호법 제7조제3항: 준용 of 제6조제3항~제6항 and 제9항, with four rule-found substitutions."""
    b = make(real_ctx, "L000036.A7")
    m = next(x for x in b["mutatis"] if x["unit"] == "L000036.A7.P3")
    assert {t["uid"] for t in m["targets"]} >= {"L000036.A6.P3", "L000036.A6.P9"}
    assert {"from": "법원", "to": "고등법원 수석판사", "rule_based": True} in m["substitutions"]
    assert all(s["rule_based"] for s in m["substitutions"])


@real
def test_real_effective_flags_the_349_later_text_laws(real_ctx):
    later = [u for u, l in real_ctx.g.laws.items() if l["effective"] > TODAY]
    assert len(later) == 349
    b = make(real_ctx, "L009677.A12")
    assert b["later_text"] is True and b["effective"]["effective"] == "2026-12-10"


# ---- fixes found while judging the sample ------------------------------------------------------------------------

def test_target_label_names_the_unit_not_only_the_article(ctx):
    t = bundle.target_info(ctx, "L000001.A3.P1", 500)
    assert t["label"] == "제3조제1항" and t["article"] == "L000001.A3" and t["text"].startswith("제3조제1항")


def test_range_with_only_its_end_points_is_uncertain():
    s = "「X법」 제83조부터 제86조까지의 규정을 준용한다."
    assert bundle._range_gap(s, ["L1.A83", "L1.A86"]) is True
    assert bundle._range_gap(s, ["L1.A83", "L1.A84", "L1.A85", "L1.A86"]) is False
    assert bundle._range_gap("제9조제1항부터 제9조까지", ["L1.A9"]) is False


def test_buchik_mask_drops_own_articles_omissions_and_other_laws():
    t = "제2조 및 제3조 생략 부칙 제7조에 따라 「상법」 제5조와 제9조"
    m = bundle.mask_buchik(t)
    assert "제2조" not in m and "제7조" not in m and "제5조" not in m and "제9조" in m


def test_several_clauses_in_one_sentence_mark_the_item_uncertain(ctx):
    ctx.g.mutatis["L000001.A1"].append({"src": "L000001.A1", "kind": "mutatis", "surface": "준용한다", "negated": False,
                                        "targets": ["L000001.A3"], "record": {"rule": "mutatis/1", "status": "decided"}})
    ctx.subs["L000001.A1"] = [{"unit": "L000001.A1", "sentence": "가에 관하여는 제3조를, 나에 관하여는 제4조를 각각 준용한다.",
                               "targets": [{"uid": "L000001.A3"}], "substitutions": []}]
    try:
        m = make(ctx, "L000001.A1")["mutatis"][0]
        assert m["uncertain"] is True and "several" in m["why"]
    finally:
        ctx.g.mutatis["L000001.A1"].clear()
        del ctx.subs["L000001.A1"]
