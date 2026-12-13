# SPDX-License-Identifier: Apache-2.0
import copy
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lawlean.platform import stages
from lawlean.quality import coverage, q6run

ART = {"kind": "article", "num": 5, "branch": 0, "title": "t", "text": "", "children": [
    {"kind": "paragraph", "num": 1, "branch": 0, "children": [],
     "text": "개인정보처리자는 제15조에 따라 정보를 수집하여야 한다. 다만, 「형법」 제20조에 해당하는 경우에는 그러하지 아니하다."}]}
ANS = {"vocab": [{"name": "개인정보처리자", "arity": 1, "kind": "prim", "src": "L000001.A5.P1", "gloss": "x"},
                 {"name": "수집", "arity": 2, "kind": "prim", "src": "L000001.A5.P1", "gloss": "제15조에 따른 수집"}],
       "norms": [{"slot": "N1", "kind": "obligation", "vars": ["x", "i"], "subject": "개인정보처리자(x)", "cond": "⊤",
                  "act": "수집(x,i)", "exempt": "¬ 수집(x,i)"}], "sanctions": [], "deemings": []}


def test_cited_articles_skip_other_laws_and_self():
    t = "제15조에 따라, 「형법」 제20조 및 제21조, 같은 법 제5조, 이 법 제7조의2, 제5조와 제16조"
    assert coverage.cited_articles(t, ("5", "")) == [("15", ""), ("7", "2"), ("16", "")]


def test_anchors_name_what_is_missing():
    g = coverage.triage("000001", ART, ANS)
    assert g["checks"]["proviso"]["status"] == "ok"
    assert g["checks"]["anchors"]["status"] == "fail"
    assert g["checks"]["anchors"]["detail"] == ["A5.P1: 「형법」"]
    assert g["gate"] == "fail" and g["gate_m52"] == "pass"     # M5.2 numbers do not count anchors


def test_anchors_ok_when_the_answer_carries_them():
    ans = copy.deepcopy(ANS)
    ans["vocab"][1]["gloss"] = "제15조에 따른 수집, 「형법」 제20조의 경우는 제외"
    g = coverage.triage("000001", ART, ans)
    assert g["checks"]["anchors"]["status"] == "ok" and g["gate"] == "pass"


def test_cite_by_uid_and_quoted_terms():
    art = {"kind": "article", "num": 5, "branch": 0, "title": "t", "text": "", "children": [
        {"kind": "paragraph", "num": 1, "branch": 0, "children": [],
         "text": "\"가명정보\"란 제15조의2에 따른 정보를 말한다. \"갑\"은 \"을\"로 본다."}]}
    ans = {"vocab": [{"name": "가명정보", "arity": 1, "kind": "prim", "src": "L000001.A15_2.P1", "gloss": "g"}],
           "norms": [], "sanctions": [], "deemings": []}
    us = coverage.units("000001", art)
    r = coverage._anchors("000001", us, ans)
    assert r["status"] == "ok"          # 제15조의2 by the uid A15_2, the term by its name, the substitution pair skipped
    r = coverage._anchors("000001", us, {"vocab": [], "norms": []})
    assert r["status"] == "fail" and len(r["detail"]) == 2


def test_rerun_list_format_and_tiers():
    arts = [{"key": "L1.A1", "checks": {"valid": "fail", "anchors": "fail"}},
            {"key": "L1.A2", "checks": {"proviso": "fail"}},
            {"key": "L1.A3", "checks": {"anchors": "fail"}},
            {"key": "L1.A4", "checks": {"anchors": "ok"}},
            {"key": "L1.A5", "checks": {}, "problem": "no answer"}]
    assert q6run.rerun_lines(arts) == ["article\ttier\treasons", "L1.A1\t1\tcov_valid,cov_anchors",
                                       "L1.A5\t1\tcov_no_answer", "L1.A2\t2\tcov_proviso", "L1.A3\t3\tcov_anchors"]


def test_stage_is_registered_between_13_and_17():
    ids = [s.id for s in stages.STAGES]
    st = stages.get("q6_coverage")
    assert ids.index("13_sym_run") < ids.index("q6_coverage") < ids.index("17_check")
    assert {i.artifact for i in st.inputs} == {"laws", "parsed_docs", "sym_answers"}
    assert all(o.artifact in stages.ART for o in st.outputs)


def test_compare_m52_counts_status_changes(tmp_path):
    old = tmp_path / "answers.jsonl"
    old.write_text('{"key": "L1.A1", "bcid": "0:a", "checks": {"valid": "ok", "proviso": "ok"}}\n', encoding="utf-8")
    rows = [{"key": "L1.A1", "bcid": "0:a", "checks": {"valid": "fail", "proviso": "ok", "anchors": "fail"}},
            {"key": "L1.A2", "bcid": "0:b", "checks": {}}]
    text = "\n".join(q6run.compare_m52(rows, old))
    assert "1 answers in both; 1 answers without" in text and "valid: ok -> fail: 1" in text
    assert "anchors" not in text
