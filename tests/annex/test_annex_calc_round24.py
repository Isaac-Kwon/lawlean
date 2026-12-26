# SPDX-License-Identifier: Apache-2.0
"""A ceiling on the base of a rate, a ceiling of named items and a quote that holds only a number."""
from lawlean.annex import calc_base, calc_expr, calc_rules, calc_run

BASE = "매각금액이 12억원을 초과하는 경우에는 12억원으로 한다."


def cap(source, value, **kw):
    return {"kind": "cap", "source": source, "params": {"value": value}, "conditions": [],
            "limit": {"kind": "fixed", "value": value}, "path": ["1."], **kw}


def rate_table():
    cell = {"r": 1, "c": 0, "rs": 1, "cs": 1, "role": "value", "literal": "매각금액 x 2.6%", "columns": ["수수료"],
            "row_key": ["대행"], "value": {"type": "product", "value": "매각금액 x 2.6%", "of": "매각금액",
                                         "factor": "0.026", "unit": None}}
    return {"id": "A", "title": "수수료", "tables": [{"cells": [cell]}]}


def ask(query, record, rules=(), text=None):
    return calc_run.safe_answer({"id": "t", "annex": "A", **query}, record, {"rules": list(rules), "segments": []},
                                True, {}, text)


def test_a_limit_on_the_base_is_applied_to_the_base():
    query = {"unit": "원", "row": ["대행"], "of": 2000000000}
    got = ask(query, rate_table(), [cap(BASE, "12억원")])
    assert got["value"] == "31200000" and any("1200000000" in d for d in got["doubts"])
    assert ask({**query, "of": 1000000000}, rate_table(), [cap(BASE, "12억원")])["value"] == "26000000"


def test_a_limit_on_what_is_not_named_as_base_or_result_refuses():
    got = ask({"unit": "원", "row": ["대행"], "of": 2000000000}, rate_table(),
              [cap("연면적가격이 12억원을 초과하는 경우에는 12억원으로 한다.", "12억원")])
    assert got["status"] == "refused" and "not shown" in got["reason"]


def test_the_subject_of_a_limit():
    assert calc_base.limit_of(cap(BASE, "12억원"))[0] == "base"
    for words in ("과징금 산정금액이 10억원을 초과하는 경우에는 10억원으로 한다.",
                  "다만, 그 금액이 10억원을 초과하는 경우에는 10억원으로 한다."):
        assert calc_base.limit_of(cap(words, "10억원")) is None
    assert calc_base.own_items("제2호라목에 대한 과태료의 금액은 1천만원을 넘지 못한다.") == ["제2호라목"]
    assert calc_base.own_items("다만, 법 제30조제1항제2호가목에 대한 과태료의 상한을 넘을 수 없다.") == []
    assert calc_base.own_items("품목에 대한 정지기간은 1년을 넘지 못한다.") == []


def test_a_quote_of_a_number_alone():
    assert all(calc_expr.bare(x) for x in ("4mm 이상", "20만원", "100분의 10", "[10년]", "15일 이내"))
    assert not any(calc_expr.bare(x) for x in ("가로 4mm 이상", "글자 2센티미터", "[10년] 1. 민사"))


def drawing(cell_words):
    text = {"blocks": [{"t": "tbl", "rows": [[cell_words]]}]}
    record = {"id": "A", "title": "도장", "tables": []}
    return ask({"unit": "num", "compute": {"quote": "4mm 이상", "value": 4}}, record, text=text)


def test_a_number_that_stands_alone_is_refused_and_one_in_a_line_shows_the_line():
    assert "does not say in words" in drawing("4mm 이상")["reason"]
    got = drawing("글자는 4mm 이상으로 한다")
    assert got["status"] == "range" and any("글자는 4mm" in d for d in got["doubts"])


def test_a_reduction_of_named_items_says_so_where_the_row_is_not_one():
    rec = {"kind": "reduction", "path": ["1.", "다."], "source": "제2호나목 및 다목의 금액은 2분의 1의 범위에서 줄일 수 있다.",
           "items": {"only": "제2호나목 및 다목"}, "params": {"fraction": "1/2"}, "modality": "may",
           "conditions": [{"text": "제2호나목 및 다목", "of": "items"}]}
    rules = calc_rules.Rules({"rules": [rec], "segments": []}, False, {"reduce": True})
    rules.rows = [("가",)]
    assert rules.state(rec) is None and any("only" in d for d in rules.doubts)
