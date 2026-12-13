# SPDX-License-Identifier: Apache-2.0
"""Fixture: 소음ㆍ진동관리법 제4조 with a hand-written answer that adds an addressee (교육감) the statute never
mentions. Statute text is public; the answer is invented for this test."""
from pathlib import Path

from lawlean.quality import grounding as g

FIX = Path(__file__).parent / "fixtures" / "L000167"


def test_addressee_absent_from_the_statute_is_reported():
    rows, stats = g.run_check(FIX, FIX)
    assert [(r["key"], r["term"], r["field"], r["where"]) for r in rows] == [
        ("L000167.A4", "교육감", "act", "not_in_law")]
    assert stats["articles_with_findings"] == 1


def test_term_from_another_article_is_marked_elsewhere_in_law():
    src = g.Sources(["장관은 고시하여야 한다."])
    law = g.Sources(["장관은 고시하여야 한다.", "시ㆍ도지사는 측정망을 설치한다."])
    found = g.check({"norms": [{"slot": "N1", "subject": "시도지사(x)"}]}, src, law)
    assert [(f["term"], f["where"]) for f in found] == [("시도지사", "elsewhere_in_law")]


def test_spacing_middle_dots_compounds_and_core_roles_are_grounded():
    src = g.Sources(["시ㆍ도지사는 유출된 개인정보의 항목을 지체 없이 알려야 한다."])
    n = {"slot": "N1", "subject": "시도지사(x)", "cond": "유출항목(c) ∧ 행위자(e,x)", "act": "지체없이(a,e)",
         "tgt": "개인정보 항목"}
    assert g.check({"norms": [n]}, src) == []


def test_composed_body_name_is_not_grounded():
    src = g.Sources(["환경부와 장관이 협의한다. 교육 기관의 감독을 받는다."])
    assert [f["term"] for f in g.check({"norms": [{"subject": "교육감(x)"}]}, src)] == ["교육감"]


def test_declared_phrase_grounds_its_symbol_and_breach_refs_are_ignored():
    src = g.Sources(["정당한 사유 없이 거부하여서는 아니 된다."])
    ans = {"vocab": [{"name": "불가피사정", "phrase": "정당한 사유"}],
           "norms": [{"cond": "¬ 불가피사정(x) ∧ @breach[A1.N1](x)"}]}
    assert g.check(ans, src) == []


def test_failed_answer_is_replaced_by_the_accepted_one(tmp_path):
    (tmp_path / "answers.jsonl").write_text(
        '{"key":"L1.A1","law":"L1","ok":true,"answer":{"norms":[1]}}\n'
        '{"key":"L1.A1","law":"L1","ok":false,"answer":{"norms":[2]}}\n', encoding="utf-8")
    assert g.load_answers(tmp_path)["L1.A1"] == {"answer": {"norms": [1]}, "law": "L1", "accepted": True}
