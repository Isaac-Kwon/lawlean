# SPDX-License-Identifier: Apache-2.0
"""A quote after a list number, the kind of disposition a cell states, listed grounds, a count in a bare number, and
several results over the same facts."""
from lawlean.annex import calc_expr, calc_rules, calc_run


def cell(r, c, literal, value=None, keys=("301개 이상",), columns=("추출 개수",)):
    out = {"r": r, "c": c, "rs": 1, "cs": 1, "role": "value", "literal": literal, "row_key": list(keys),
           "columns": list(columns)}
    if value:
        out["value"] = value
    return out


def number(n):
    return {"type": "number", "value": str(n), "unit": None}


RECORD = {"id": "A", "title": "검사 방법", "tables": [{"cells": [
    cell(1, 1, "11", number(11)), cell(1, 2, "3", number(3), columns=("채점 개수",)),
    cell(1, 3, "7", number(7), columns=("점수",))]}]}


def ask(q):
    return calc_run.safe_answer({"id": "t", "annex": "A", "row": ["301개 이상"], **q}, RECORD, None, True, {}, None)


def test_a_bare_number_answers_in_the_unit_its_heading_names():
    got = ask({"column": ["추출"], "unit": "개"})
    assert (got["value"], got["unit"]) == ("11", "개")
    refused = ask({"column": ["점수"], "unit": "개"})
    assert refused["status"] == "refused" and "ask it as \"num\"" in refused["reason"]


def test_several_results_are_each_answered_or_refused():
    got = ask({"column": ["추출"], "unit": "개", "also": [{"row": ["301개 이상"], "column": ["채점"], "unit": "개"},
                                                        {"row": ["없는 행"], "unit": "num"}]})
    assert got["value"] == "11"
    assert [(x["id"], x["status"], x["value"]) for x in got["also"]] == [("t#2", "value", "3"), ("t#3", "refused", None)]
    bad = ask({"column": ["추출"], "unit": "개", "also": [{"annex": "B"}]})
    assert bad["value"] == "11" and bad["also"][0]["status"] == "refused"


def test_a_quote_may_begin_after_the_number_of_a_list_item():
    texts = calc_expr.after_item_numbers("3. 17과목 이상, 51학점 이상 이수하여야 한다.")
    assert calc_expr.quoted({"quote": "17과목 이상", "value": 17}, texts)[0] == 17
    assert not calc_expr.after_item_numbers("2.5 배 이상")


def test_the_kind_of_disposition_the_cell_states_settles_a_condition():
    rules = calc_rules.Rules(None, True, {"reduce": True})
    rules.actions = [["골재채취중지"]]
    judge = lambda t: rules.judge(t, {"kind": "reduction", "params": {}})
    assert judge("이 경우 그 처분이 골재채취중지인 경우에는") is True
    assert judge("이 경우 그 처분이 골재 채취 제한인 경우에는") is None


def test_listed_grounds_are_those_under_an_announcing_sentence_of_an_applied_item():
    head = "다음 각 목에 해당하는 사유를 고려하여 그 처분을 가볍게 할 수 있다."
    record = {"segments": [{"path": ["1.", "바."], "text": head}, {"path": ["1.", "바.", "1)"], "text": "기소유예를 받은 경우"},
                           {"path": ["1.", "사.", "1)"], "text": "다른 항목"}],
              "rules": [{"path": ["1.", "바."], "source": "이 경우 …", "kind": "reduction"}]}
    assert calc_rules._announced_grounds(record, "reduce", {"이 경우 …"}) == ["기소유예를 받은 경우"]
    assert calc_rules._announced_grounds(record, "aggravate", {"이 경우 …"}) == []
    record["segments"][0]["text"] = "다음 각 목의 경우에는 감경하지 않는다."
    assert calc_rules._announced_grounds(record, "reduce", {"이 경우 …"}) == []
