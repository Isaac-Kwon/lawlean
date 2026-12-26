# SPDX-License-Identifier: Apache-2.0
"""A rule stated for some items of the annex, and query words a table writes another way."""
from __future__ import annotations

import pytest

from lawlean.annex import calc, calc_rules, calc_scope
from test_annex_calc import FINES, ask, record, table

LESS = "부과권자는 다음의 어느 하나에 해당하는 경우에는 {0}에 따른 과태료의 2분의 1 범위에서 그 금액을 줄일 수 있다."
GROUND = "1) 사소한 부주의인 경우"


def reduced(scope, section):
    return ask([table(FINES, section)], rule_lines=[LESS.format(scope), GROUND], facts={"reduce": True})


@pytest.mark.parametrize("scope, section", [("제2호의 개별기준", "2. 개별기준"), ("제2호가목", "2. 개별기준"),
                                            ("제2호 및 제3호의 개별기준", "3. 과태료 개별기준")])
def test_a_row_under_the_scope_is_given_the_rule(scope, section):
    got = reduced(scope, section)
    assert got["value"] == "1000000..2000000", got


@pytest.mark.parametrize("scope, section", [("제2호의 개별기준", "3. 과태료 개별기준"), ("제2호나목 및 다목", "2. 개별기준")])
def test_a_row_outside_the_scope_is_not(scope, section):
    got = reduced(scope, section)
    assert got["value"] == "2000000" and any("is not applied" in d for d in got["doubts"]), got


def test_a_place_that_is_not_shown_leaves_the_scope_open():
    got = reduced("제2호의 개별기준", "")
    assert got["status"] == "conditional", got
    assert {a["holds"] for c in got["cases"] for a in c["assume"]} == {True, False}
    assert all("제2호의 개별기준" in a["condition"] for c in got["cases"] for a in c["assume"])


@pytest.mark.parametrize("scope, home, expect", [
    ("제2호", 1, [(2, ())]),
    ("제2호다목부터 마목까지", 1, [(2, ("다",)), (2, ("라",)), (2, ("마",))]),
    ("제2호부터 제4호까지의 개별기준", 1, [(2, ()), (3, ()), (4, ())]),
    ("나목에", 1, None),
    ("가목 및 나목", 1, None),
    ("업무정지기간이 소수점 이하로 산출되는 경우에는", 1, None),
])
def test_the_items_a_scope_names(scope, home, expect):
    got = calc_scope.targets(scope, home)
    assert (got and got[0]) == expect, got


def test_an_offence_count_written_the_other_way():
    rows = [(["가. 신고를 하지 않은 경우"], "1회 위반", {"type": "money", "value": "10", "unit": "원"}),
            (["가. 신고를 하지 않은 경우"], "2회 위반", {"type": "money", "value": "20", "unit": "원"})]
    got = ask([table(rows)], row=("가.",), column=("2차",))
    assert got["value"] == "20", got


def test_a_row_word_that_is_the_title_of_a_table():
    tables = record(table(FINES, "2. 개별기준"), table(FINES, "3. 그 밖의 기준"))
    found = calc.find(tables, {"row": ["3. 그 밖의 기준", "가."], "column": ["1차"]})
    assert list(found) == [1]


def test_an_annex_without_a_table_says_so():
    got = calc_rules.answer({"id": "q", "annex": "L000001.T0", "unit": "원", "row": ["가."]}, record())
    assert got["status"] == "refused" and "no table" in got["reason"], got


def test_what_no_record_holds_of_a_sentence_is_named():
    line = "감경은 따로 정하는 바에 따른다."
    rec = {"rules": [], "segments": [{"text": line, "status": "partial", "unparsed": line,
                                      "missing": [["only", "따로 정하는"]]}]}
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "row": ["가."], "column": ["1차"], "facts": {"reduce": True}}
    got = calc_rules.answer(q, record(table(FINES)), rec, True)
    assert got["status"] == "refused" and 'no record holds only "따로 정하는"' in got["reason"], got["reason"]


@pytest.mark.parametrize("params, inside", [
    ({"to": "영업정지", "value": "3개월"}, True), ({"to": "영업정지", "value": "9개월"}, False),
    ({"to": "영업정지", "value": "3일"}, False), ({"to": "경고", "value": "3개월"}, False),
    ({"to": "영업정지", "value": "2배"}, False),
])
def test_a_second_replacement_within_the_range_of_the_first(params, inside):
    assert calc_rules._within_period(params, "영업정지또는자격정지", 6, "개월") is inside


def test_a_price_per_unit_is_named_and_another_unit_refuses():
    rows = [(["가. 검사"], "수수료", {"type": "money", "value": "840", "unit": "원", "per": "톤"})]
    got = ask([table(rows)], row=("가.",), column=("수수료",))
    assert got["value"] == "840" and any("per 톤" in d for d in got["doubts"]), got
    got = ask([table(rows)], row=("가.",), column=("수수료",), num={"㎏": 500})
    assert got["status"] == "refused" and "no unit is converted" in got["reason"], got


def test_a_value_in_a_column_without_a_name_says_so():
    rows = [(["가. 검사"], "수수료", {"type": "money", "value": "840", "unit": "원"})]
    tb = table(rows)
    tb["cells"][0].update(context_missing=["column"], columns=[])
    got = ask([tb], row=("가.",), column=())
    assert got["value"] == "840" and any("has no name" in d for d in got["doubts"]), got
