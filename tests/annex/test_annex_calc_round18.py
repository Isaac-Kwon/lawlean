# SPDX-License-Identifier: Apache-2.0
"""A value its cell states under a condition, a price per unit with a stated count, a minimum read from "이상", a
sentence about cancellations beside a suspension, and a text row that runs on."""
from lawlean.annex import calc_rules, calc_run

MONEY = {"type": "money", "value": "100000", "unit": "원"}


def cell(r, c, literal, value=None, keys=("가. 신고",), role="value", columns=("과태료",)):
    out = {"r": r, "c": c, "rs": 1, "cs": 1, "role": role, "literal": literal, "row_key": list(keys),
           "columns": list(columns)}
    if value:
        out["value"] = value
    return out


def ask(cells, q, title="과태료의 부과기준"):
    record = {"id": "A", "title": title, "tables": [{"cells": cells}]}
    return calc_run.safe_answer({"id": "t", "annex": "A", "row": ["가. 신고"], "unit": "원", **q}, record, None, True, {},
                                None)


def under(condition):
    return [cell(1, 1, f"10만원 ({condition})", {**MONEY, "condition": condition}, columns=("과태료", condition))]


def test_a_value_under_a_condition_is_never_bare():
    got = ask(under("4년분부터 9년분까지"), {})
    assert got["status"] == "conditional"
    assert got["cases"][0]["value"] == "100000" and got["cases"][0]["assume"][0]["condition"] == "4년분부터 9년분까지"
    assert ask(under("4년분부터 9년분까지"), {"facts": {"holds": ["4년분부터 9년분까지"]}})["status"] == "value"
    assert ask(under("4년분부터 9년분까지"), {"facts": {"not_holds": ["4년분부터 9년분까지"]}})["status"] == "refused"


def test_a_number_tests_a_condition_that_is_a_bracket():
    cond = "설치하지 않은 기간이 1개월 이하인 경우"
    assert ask(under(cond), {"num": {"개월": 1}})["status"] == "value"
    assert ask(under(cond), {"num": {"개월": 2}})["status"] == "refused"


def test_a_stated_count_of_a_price_per_unit_needs_the_product():
    cells = [cell(1, 1, "대당 10만원", {**MONEY, "per": "대"})]
    assert ask(cells, {})["status"] == "value"
    assert ask(cells, {"num": {"대": 3}})["status"] == "refused"
    got = ask(cells, {"num": {"대": 3}, "compute": ["*", "a", {"given": 3, "unit": ""}]})
    assert got["value"] == "300000"


def test_a_minimum_is_read_only_for_a_shortfall_of_a_requirement():
    at_least = {"type": "range", "of_kind": "money", "unit": "원", "upper": None,
                "lower": {"value": "50000000", "closed": True, "word": "이상"}}
    cells = [cell(1, 1, "5천만원 이상", at_least, columns=())]
    less = {"compute": ["-", "a", {"given": 40000000, "unit": "원"}]}
    got = ask(cells, less, "면허의 요건")
    assert got["value"] == "10000000" and any("50000000원 이상" in d for d in got["doubts"])
    assert ask(cells, less)["status"] == "refused"
    assert ask(cells, {}, "면허의 요건")["status"] == "refused"
    over = [cell(1, 1, "5천만원 초과", {**at_least, "lower": {"value": "50000000", "closed": False, "word": "초과"}},
                 columns=())]
    assert ask(over, less, "면허의 요건")["status"] == "refused"


def test_a_text_cell_whose_row_runs_on_is_not_the_whole_answer():
    cells = [cell(1, 1, "가로등 설치공사", keys=("3. 도로",), columns=("예시",))]
    q = {"row": ["3. 도로"], "column": ["예시"], "unit": "action"}
    assert ask(cells, q)["value"] == "가로등 설치공사"
    got = ask([*cells, cell(2, 1, "공항 전기설비공사", keys=(), columns=("예시",))], q)
    assert got["status"] == "passage" and got["passages"][0]["items"] == ["공항 전기설비공사"]


def test_a_sentence_about_cancellations_says_nothing_of_a_suspension_row():
    text = "지정취소나 등록취소인 경우에는 감경할 수 있다"
    segment = {"text": text, "unread_when": [{"text": text, "when": "지정취소나 등록취소인 경우"}], "rules": ["reduction"],
               "status": "partial"}
    for actions, open_ in (([["지원중단"]], 0), ([["개선명령"]], 1)):
        rules = calc_rules.Rules({"segments": [segment], "rules": []}, True, {"reduce": True})
        rules.actions = actions
        calc_rules._own_case(rules, [{"column": ["2차"], "row": []}], False)
        assert len(rules.row_open) == open_
