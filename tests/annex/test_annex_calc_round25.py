# SPDX-License-Identifier: Apache-2.0
"""A power to exempt, a rule held to the items it lists, a half rounded up, and a condition the query does not state."""
from lawlean.annex import calc_rules, calc_run


def rule(kind, source, modality="may", conditions=(), **params):
    return {"kind": kind, "source": source, "params": params, "modality": modality, "path": ["1.", "가."],
            "conditions": [{"mark": "", "text": c, "of": "inline"} for c in conditions]}


def table(*rows):
    cells = [{"r": n + 1, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": f"{v}만원", "columns": ["과태료"],
              "row_key": [key], "value": {"type": "money", "value": str(v * 10000), "unit": "원"}}
             for n, (key, v) in enumerate(rows)]
    return {"id": "A", "title": "과태료의 부과기준", "tables": [{"cells": cells}]}


def ask(rules, facts=None, rows=(("가. 신고를 하지 않은 경우", 100), ("나. 검사를 거부한 경우", 300)), row="가.", **query):
    return calc_run.safe_answer({"id": "t", "annex": "A", "unit": "원", "row": [row], "column": ["과태료"],
                                 "facts": facts or {}, **query}, table(*rows), {"rules": rules, "segments": []}, True,
                                {}, None)


HALF = rule("reduction", "2분의 1의 범위에서 그 금액을 줄일 수 있다.", fraction="1/2", mode="up_to")
WAIVE = rule("reduction", "그 금액을 줄이거나 면제할 수 있다.", fraction="1/2", mode="up_to", waiver="allowed",
             waiver_shares="sentence", own_grounds=False)


def test_a_power_to_exempt_reaches_down_to_nothing():
    assert ask([HALF], {"reduce": True})["value"] == "500000..1000000"
    got = ask([WAIVE], {"reduce": True})
    assert got["value"] == "0..1000000" and any("may exempt" in d and "500000원" in d for d in got["doubts"])
    assert ask([WAIVE])["value"] == "1000000"                       # no ground of reduction is stated


def test_a_rule_holds_for_the_items_it_lists():
    listed = {"only": "나목", "list": [{"under": "", "mark": "나"}]}
    only = [{**HALF, "items": listed}]
    assert ask(only, {"reduce": True}, row="나.")["value"] == "1500000..3000000"
    assert ask(only, {"reduce": True})["value"] == "1000000"
    but = [{**HALF, "items": {"except": "나목", "list": listed["list"]}}]
    assert ask(but, {"reduce": True})["value"] == "500000..1000000"
    assert ask(but, {"reduce": True}, row="나.")["value"] == "3000000"


def test_a_paragraph_of_the_general_rules_is_no_row():
    listed = {"only": "다목", "list": [{"under": "", "mark": "다", "names": "paragraph"}]}
    r = {**HALF, "items": listed, "where": "general_rules"}
    record = {"rules": [r], "segments": [{"path": ["1.", "다."], "where": "general_rules", "text": "금액은 곱한다.", "status": "full"}]}
    got = calc_run.safe_answer({"id": "t", "annex": "A", "unit": "원", "row": ["가."], "column": ["과태료"],
                                "facts": {"reduce": True}}, table(("가. 신고", 100)), record, True, {}, None)
    assert got["value"] == "500000..1000000"


def test_an_entry_of_the_list_and_a_row():
    listed = calc_rules._listed
    assert listed({"from": "가", "to": "다", "under": "제2호"}, 2, ("나",), []) is True
    assert listed({"mark": "나", "under": "제3호"}, 2, ("나",), []) is False
    assert listed({"mark": "마", "sub": ["1)"]}, None, ("마",), []) is None
    assert listed({"mark": "마", "sub_from": "1)", "sub_to": "3)"}, None, ("마", "2)"), []) is True
    assert listed({"mark": "제5호"}, None, None, ["5. 검사 거부"]) is True
    assert listed({"mark": "제9호"}, 2, ("다",), ["9.", "다."]) is True
    assert listed({"from": "제2호", "to": "제4호"}, None, None, ["5. 검사 거부"]) is False


def test_a_half_of_the_unit_is_rounded_up():
    half_up = rule("rounding", "5천원 미만은 버리고 5천원 이상은 1만원으로 올린다.", "must", below="1만원",
                   mode="half_up", half="5천원")
    third = rule("reduction", "3분의 1의 범위에서 줄일 수 있다.", fraction="1/3", mode="up_to")
    got = ask([third, half_up], {"reduce": True, "round": True}, rows=(("가.", 5),))
    assert got["value"] == "30000..50000"                           # 33,333.. and 50,000


def test_two_bands_of_one_measure_are_not_what_happens_together():
    case = "인명피해와 재산 피해가 같이 발생한 경우"
    summed = rule("sum_of_several", f"{case}에는 합산한다.", "must", [case], mode="summed")
    deaths = (("가. 사망자가 100명 이상 150명 미만인 경우", 100), ("나. 사망자가 50명 이상 100명 미만인 경우", 50))
    assert "bands of one measure" in ask([summed], {"combine": "sum"}, rows=deaths, b={"row": ["나."]})["reason"]
    got = ask([summed], {"combine": "sum"}, b={"row": ["나."]})
    assert got["status"] == "conditional" and "4000000" in [c["value"] for c in got["cases"]]


ONE_ACT = "하나의 행위가 둘 이상에 해당하는 경우"


def test_a_condition_that_is_not_stated_is_not_taken_as_false():
    heaviest = rule("heaviest", f"{ONE_ACT}에는 무거운 것을 적용한다.", "must", [ONE_ACT], by="largest amount")
    got = ask([heaviest], {"combine": "heaviest"}, b={"row": ["나."]})
    assert got["status"] == "conditional"
    by = {c["assume"][0]["holds"]: c for c in got["cases"]}
    assert by[True]["value"] == "3000000" and by[False]["value"] is None
    assert "not stated" in by[False]["not_read"] and "not read" in calc_run._said({**by[False]})
