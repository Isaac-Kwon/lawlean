# SPDX-License-Identifier: Apache-2.0
"""Faults of form: a number written another way in the quoted words, a unit no period has, an answer in words, the
sum that bounds a raise only where the annex says so, and what the calculator itself established."""
from fractions import Fraction

import pytest

from lawlean.annex import calc_rules
from lawlean.annex.calc import Refuse, span
from lawlean.annex.calc_expr import prepare, stated
from test_annex_calc import ask, cell, record as rec, table, won


@pytest.mark.parametrize("quote, value", [
    ("본도 주위 1천8백미터 이내", 1800), ("3만5천 마리", 35000), ("5천 제곱미터", 5000),
    ("재활용되지 아니한 수량×15/100", Fraction(3, 20)), ("감차 조치(보유차량의 1/5대)", Fraction(1, 5))])
def test_a_numeral_or_a_fraction_states_one_value(quote, value):
    assert set(stated(quote)) == {value}


def test_two_cells_are_no_fraction():
    assert set(stated("염습 / 5 / 30")) == {5, 30}


def quote(words, value):
    return {"quote": words, "value": value}


def built(expr, *texts):
    return prepare(expr, ["".join(t.split()) for t in texts], False)


def test_a_half_of_a_fraction_is_only_divided_again():
    words = "금액의 13/1,000"
    built(["/", quote(words, 13), quote(words, 1000)], words)
    for expr in (["*", {"given": 5, "unit": "원"}, quote(words, 13)], ["/", quote(words, 1000), quote(words, 13)]):
        with pytest.raises(Refuse, match="states the fraction"):
            built(expr, words)


def test_a_percentage_as_its_bare_number():
    words = "만점의 60퍼센트 미만"
    given = {"given": 70, "unit": ""}
    built(["ite", ["lt", given, quote(words, 60)], ["text", "가"], ["text", "나"]], words)
    _, consts, _ = built(quote(words, 60), words)
    assert [u for _, u in consts.values()] == ["%"]
    for expr in (["*", given, quote(words, 60)], ["lt", ["/", given, given], quote(words, 60)],
                 ["+", quote(words, 60), given]):
        with pytest.raises(Refuse, match="percentage"):
            built(expr, words)


def test_a_unit_no_period_has_is_no_crash():
    assert span([{"value": "3", "unit": "개월"}], "원") is None
    tb = table([(["4."], "처분", {"type": "suspension", "action": "사업정지",
                                "period": [{"value": "3", "unit": "개월"}], "value": "사업정지 3개월"}),
                (["4."], "과징금", won(20))])
    got = ask([tb], row=["4."], column=["과징금"])
    assert got["value"] == "20" and got["established"] == "looked_up", got


def test_an_answer_in_words_is_said_and_the_cell_named_where_one_fits():
    c = {**cell(1, 1, None, ["가. 갑"], ["대상"]), "literal": "해당없음"}
    tb = {"section": "", "doubt": ["keys_unproven"], "cells": [c]}
    got = ask([tb], unit="action", row=["가."], column=["대상"])
    assert got["status"] == "refused" and "in words" in got["reason"] and "해당없음" in got["reason"]
    tb["cells"].append({**c, "r": 2, "literal": "그 밖"})
    got = ask([tb], unit="action", row=["가."], column=["대상"])
    assert "2 cells of words fit" in got["reason"] and "해당없음" not in got["reason"]


def test_what_was_established():
    tb = [table([(["가."], "1차", won(10))])]
    assert ask(tb, column=["1차"], compute=["*", "a", 2])["established"] == "computed"
    yes = ["ite", ["lt", "a", 20], ["text", "그렇다"], ["text", "아니다"]]
    assert ask(tb, column=["1차"], compute=yes)["established"] == "query_text"
    assert ask(tb, column=["3차"])["established"] is None


def test_no_limit_is_added_that_the_annex_does_not_state():
    def susp(n):
        return {"type": "suspension", "action": "검사중지", "period": [{"value": str(n), "unit": "개월"}],
                "value": f"검사중지 {n}개월"}
    tb = table([(["가. 갑"], "1차", susp(3)), (["나. 을"], "1차", susp(1))])
    on = "둘 이상의 위반행위에 대한 처분기준이 검사중지인 경우에는"
    top = f"그 중 무거운 처분기준에 따르되, {on} 무거운 처분의 2분의 1까지 가중할 수 있다."

    def rule(kind, source, **more):
        return {"kind": kind, "params": {}, "source": source, "origin": "pattern", **more}
    raised = rule("aggravation", top, modality="may", scope="several violations",
                  params={"object": "heaviest standard", "fraction": "1/2", "mode": "up_to"},
                  conditions=[{"text": on, "of": "inline"}])
    q = {"id": "q", "annex": "L000001.T0", "unit": "susp", "row": ["가."], "column": ["1차"],
         "b": {"row": ["나."], "column": ["1차"]}, "facts": {"combine": "heaviest"}}

    def got(*more):
        return calc_rules.answer(q, rec(tb), {"segments": [], "rules": [rule("heaviest", top), raised, *more]}, True)
    free = got()
    assert free["value"] == "3..9/2" and any("together (4개월)" in d for d in free["doubts"]), free
    stated = rule("cap", "각 처분기준을 합산한 기간을 초과할 수 없다.", limit={"kind": "sum_of_parts"})
    assert got(stated)["value"] == "3..4"


@pytest.mark.parametrize("sentence, states", [
    ("다만, 각 처분기준을 합산한 기간을 초과할 수 없다.", True), ("각 처분기준을 더한 기간을 넘지 않는 범위에서", True),
    ("각 처분기준을 합산한 기간과 6개월 중 짧은 기간을 한도로", True), ("각 부과금액을 합한 금액을 넘을 수 없다.", True),
    ("다만, 합산한 기간은 6개월을 넘을 수 없다.", False), ("각 처분기준의 2분의 1을 합산한 기간까지 가중", False),
    ("해당 과징금의 금액을 합산하여 부과한다.", False)])
def test_which_sentences_state_the_sum_as_a_limit(sentence, states):
    assert bool(calc_rules.RE_SUM_LIMIT.search(sentence)) is states


@pytest.mark.parametrize("more, words", [
    ({"row": [1]}, "list of words"), ({"row": "가."}, "list of words"), ({"facts": {"offence": {}}}, "count")])
def test_a_field_of_another_shape_is_a_refusal_with_a_reason(more, words):
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "row": ["가."], "column": ["1차"], **more}
    got = calc_rules.answer(q, rec(table([(["가."], "1차", won(10))])), None, False)
    assert got["status"] == "refused" and words in got["reason"], got
