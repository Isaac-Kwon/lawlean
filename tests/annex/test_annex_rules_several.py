# SPDX-License-Identifier: Apache-2.0
"""Rules for several violations: what is must and what is may, standards that differ and standards that are equal."""

from __future__ import annotations

import pytest

from lawlean.annex import rules


def _read(text: str) -> list[dict]:
    got = rules.parse([text])
    assert [s["status"] for s in got["segments"]] == ["full"]
    return got["rules"]


def _one(records: list[dict], kind: str) -> dict:
    found = [r for r in records if r["kind"] == kind]
    assert len(found) == 1
    return found[0]


def test_longest_period_plus_a_share_of_each_other_under_a_fixed_total():
    got = _read("별표 4에 따른 위반행위가 둘 이상인 경우에는 가장 긴 허가제한기간에 나머지 각각의 허가제한기간의 2분의 1 범위에서 "
                "가중하되, 합산한 기간은 3년을 초과할 수 없다.")
    raised = _one(got, "aggravation")
    assert raised["modality"] == "must"
    assert raised["params"]["fraction_of"] == "each other standard"
    assert _one(got, "cap")["params"]["value"] == "3년"


def test_one_amount_plus_shares_does_not_say_which_amount():
    got = _read("개별기준 같은 호에 해당하는 위반행위가 둘 이상인 경우에는 하나의 과징금에 다른 과징금의 2분의 1씩을 각각 더하여 "
                "과징금을 부과한다.")
    assert _one(got, "aggravation")["params"]["object"] == "one 과징금, not said which"


@pytest.mark.parametrize("verb, modality", [("가중할 수 있다", "may"), ("가중한다", "must")])
def test_may_and_must(verb, modality):
    got = _read("다만, 둘 이상의 처분기준이 모두 영업정지인 경우에는 각 처분기준을 합산한 기간을 넘지 아니하는 범위에서 무거운 "
                f"처분기준의 2분의 1 범위까지 {verb}.")
    assert _one(got, "aggravation")["modality"] == modality


def test_raise_within_the_sum_with_a_fixed_ceiling_as_well():
    got = _read("다만, 둘 이상의 처분기준이 모두 업무정지인 경우에는 각 처분기준을 합산한 기간을 넘지 아니하는 범위에서 무거운 "
                "정지처분기간에 각각의 정지처분기준의 2분의 1 범위까지 가중할 수 있되, 그 가중한 기간을 합산한 기간은 1년을 초과할 수 없다.")
    assert _one(got, "aggravation")["scope"] == "several violations all 업무정지"
    assert [r["params"]["value"] for r in got if r["kind"] == "cap"] == ["sum of the separate standards", "1년"]


def test_the_case_of_differing_standards_goes_with_the_raise():
    got = _read("위반행위가 둘 이상인 경우로서 그에 해당하는 각각의 처분기준이 다른 경우에는 그 중 무거운 처분기준에 따르며, 각각의 "
                "처분기준이 모두 업무정지인 경우에는 무거운 처분기준 일수의 2분의 1까지 가중하되, 각 처분기준일수를 합산한 기간을 "
                "초과할 수 없다.")
    assert _one(got, "heaviest")["params"]["standards"] == "differ"
    assert _one(got, "aggravation")["params"]["standards"] == "differ"


def test_a_proviso_on_differing_standards_carries_the_case():
    got = rules.parse(["위반행위가 둘 이상인 경우로서 그에 해당하는 각각의 처분기준이 다른 경우에는 가장 무거운 처분기준에 따른다. "
                       "다만, 각각의 처분기준을 합산한 기간을 넘지 않는 범위에서 무거운 처분기준의 2분의 1까지 늘릴 수 있다."])
    assert _one(got["rules"], "aggravation")["params"].get("standards") == "differ"


def test_each_repetition_with_a_ceiling_in_the_same_sentence():
    got = _read("위반행위에 대해 행정처분을 하기 위한 절차가 진행되는 기간 중에 반복하여 같은 위반행위를 적발한 때에는 그 위반 횟수마다 "
                "해당 행정처분 기준의 2분의 1씩을 더하여 처분하되, 그 상한 기간은 6개월을 초과할 수 없다.")
    assert _one(got, "per_repetition")["params"]["cap"] == "6"


def test_each_violation_separately_and_the_longest_there_is():
    assert _one(_read("위반행위가 둘 이상일 때에는 위반행위마다 각각 부과한다."), "sum_of_several")["modality"] == "must"
    assert _one(_read("이 경우 품목정지의 최대 기간이 1년을 초과하는 경우에는 1년으로 한다."), "cap")["params"]["value"] == "1년"


def test_one_act_that_is_several_violations():
    got = _read("하나의 행위가 Ⅱ. 개별기준에 따른 2개 이상의 위반행위에 해당하는 경우에는 가장 무거운 행정처분 기준만 적용한다.")
    assert _one(got, "heaviest")["conditions"]
