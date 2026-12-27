# SPDX-License-Identifier: Apache-2.0
"""Listed grounds as alternatives, a phrase that fits both directions, what is only weighed, equal cases joined, and
the exceptions of a replacement."""
import pytest

from lawlean.annex import calc_rules, calc_run


def rule(kind, grounds=(), inline=(), fraction="1/2", mok="가"):
    return {"kind": kind, "source": f"{mok}. {kind} 문장.", "modality": "may", "path": ["1.", f"{mok}."],
            "params": {"fraction": fraction, "mode": "up_to"},
            "conditions": [{"mark": "", "text": t, "of": "listed"} for t in grounds]
            + [{"mark": "", "text": t, "of": "inline"} for t in inline]}


def ask(rules, **facts):
    cell = {"r": 1, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": "100만원", "columns": ["과태료"],
            "row_key": ["가. 신고"], "value": {"type": "money", "value": "1000000", "unit": "원"}}
    return calc_run.safe_answer({"id": "t", "annex": "A", "unit": "원", "row": ["가."], "column": ["과태료"],
                                 "facts": facts}, {"id": "A", "title": "과태료", "tables": [{"cells": [cell]}]},
                                {"rules": rules, "segments": []}, True, {}, None)


def test_one_listed_ground_suffices_and_denying_one_leaves_the_others():
    rules = [rule("reduction", ["사소한 부주의인 경우", "시정을 마친 경우"])]
    assert ask(rules, reduce=True, not_holds=["사소한 부주의인 경우"])["value"] == "500000..1000000"
    none = ask(rules, reduce=True, not_holds=["사소한 부주의인 경우", "시정을 마친 경우"])
    assert none["value"] == "1000000"


def test_a_phrase_of_both_directions_is_taken_for_the_side_stated():
    rules = [rule("reduction", ["위반의 정도가 경미한 경우"]), rule("aggravation", ["위반의 정도가 중대한 경우"], mok="나")]
    assert ask(rules, reduce=True, holds=["위반의 정도"])["value"] == "500000..1000000"
    assert "fits 2 conditions" in ask(rules, reduce=True, aggravate=True, holds=["위반의 정도"])["reason"]


def test_what_is_only_weighed_is_no_case():
    words = "위반 행위자의 사업규모, 차단 노력 정도, 사회적 파급 효과 등을 고려하여"
    assert ask([rule("reduction", inline=[words])], reduce=True)["value"] == "500000..1000000"
    assert not calc_rules.RE_ONLY_WEIGHING.fullmatch("부담능력이 없는 경우로서 사정을 고려하여")


def test_equal_cases_are_one_with_their_conditions():
    rules = [rule("reduction", inline=[f"{w}의 경우"], mok=w) for w in "가나"]
    got = ask(rules, reduce=True)
    assert got["status"] == "conditional" and sorted(c["value"] for c in got["cases"]) == ["1000000", "500000..1000000"]
    assert sum(1 + len(c.get("or_assume", [])) for c in got["cases"]) >= 2 and " or " in calc_run._shown(got)


def sanction(replacement, row="가."):
    cells = [{"r": n, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": "지정취소", "columns": ["1차"],
              "row_key": [key], "value": {"type": "action", "value": "지정취소"}}
             for n, key in enumerate(("가. 거짓으로 지정받은 경우", "나. 기준에 미달한 경우"), 1)]
    return calc_run.safe_answer({"id": "t", "annex": "A", "unit": "action", "row": [row], "column": ["1차"],
                                 "facts": {"reduce": True}},
                                {"id": "A", "title": "행정처분의 기준", "tables": [{"cells": cells}]},
                                {"rules": [replacement], "segments": []}, True, {}, None)


REPLACE = {"kind": "replacement", "source": "지정취소인 경우에는 6개월의 업무정지로 감경할 수 있다.", "modality": "may",
           "path": ["1.", "다."], "params": {"from": "지정취소", "to": "6개월의 업무정지"}, "conditions": []}


@pytest.mark.parametrize("kept_out", [
    {"unless": [{"mark": "", "text": "제2호가목에 해당하는 경우", "of": "inline"}]},
    {"items": {"except": "제2호가목", "list": [{"under": "제2호", "mark": "가", "names": "row"}]}}])
def test_the_exceptions_of_a_replacement_keep_a_revocation_as_it_is(kept_out):
    assert sanction({**REPLACE, **kept_out})["value"] == "지정취소"
    assert sanction({**REPLACE, **kept_out}, "나.")["value"] != "지정취소"


def test_the_words_over_a_list_are_no_condition_beside_it():
    rules = [rule("reduction", ["사소한 부주의인 경우", "시정을 마친 경우"], ["행정청은 다음의 어느 하나에 해당하는 경우에는"])]
    assert ask(rules, reduce=True, not_holds=["사소한 부주의인 경우"])["value"] == "500000..1000000"


def test_an_exception_about_a_revocation_is_decided_by_a_row_that_suspends():
    cell = {"r": 1, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": "업무정지 2개월", "columns": ["1차"],
            "row_key": ["나. 기준에 미달한 경우"],
            "value": {"type": "suspension", "action": "업무정지", "period": [{"value": "2", "unit": "개월"}]}}
    reduction = {"kind": "reduction", "source": "이 경우 업무정지는 2분의 1 범위에서 감경할 수 있다.", "modality": "may",
                 "path": ["1.", "다."], "params": {"fraction": "1/2", "mode": "up_to"}, "conditions": [],
                 "unless": [{"mark": "", "text": "지정취소의 경우", "of": "inline"}]}
    got = calc_run.safe_answer({"id": "t", "annex": "A", "unit": "susp", "row": ["나."], "column": ["1차"],
                                "facts": {"reduce": True}},
                               {"id": "A", "title": "행정처분의 기준", "tables": [{"cells": [cell]}]},
                               {"rules": [reduction], "segments": []}, True, {}, None)
    assert got["value"] == "1..2", got
