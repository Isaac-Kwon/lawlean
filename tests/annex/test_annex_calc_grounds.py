# SPDX-License-Identifier: Apache-2.0
"""Sentences that are not applied and may change the sanction, and additions of other standards. Hand-made tables."""
from lawlean.annex import calc_rules, ceilings
from test_annex_calc import rec, record, table
from test_annex_calc_queries import susp

NOTE = "최근 5년간 2회의 영업정지처분을 받은 자가 다시 위반한 경우에는 등록을 취소해야 한다."
ADDS = "처분기준 중 경고가 포함되어 있는 경우에는 경고를 함께 부과한다."
ROWS = [(["가. 판매한 경우"], "1차", susp(3)), (["나. 표시하지 않은 경우"], "1차", susp(1)),
        (["다. 보고하지 않은 경우"], "1차", {"type": "action", "value": "경고"}),
        (["다. 보고하지 않은 경우"], "2차", susp(1))]


ACT = {("*", ceilings.SANCTION): {"ref": "*", "status": "resolved", "value": "12", "unit": "개월", "doubts": [],
                                 "candidates": []}}


def ask(segments=(), rules_=(), row="가.", **more):
    q = {"id": "q", "annex": "L000001.T0", "unit": "susp", "row": [row], "column": ["1차"], **more}
    return calc_rules.answer(q, record(table(ROWS)), {"segments": [{"status": "partial", "text": t} for t in segments],
                                                      "rules": list(rules_)}, True, ACT)


def test_an_unread_replacement_is_a_named_open_ground():
    got = ask([NOTE])
    assert got["value"] == "3" and got["review_candidate"] and got["open_grounds"][0]["source"] == NOTE


def test_the_query_settles_an_open_ground():
    assert ask([NOTE], facts={"not_holds": ["최근 5년간 2회의 영업정지처분을 받은"]})["open_grounds"] == []
    assert ask([NOTE], facts={"holds": ["최근 5년간 2회의 영업정지처분을 받은"]})["status"] == "refused"


def test_a_sentence_that_grants_a_reduction_is_no_open_ground():
    assert ask(["등록취소인 경우에는 영업정지 6개월로 감경할 수 있다."])["open_grounds"] == []


def test_a_second_sanction_is_named_only_where_it_applies():
    assert ask([ADDS])["open_grounds"] == []
    heaviest = rec("heaviest", "무거운 처분기준에 따른다.")
    got = ask([ADDS], [heaviest], b={"row": ["다."]}, facts={"combine": "heaviest"})
    assert got["value"] == "3" and got["open_grounds"][0]["source"] == ADDS


def addition(mode):
    return rec("aggravation", "나머지 기준의 2분의 1을 더할 수 있다.",
               params={"object": "heaviest standard", "fraction": "1/2", "fraction_of": "each other standard",
                       "mode": mode}, scope="several violations")


def test_an_addition_of_each_other_standard_is_never_dropped():
    heaviest = rec("heaviest", "무거운 처분기준에 따른다.")
    more = {"b": {"row": ["나."]}, "facts": {"combine": "heaviest"}}
    assert ask(rules_=[heaviest, addition("up_to")], **more)["value"] == "3..7/2"
    assert ask(rules_=[heaviest, addition("add_within")], **more)["value"] == "3..7/2"
    assert ask(rules_=[heaviest, addition("add")], **more)["value"] == "7/2"
    assert ask(rules_=[heaviest, addition("unstated")], **more)["status"] == "refused"
