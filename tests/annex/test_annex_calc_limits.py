# SPDX-License-Identifier: Apache-2.0
"""Floors outside a reduction, and a day-cutting sentence that is not a rule of reducing. Hand-made tables only."""
from test_annex_calc import rec, with_rules
from test_annex_calc_queries import ask, susp, swap

FLOOR = "과징금 하한은 150만원으로 한다."          # FINES, "가." second offence: 2,000,000
HIGH = "과징금 하한은 250만원으로 한다."


def floor(source, value="", **more):
    return rec("floor", source, params={"value": value} if value else {}, **more)


def test_a_floor_binds_an_amount_that_is_not_reduced():
    got = with_rules([floor(HIGH, "250만원")])
    assert (got["status"], got["value"]) == ("value", "2500000") and got["applied"][0]["kind"] == "floor"


def test_a_floor_that_is_not_read_refuses_only_where_it_could_bind():
    got = with_rules([floor(HIGH, unparsed="no floor")])
    assert got["status"] == "refused" and "floor" in got["reason"]
    assert with_rules([floor(FLOOR, unparsed="no floor")])["value"] == "2000000"


def test_a_floor_of_a_reduced_amount_does_not_bind_without_a_reduction():
    got = with_rules([floor("줄인 후의 금액이 300만원 미만이면 300만원으로 한다.", unparsed="no floor")])
    assert got["value"] == "2000000"


DAY_CUT = "1개월은 30일로 보며, 가중 또는 감경처분하려는 경우 1일 미만은 처분기간에서 제외한다."


def reduced(months, rules_, segments):
    from lawlean.annex import calc_rules
    from test_annex_calc import record, table
    q = {"id": "q", "annex": "L000001.T0", "unit": "susp", "row": ["다."], "column": ["1차"], "facts": {"reduce": True}}
    rows = [(["다. 업무를 하지 않은 경우"], "1차", susp(months))]
    return calc_rules.answer(q, record(table(rows)), {"segments": segments, "rules": rules_}, True)


def test_a_sentence_that_only_names_the_occasion_of_a_cut_is_no_reduction_rule():
    half = rec("reduction", "2분의 1 범위에서 감경할 수 있다.", params={"fraction": "1/2", "mode": "up_to"})
    segments = [{"status": "partial", "text": DAY_CUT}]
    assert reduced(2, [half], segments)["value"] == "1..2"
    assert reduced("1/4", [half], segments)["status"] == "refused"          # a fraction of a day is left
    other = [{"status": "partial", "text": DAY_CUT + " 특별한 경우에는 더 감경한다."}]
    assert reduced(2, [half], other)["status"] == "refused"


def test_a_replacement_beside_such_a_sentence_is_answered():
    got = ask([swap("at_least", "3개월")], facts={"reduce": True})
    assert got["value"] == "3.."
