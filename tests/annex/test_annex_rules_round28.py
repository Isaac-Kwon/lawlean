# SPDX-License-Identifier: Apache-2.0
"""Model readings read once more: an exemption alone, a 호 that holds the standards, the case of the clause before."""

from collections import Counter

from lawlean.annex import rules_reach


def rec(kind: str, source: str, conditions=(), **params) -> dict:
    return {"kind": kind, "params": params, "scope": "", "modality": "may", "limit": None, "applies_to": None,
            "conditions": [{"mark": "", "text": t, "of": "inline"} for t in conditions], "source": source,
            "path": ["1."], "unparsed": "", "origin": "model"}


def run(step, record: dict) -> dict:
    step("a", {"rules": [record], "segments": []}, Counter(), [])
    return record


def test_a_sentence_that_only_exempts_is_no_reduction():
    alone = run(rules_reach.exemption_alone, rec("reduction", "중소기업인 경우에는 수수료를 면제할 수 있다.", waiver="allowed"))
    assert alone["kind"] == "exclusion" and alone["params"]["what"] == "excluded"
    both = run(rules_reach.exemption_alone, rec("reduction", "수수료를 면제하거나 감면할 수 있다.", waiver="allowed"))
    assert both["kind"] == "reduction"


def test_a_sum_does_not_take_the_case_of_the_heaviest_clause():
    s = ("하나의 행위가 둘 이상의 위반행위에 해당하는 경우에는 그 중 가장 중한 과태료를 부과하고, 둘 이상의 위반행위가 "
         "경합하는 경우에는 각각 부과한다.")
    out = run(rules_reach.sum_case, rec("sum_of_several", s, ["하나의 행위가 둘 이상의 위반행위에 해당하는 경우",
                                                               "둘 이상의 위반행위가 경합하는 경우에는"]))
    assert [c["text"] for c in out["conditions"]] == ["둘 이상의 위반행위가 경합하는 경우에는"]


def test_a_ho_with_the_standards_is_no_row():
    r = rec("reduction", "제3호의 과태료 부과기준에 해당하는 금액의 2분의 1 범위에서 줄일 수 있다.")
    r["items"] = {"only": "제3호", "list": [{"under": "", "mark": "제3호"}]}
    record = {"tables": [{"cells": [{"row_key": ["3. 위반"]}]}]}
    rules_reach.items_name("a", {"rules": [r], "segments": []}, record, Counter(), [])
    assert r["items"]["list"][0]["names"] == "paragraph"
