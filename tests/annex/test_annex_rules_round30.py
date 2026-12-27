# SPDX-License-Identifier: Apache-2.0
"""A lead that points at a list of cases ("다음 1) 및 2)의 사유를 고려하여"): the cases are listed grounds, also of the
"이 경우" sentence. The sentences are shortened from L012301.T2, L007464.T2 and L011456.T3."""
from collections import Counter

import pytest

from lawlean.annex import calc_run, rules, rules_reach

CASE = "위반행위가 사소한 부주의나 오류로 인한 것으로 인정되는 경우"
OTHER = "위반 행위자가 처음 해당 위반행위를 한 경우"
LEADS = {
    "L012301.T2": ["다. 처분권자는 다음 1) 및 2)의 사유를 고려하여 처분을 경감할 수 있다. 이 경우 업무정지는 처분기준의 2분의 1의 "
                   "범위에서 감경할 수 있고, 지정취소인 경우에는 6개월 이상의 업무정지 처분으로 경감할 수 있다."],
    "L007464.T2": ["다. 처분권자는 위반행위의 동기ㆍ내용 및 위반의 정도 등 아래에 해당하는 사유를 고려하여 그 처분을 감경할 수 있다. 이 "
                   "경우 그 처분이 업무정지인 경우에는 그 처분기준의 2분의 1 범위에서 감경할 수 있다."],
    "L011456.T3": ["다. 위반행위의 동기ㆍ내용 및 위반의 정도 등 1)부터 2)까지에 해당하는 사유를 고려하여 그 처분을 감경할 수 있다. 이 "
                   "경우 그 처분이 영업정지인 경우에는 그 처분기준의 2분의 1의 범위에서 감경할 수 있다."]}


def read(annex: str) -> dict:
    got = rules.parse([*LEADS[annex], f"1) {CASE}", f"2) {OTHER}"])
    rules_reach.reach(annex, got, {}, Counter(), [])
    return got


def ask(got: dict, action="업무정지", **facts) -> dict:
    cell = {"r": 1, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": f"{action} 6개월", "columns": ["1차"],
            "row_key": ["다. 위반행위"], "value": {"type": "suspension", "action": action,
                                                  "period": [{"value": "6", "unit": "개월"}]}}
    return calc_run.safe_answer({"id": "t", "annex": "A", "unit": "susp", "row": ["다."], "column": ["1차"],
                                 "facts": {"reduce": True, **facts}},
                                {"id": "A", "title": "행정처분", "tables": [{"cells": [cell]}]}, got, True, {}, None)


@pytest.mark.parametrize("annex", LEADS)
def test_the_reductions_list_the_cases(annex):
    got = read(annex)
    records = [r for r in got["rules"] if r["kind"] in ("reduction", "replacement")]
    assert records and all([c["text"] for c in r["conditions"] if c["of"] == "listed"] == [CASE, OTHER]
                           for r in records), records


@pytest.mark.parametrize("annex", LEADS)
def test_the_ground_given_denied_and_not_stated(annex):
    got, action = read(annex), "영업정지" if annex == "L011456.T3" else "업무정지"
    assert ask(got, action, holds=[CASE])["value"] == "3..6"
    assert ask(got, action, not_holds=[CASE, OTHER])["value"] == "6"
    assert ask(got, action)["value"] == "3..6"                       # `reduce` says one of the listed cases holds


def test_words_that_point_at_a_list_the_record_does_not_have_stay():
    r = {"kind": "reduction", "params": {}, "unparsed": "", "source": "s",
         "conditions": [{"mark": "", "of": "inline", "text": "다음 1) 및 2)의 사유를 고려하여"}]}
    rules_reach.weighing("a", {"rules": [r], "segments": []}, Counter(), [])
    assert r["conditions"] and r["unparsed"]


def test_general_words_without_a_list_are_weighed():
    r = {"kind": "reduction", "params": {}, "unparsed": "", "source": "s",
         "conditions": [{"mark": "", "of": "inline", "text": "위반행위의 동기ㆍ내용 및 횟수 등을 고려하여"}]}
    rules_reach.weighing("a", {"rules": [r], "segments": []}, Counter(), [])
    assert not r["conditions"] and not r["unparsed"]


def seg(text: str, *path: str, status="none") -> dict:
    return {"text": text, "path": list(path) or ["1."], "status": status, "rules": []}


def rec(kind: str, source: str, conditions=(), of="inline", **params) -> dict:
    return {"kind": kind, "params": params, "modality": "may", "applies_to": None, "unparsed": "", "origin": "model",
            "source": source, "path": ["1."], "conditions": [{"mark": "", "of": of, "text": t} for t in conditions]}


def step(name, record: dict, segments=()) -> dict:
    getattr(rules_reach, name)("a", {"rules": [record], "segments": list(segments)}, Counter(), [])
    return record


def test_the_case_of_differing_standards_stays_with_its_clause():
    got = rules.parse(["위반행위가 둘 이상인 경우로서 그에 해당하는 각각의 처분기준이 다른 경우에는 그 중 무거운 처분기준에 따르고, 둘 이상의 "
                       "처분기준이 모두 조종면허의 효력정지인 경우에는 각 처분기준을 합산한 기간을 넘지 않는 범위에서 무거운 처분기준에 그 "
                       "처분기준의 2분의 1 범위에서 가중한다."])
    raised = next(r for r in got["rules"] if r["kind"] == "aggravation")
    assert not any("다른 경우" in c["text"] for c in raised["conditions"]) and raised["params"].get("standards") != "differ"


def test_a_limit_and_a_bar_about_one_reduction_are_marked():
    cap = step("one_reduction_only", rec("cap", "15일을 감경하되, 감경기간은 15일을 초과할 수 없다.", value="15일"))
    bar = step("one_reduction_only", rec("exclusion", "건설업 교육을 사유로 감경을 받을 수 없다.", what="excluded"))
    assert cap["unparsed"] and bar["unparsed"]
    other = step("one_reduction_only", rec("cap", "합산한 기간을 초과할 수 없다.", value="sum"))
    assert not other["unparsed"]


def test_an_unread_sum_cap_or_measure_is_on_record():
    got = {"rules": [], "segments": [
        seg("위반행위가 동시에 2개 이상 있는 경우에는 각각의 진료제한의 기간을 합산한다."),
        seg("다만, 합산한 기간이 12개월을 초과하면 12개월로 본다."),
        seg("상급종합병원이 지정취소에 해당하는 위반행위를 하면 12개월간 진료를 제한한다."),
        seg("각 시설의 용량을 합산한다.")]}
    rules_reach.mark_unread_rules("a", got, Counter(), [])
    assert [(r["kind"], bool(r["unparsed"])) for r in got["rules"]] == [("sum_of_several", True), ("cap", True),
                                                                        ("other", True)]


def test_a_matter_to_consider_is_no_ground():
    asked = ["영업이 어렵다고 인정되는지 여부", "산업 여건이 악화된 상태인지 여부"]
    segments = [seg("다음의 사항을 고려하여 감경할 수 있다.", "1.", "바."), *(seg(t, "1.", "바.", f"{n})") for n, t in enumerate(asked, 1))]
    r = step("matters_weighed", rec("reduction", "s", asked, of="listed"), segments)
    assert not r["conditions"] and sorted(r["params"]["weighed"]) == sorted(asked)
    plain = [seg("다음의 어느 하나에 해당하는 경우에는 감경할 수 있다.", "1.", "바."), *segments[1:]]
    assert step("matters_weighed", rec("reduction", "s", asked, of="listed"), plain)["conditions"]


def test_who_reduces_is_no_condition():
    r = rec("reduction", "s", ["구청장은 다음의 어느 하나에 해당하는 경우에는"], actor="구청장")
    r["conditions"].append({"mark": "1)", "of": "listed", "text": "위반상태를 해소한 경우"})
    assert [c["of"] for c in step("actor_in_case", r)["conditions"]] == ["listed"]


def test_a_cancellation_lowered_to_a_suspension():
    r = step("lowered_to", rec("other", "지정취소의 경우에는 업무정지 6개월로 낮출 수 있다."))
    assert r["kind"] == "replacement" and r["params"]["value"] == "6개월" and r["params"]["from"] == "지정취소"
