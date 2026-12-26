# SPDX-License-Identifier: Apache-2.0
"""A list of grounds and a stated order of raises and reductions, and the doubt on a lead sentence that is skipped."""
import pytest

from lawlean.annex import calc_forms, calc_rules, calc_run
from lawlean.annex.calc import Refuse


def case(mark, direction, ground, share="1/2", base="table_amount"):
    return {"mark": mark, "direction": direction, "ground": [ground], "share": share, "amount": "", "base": base,
            "base_words": "과태료", "mode": "up_to", "excluded_marks": []}


def grounds(cases, **params):
    rec = {"kind": "by_ground", "path": ["1.", "나."], "source": "다음의 구분에 따라 늘릴 수 있다.", "conditions": [],
           "params": {"cases": cases, "exceptions": [], "incomplete": [], "combine": {"how": "not_stated"}, **params}}
    return {"rules": [rec]}


def run(value="1000000"):
    return lambda q: {"id": q.get("id"), "status": "value", "value": value, "unit": "원", "doubts": [], "applied": [],
                      "checked_ceilings": [{"value": "30000000", "unit": "원"}]}


RAISE = [case("1)", "raise", "1년 이내에 동일한 위반행위를 한 경우", base="previous_imposed"),
         case("2)", "raise", "그 밖에 과태료를 늘릴 필요가 있다고 인정되는 경우", share="1/1")]


def ask(record, facts):
    return calc_forms.by_ground({"id": "t", "facts": facts}, record, run())


def test_the_named_ground_gives_its_share():
    assert ask(grounds(RAISE), {"holds": ["늘릴 필요가 있다"]})["value"] == "1000000..2000000"
    got = ask(grounds(RAISE), {"holds": ["동일한 위반행위"], "previous_imposed": "500000"})
    assert got["value"] == "1000000..1250000"


def test_a_share_of_the_earlier_amount_needs_it():
    with pytest.raises(Refuse, match="previous_imposed"):
        ask(grounds(RAISE), {"holds": ["동일한 위반행위"]})


def test_no_ground_named_is_conditional_and_several_are_not_added_up():
    got = ask(grounds(RAISE), {"aggravate": True, "previous_imposed": "500000"})
    assert got["status"] == "conditional"
    assert [c["value"] for c in got["cases"]] == ["1000000..1250000", "1000000..2000000"]
    got = ask(grounds(RAISE), {"holds": ["동일한 위반행위", "늘릴 필요"], "previous_imposed": "500000"})
    assert [c["value"] for c in got["cases"]] == ["1000000..1250000", "1000000..2000000"]
    assert any("not added up" in d for d in got["doubts"])


def test_nothing_asked_leaves_the_query_to_the_rest():
    assert ask(grounds(RAISE), {}) is None
    assert ask(grounds(RAISE), {"holds": ["다른 사정"]}) is None


def test_the_other_direction_and_an_incomplete_list_refuse():
    with pytest.raises(Refuse, match="does not cover"):
        ask(grounds(RAISE), {"reduce": True, "aggravate": True})
    with pytest.raises(Refuse, match="not complete"):
        ask(grounds(RAISE, incomplete=["the list begins at 2)"]), {"aggravate": True})


def test_the_raise_is_cut_to_the_ceiling():
    assert ask(grounds(RAISE), {"holds": ["늘릴 필요"], "ceiling": "1500000"})["value"] == "1000000..1500000"


ORDER = {"kind": "application_order", "path": ["1.", "사."], "source": "다음의 순서에 따라",
         "params": {"incomplete": [], "steps": [
             {"mark": "1)", "item": "나", "by": "상습", "direction": "raise"},
             {"mark": "2)", "item": "다", "by": "수정신고", "direction": "lower"},
             {"mark": "3)", "item": "마", "by": "심신미약 등", "direction": "lower"}]}}


def step(item, kind, fraction):
    return {"kind": kind, "path": ["1.", f"{item}."], "modality": "must", "conditions": [], "source": "",
            "params": {"fraction": fraction} if fraction else {}}


STEPS = {"rules": [ORDER, step("나", "aggravation", "50/100"), step("다", "reduction", None),
                   step("마", "reduction", "50/100")]}


def test_steps_are_applied_one_after_the_other():
    got = calc_forms.application_order({"facts": {"holds": ["심신미약", "상습"]}}, STEPS, run("20000000"))
    assert got["value"] == "15000000"
    assert any("20000000" in d for d in got["doubts"])


def test_a_step_that_is_not_read_refuses_and_a_flag_names_no_step():
    with pytest.raises(Refuse, match="no share"):
        calc_forms.application_order({"facts": {"holds": ["수정신고", "상습"]}}, STEPS, run())
    with pytest.raises(Refuse, match="name the step"):
        calc_forms.application_order({"facts": {"reduce": True}}, STEPS, run())


def test_a_refusal_of_a_form_is_a_refused_answer():
    got = calc_run.safe_answer({"id": "t", "annex": "A", "facts": {"aggravate": True}}, None,
                               grounds(RAISE, incomplete=["x"]), True, {}, None)
    assert got["status"] == "refused" and "not complete" in got["reason"]


def test_a_lead_read_by_its_items_is_quoted_as_a_doubt():
    items = [{"kind": "reduction", "path": ["다.", "1)"], "conditions": [{"text": "영업정지처분의 경우에는"}]}]
    segments = [{"path": ["다.", "1)"], "text": "영업정지처분의 경우에는 …", "status": "full"}]
    lead = "위반의 정도가 경미하다고 인정되는 경우에는 그 처분기준을 다음의 구분에 따라 감경할 수 있다."
    rules = calc_rules.Rules({"segments": segments, "rules": items}, False, {"reduce": True})
    assert rules._read_by_items(["다."], lead, "")
    assert any(lead in d and "query's statement" in d for d in rules.doubts)


def test_a_ceiling_whose_only_reference_is_set_aside_limits_nothing():
    text = "기준에도 불구하고 지급 최고한도액을 정하여 지급할 수 있다."
    rec = {"kind": "cap", "path": ["비고"], "source": text, "sets_aside": "제2호", "params": {},
           "unparsed": "no ceiling: the provision named is the one the sentence sets aside"}
    rules = calc_rules.Rules({"rules": [rec], "segments": []}, False, {})
    assert rules.set_aside_cap(text) and any(text in d for d in rules.doubts)
    assert not rules.set_aside_cap("다른 문장은 상한을 정한다.")
