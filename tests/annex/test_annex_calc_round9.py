# SPDX-License-Identifier: Apache-2.0
"""A ceiling of months on a number of days, the named one of two reductions, citations written without their 제,
a bracketed marker inside a joined row label and a rate asked in the unit of the computed amount. Hand-made tables."""
import pytest

from lawlean.annex import calc, calc_rules, rules
from test_annex_calc import record, table

RAISE = "처분 기준의 2분의 1 범위에서 그 기간을 늘릴 수 있다."
CAP = "일수를 늘리는 경우 그 기간은 6개월을 넘을 수 없다."


def susp(n):
    return {"type": "suspension", "action": "영업정지", "period": [{"value": str(n), "unit": "일"}],
            "value": f"영업정지 {n}일"}


def raised(days, **facts):
    q = {"id": "q", "annex": "L000001.T0", "unit": "일", "row": ["가."], "column": ["1차"],
         "facts": {"aggravate": True, **facts}}
    return calc_rules.answer(q, record(table([(["가. 갑"], "1차", susp(days))])), rules.parse([RAISE, CAP]), True)


def test_the_days_of_calendar_months():
    assert [calc_rules.calendar_days(n) for n in (1, 6, 12)] == [(28, 31), (181, 184), (365, 366)]


def test_a_ceiling_of_months_that_no_count_reaches():
    got = raised(15)
    assert (got["status"], got["value"], got["unit"]) == ("range", "15..45/2", "일")
    assert any("changes nothing" in d for d in got["doubts"])


def test_a_ceiling_of_months_that_every_count_puts_below_the_raised_days():
    got = raised(180)
    assert (got["status"], got["value"], got["unit"]) == ("range", "180일..6개월", None), got["reason"]
    assert any("every calendar count" in d for d in got["doubts"])
    got = raised(200)
    assert (got["value"], got["unit"]) == ("6", "개월")


def test_between_the_counts_the_comparison_is_refused():
    got = raised(122)                                   # 183일: within some counts of six months, above others
    assert got["status"] == "refused" and "181 to 184" in got["reason"]
    assert raised(182)["status"] == "refused"           # the standard itself is between them


def test_a_citation_without_its_first_je_and_with_a_space_is_read():
    assert calc_rules.act_basis("법19조의4제1항제3호") == calc_rules.act_basis("법 제 19조의4제1항제3호") \
        == calc_rules.act_basis("법 제19조의4제1항제3호")


def test_a_marker_in_brackets_inside_a_joined_label():
    labels = ["(5) 법 제30조 위반 (가) 시설 기준을 위반한 경우"]
    assert calc._has_path(labels, ["(5) 법 제30조", "(가)"])
    assert not calc._has_path(labels, ["(5) 법 제30조", "(나)"])


@pytest.mark.parametrize("words, days", [("가목", "60"), ("라목", None)])
def test_the_reduction_that_is_applied_is_named_in_a_field(words, days):
    lines = [({"path": ["1.", "가."]}), ({"path": ["1.", "나."]})]
    found = {"segments": [], "rules": [
        {"kind": "reduction", "params": {"fraction": "1/2", "mode": "up_to"}, "source": "가", "path": lines[0]["path"]},
        {"kind": "reduction", "params": {"fraction": "7/10", "mode": "up_to"}, "source": "나", "path": lines[1]["path"]},
        {"kind": "exclusion", "params": {"with_item": "가목"}, "source": "가목과 중복하여 적용하지 않는다.",
         "path": lines[1]["path"]}]}
    q = {"id": "q", "annex": "L000001.T0", "unit": "일", "row": ["가."], "column": ["1차"],
         "facts": {"reduce": True, "applied": words}}
    got = calc_rules.answer(q, record(table([(["가. 갑"], "1차", susp(120))])), found, True)
    if days:
        assert got["status"] == "range" and got["value"] == "60..120", got["reason"]
    else:
        assert got["status"] == "refused" and "facts.applied" in got["reason"], got


def test_a_bare_rate_asked_in_the_unit_of_the_computed_amount():
    rate = {"type": "rate", "value": "50", "unit": "%"}
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "row": ["가."], "column": ["1차"],
         "compute": ["*", {"given": 1000, "unit": "원"}, "a"]}
    got = calc_rules.answer(q, record(table([(["가. 갑"], "1차", rate)])), {"segments": [], "rules": []}, True)
    assert (got["status"], got["value"], got["unit"]) == ("value", "500", "원"), got["reason"]
