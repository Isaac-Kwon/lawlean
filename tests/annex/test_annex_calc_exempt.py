# SPDX-License-Identifier: Apache-2.0
"""An exemption in the sentence of the reduction, and one in a sentence of its own, with arrears unstated, true and
false. The sentences are shortened from two annexes (L003440.T9, L012702.T0)."""
import pytest

from lawlean.annex import calc_run

ARREARS = "과태료를 체납하고 있는 위반행위자"
BAR = f"다만, {ARREARS}에 대해서는 그렇지 않다."
LISTED = "다음의 어느 하나에 해당하는 경우"


def rec(kind, source, mok, conditions=(), modality="may", unless=(), applies_to=None, **params):
    return {"kind": kind, "source": source, "params": params, "modality": modality, "path": ["1.", f"{mok}."],
            "where": "general_rules", "applies_to": applies_to,
            "conditions": [{"mark": "", "text": t, "of": of} for of, t in conditions],
            "unless": [{"mark": "", "text": t, "of": "inline"} for t in unless]}


def answers(rules, key, amount, facts):
    cell = {"r": 1, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": f"{amount}원", "columns": ["과태료"],
            "row_key": [key], "value": {"type": "money", "value": str(amount), "unit": "원"}}
    paragraphs = [{"path": ["1.", f"{m}."], "where": "general_rules", "text": "", "status": "full"} for m in "가나다라"]
    got = calc_run.safe_answer({"id": "t", "annex": "A", "unit": "원", "row": [key[:2]], "column": ["과태료"],
                                "facts": {"reduce": True, **facts}},
                               {"id": "A", "title": "과태료의 부과기준", "tables": [{"cells": [cell]}]},
                               {"rules": rules, "segments": paragraphs}, True, {}, None)
    if got["status"] != "conditional":
        return got["value"], got
    return {c["value"] for c in got["cases"]}, got


REDUCE = "다음의 어느 하나에 해당하는 경우 과태료 금액의 4분의 3 범위에서 감경할 수 있다."
EXEMPT = "다음의 어느 하나에 해당하는 경우 과태료를 면제할 수 있다."
# the bar under the exemption is tied to the reduction's record, as the rules read it
APART = [rec("reduction", REDUCE, "가", [("listed", "경미한 경우")], unless=[ARREARS], fraction="3/4", mode="up_to"),
         rec("exclusion", BAR, "가", [("inline", ARREARS)], "must", applies_to=0, what="no reduction"),
         rec("exclusion", BAR, "다", [("inline", ARREARS)], "must", applies_to=0, what="no reduction"),
         rec("exclusion", EXEMPT, "다", [("inline", LISTED), ("listed", "전산장애로 공시기한을 넘긴 경우")],
             what="excluded", waiver="allowed")]


@pytest.mark.parametrize("facts, expected", [
    ({"arrears": True}, "50000000"),
    ({"arrears": False}, {"0", "12500000..50000000"}),
    ({}, {"0", "12500000..50000000", "50000000"})])
def test_an_exemption_of_its_own_with_a_bar_of_its_own(facts, expected):
    assert answers(APART, "가. 공시하지 않은 경우", 50000000, facts)[0] == expected


def test_grounds_of_the_exemption_answered_in_the_query():
    no = {"arrears": False, "not_holds": ["전산장애로 공시기한을 넘긴 경우"]}
    assert answers(APART, "가. 공시하지 않은 경우", 50000000, no)[0] == "12500000..50000000"
    yes = {"arrears": False, "holds": ["전산장애로 공시기한을 넘긴 경우"]}
    assert answers(APART, "가. 공시하지 않은 경우", 50000000, yes)[0] == "0"


GENERAL = "다음의 어느 하나에 해당하는 경우에는 과태료 금액의 2분의 1 범위에서 그 금액을 줄일 수 있다."
EMERGENCY = "긴급한 사유로 발생한 경우에는 제2호나목의 과태료 금액의 2분의 1 범위에서 그 금액을 줄이거나 면제할 수 있다."
ITEMS = {"only": "나목", "list": [{"under": "", "mark": "나"}]}
OWN = [rec("reduction", GENERAL, "다", [("listed", "사소한 부주의인 경우")], unless=[ARREARS], fraction="1/2",
           mode="up_to"),
       rec("exclusion", BAR, "다", [("inline", ARREARS)], "must", applies_to=0, what="no reduction"),
       {**rec("reduction", EMERGENCY, "라", [("listed", "응급수술이 이루어지는 경우")], fraction="1/2", mode="up_to",
              waiver="allowed"), "items": ITEMS},
       {**rec("exclusion", EMERGENCY, "라", [("listed", "응급수술이 이루어지는 경우")], what="excluded",
              waiver="allowed"), "items": ITEMS}]


@pytest.mark.parametrize("facts, expected", [
    # the sentence that exempts also reduces and has no bar, so its reduction stands with arrears too
    ({"arrears": True}, {"0", "500000..1000000"}),
    ({"arrears": False}, {"0", "500000..1000000"}),
    ({}, {"0", "500000..1000000"})])
def test_an_exemption_of_its_own_without_a_bar(facts, expected):
    value, got = answers(OWN, "나. 수련시간을 위반한 경우", 1000000, facts)
    assert value == expected
    assert any("no bar on them is read" in d for d in got["doubts"]) == bool(facts.get("arrears"))


def test_an_exemption_of_named_items_leaves_the_other_rows():
    assert answers(OWN, "가. 수련규칙을 위반한 경우", 1000000, {"arrears": True})[0] == "1000000"


BOTH = "과태료를 줄일 필요가 있다고 인정되는 경우에는 2분의 1 범위에서 그 금액을 줄이거나 면제할 수 있다."
ONE = [rec("exclusion", BAR, "가", [("inline", ARREARS)], "must", what="no reduction"),
       rec("reduction", BOTH, "가", fraction="1/2", mode="up_to", waiver="allowed")]


@pytest.mark.parametrize("facts, expected", [
    ({"arrears": True}, "100000000"),
    ({"arrears": False}, "0..100000000"),
    ({}, {"100000000", "0..100000000"})])
def test_one_sentence_that_reduces_and_exempts(facts, expected):
    assert answers(ONE, "가. 신고하지 않은 경우", 100000000, facts)[0] == expected
