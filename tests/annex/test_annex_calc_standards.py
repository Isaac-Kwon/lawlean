# SPDX-License-Identifier: Apache-2.0
"""A rule on several violations is held against the looked-up standards: differing or equal, months or days."""
from __future__ import annotations

from test_annex_calc import ask, table

DIFFER = "1. 위반행위가 둘 이상인 경우로서 그에 해당하는 각각의 처분기준이 다른 경우에는 그 중 무거운 처분기준에 따르며, "


def susp(n, unit):
    return {"type": "suspension", "action": "업무정지", "period": [{"value": str(n), "unit": unit}]}


def both(sentence, first, second, **facts):
    rows = [(["가. 첫째"], "1차", susp(*first)), (["나. 둘째"], "1차", susp(*second))]
    return ask([table(rows)], unit="susp", column=["1차"], b={"row": ["나."]}, rule_lines=[sentence],
               facts={"combine": "heaviest", "reduce": False, **facts})


def test_a_rule_for_differing_standards_is_not_applied_to_equal_ones():
    sentence = DIFFER + "각각의 처분기준이 모두 업무정지인 경우에는 무거운 처분기준의 2분의 1까지 가중할 수 있다."
    got = both(sentence, (10, "일"), (10, "일"))
    assert got["status"] == "refused" and "does not settle" in got["reason"] and "다른 경우" in got["reason"], got
    assert both(sentence, (20, "일"), (10, "일"))["status"] != "refused"


def test_a_clause_that_names_the_standards_anew_speaks_of_equal_ones():
    got = both(DIFFER + "둘 이상의 처분기준이 모두 업무정지인 경우에는 무거운 처분기준의 2분의 1까지 가중할 수 있다.",
               (10, "일"), (10, "일"))
    assert (got["status"], got["value"]) == ("range", "10..15"), got


def test_a_clause_for_one_of_several_kinds_covers_each_of_them():
    got = both(DIFFER + "둘 이상의 처분기준이 모두 영업정지 또는 업무정지인 경우에는 무거운 처분기준의 2분의 1까지 "
               "가중할 수 있다.", (20, "일"), (10, "일"))
    assert (got["status"], got["value"]) == ("range", "20..30"), got


def test_months_against_days_answer_only_where_every_month_length_agrees():
    capped = DIFFER + ("둘 이상의 처분기준이 모두 업무정지인 경우에는 무거운 처분기준의 2분의 1까지 가중할 수 있되, "
                       "그 기간은 1년을 초과할 수 없다.")
    got = both(capped, (12, "개월"), (15, "일"))
    assert got["status"] != "refused" and "12" in got["value"] and got["unit"] == "개월", got
    assert any("28 to 31" in d for d in got["doubts"])
    open_ = both(DIFFER + "둘 이상의 처분기준이 모두 업무정지인 경우에는 무거운 처분기준의 2분의 1까지 가중할 수 있다.",
                 (3, "개월"), (15, "일"))
    assert open_["status"] == "refused" and "days of a month" in open_["reason"], open_


def test_a_bare_duration_in_days_asked_as_a_suspension():
    rows = [(["가. 첫째"], "1차", {"type": "duration", "value": "7", "unit": "일"})]
    got = ask([table(rows)], unit="susp", column=["1차"])
    assert (got["status"], got["value"], got["unit"]) == ("value", "7", "일"), got
