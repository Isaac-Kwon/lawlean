# SPDX-License-Identifier: Apache-2.0
"""A raise asked of several violations, a row named exactly, a figure asked as words, a limit that cannot change the
value, fines side by side and a figure whose unit was not read."""
from lawlean.annex import calc_rules, calc_run


def cell(r, literal, row, column, value=None, **more):
    return {"r": r, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": literal, "row_key": [row],
            "columns": [column], "value": value, **more}


def month(n):
    return {"type": "suspension", "action": "업무정지", "period": [{"value": str(n), "unit": "개월"}]}


def money(n):
    return {"type": "money", "value": str(n), "unit": "원"}


def number(n):
    return {"type": "number", "value": str(n), "unit": None}


def ask(cells, rules=(), title="처분기준", **query):
    return calc_run.safe_answer({"id": "t", "annex": "A", **query},
                                {"id": "A", "title": title, "tables": [{"cells": cells}]},
                                {"rules": list(rules), "segments": []}, True, {}, None)


def test_aggravate_of_several_violations_is_the_raise_the_annex_gives():
    rules = [{"kind": "heaviest", "source": "둘 이상이면 무거운 처분기준에 따른다.", "params": {"by": "heaviest standard"},
              "path": ["1."], "conditions": []},
             {"kind": "aggravation", "source": "다만, 무거운 처분기준의 2분의 1까지 가중할 수 있다.", "modality": "may",
              "scope": "several violations", "path": ["1."], "conditions": [],
              "params": {"object": "heaviest standard", "fraction": "1/2", "fraction_of": "heaviest standard",
                         "mode": "up_to"}}]
    cells = [cell(1, "업무정지 6개월", "다. 가", "2차", month(6)), cell(2, "업무정지 3개월", "라. 나", "2차", month(3))]
    q = {"unit": "susp", "row": ["다."], "column": ["2차"], "b": {"row": ["라."]}}
    got = ask(cells, rules, **q, facts={"combine": "heaviest", "aggravate": True})
    assert got["status"] == "range" and got["value"] == "6..9", got


def test_a_row_named_exactly_is_taken_over_a_longer_label():
    cells = [cell(1, "848", "관세주사", "정원", number(848)), cell(2, "1,042", "관세주사보", "정원", number(1042))]
    got = ask(cells, unit="num", row=["관세주사"])
    assert got["value"] == "848" and any("관세주사보" in d for d in got["doubts"]), got


def test_a_figure_asked_as_words_beside_a_column_of_words():
    cells = [cell(1, "14포인트 이상", "500㎖ 이하", "글자 크기"),
             cell(2, "3.5㎠ 이상", "500㎖ 이하", "사각형 크기",
                  {"type": "range", "of_kind": "quantity", "unit": "㎠", "lower": {"value": "3.5", "closed": True,
                                                                                  "word": "이상"}, "upper": None})]
    assert ask(cells, unit="action", row=["500㎖"], column=["사각형 크기"])["value"] == "3.5㎠ 이상"


SENTENCE = "다음의 경우에는 과태료 금액의 2분의 1 범위에서 줄일 수 있다."


def test_an_unread_limit_of_the_reducing_sentence_does_not_block_the_plain_amount():
    rules = [{"kind": "reduction", "source": SENTENCE, "modality": "may", "path": ["1."], "conditions": [],
              "params": {"fraction": "1/2", "mode": "up_to"}},
             {"kind": "cap", "source": SENTENCE, "modality": "must", "path": ["1."], "conditions": [], "params": {},
              "unparsed": SENTENCE}]
    cells = [cell(1, "400만원", "가. 업", "1차", money(4000000))]
    got = ask(cells, rules, unit="원", row=["가."], column=["1차"])
    assert got["value"] == "4000000" and any("not read" in d for d in got["doubts"]), got
    assert ask(cells, rules, unit="원", row=["가."], column=["1차"], facts={"reduce": True})["status"] == "refused"


def test_fines_of_two_rows_are_not_added_and_that_is_said():
    cells = [cell(1, "200만원", "가. 법인", "과태료", money(2000000)),
             cell(2, "100만원", "라. 법인", "과태료", money(1000000))]
    got = ask(cells, title="과태료의 부과기준", unit="원", row=["가."], column=["과태료"],
              also=[{"unit": "원", "row": ["라."], "column": ["과태료"]}])
    assert got["value"] == "2000000" and got["also"][0]["value"] == "1000000"
    assert any("제13조" in d for d in got["doubts"]), got["doubts"]


def test_a_figure_whose_unit_was_not_read_is_refused():
    cells = [cell(1, "3", "가. 업", "1차", number(3), context_missing=["unit"])]
    assert "unit of the figure" in ask(cells, unit="num", row=["가."], column=["1차"])["reason"]


def test_what_the_annex_gives_is_shown_beside_the_limit_of_the_act():
    rows = {("법제1조", "suspension"): {"ref": "법제1조", "kind": "suspension", "status": "resolved", "value": "6",
                                     "unit": "개월", "doubts": [], "candidates": [
                                         {"uid": "u", "provision": "p", "value": "6", "unit": "개월",
                                          "sentence": "6개월 이내의 기간을 정하여 정지를 명할 수 있다."}]}}
    rules = calc_rules.Rules(None, True, {})
    original = calc_rules._act_rows
    calc_rules._act_rows = lambda r: list(rows.values())
    try:
        assert calc_rules._act_ceiling((6, 9), "개월", rules) == (6, 6)
    finally:
        calc_rules._act_rows = original
    assert rules.used_ceilings[0]["cut_from"] == "6..9"
    assert any("the annex alone gives 6..9개월" in d and "6개월 이내" in d for d in rules.doubts)
