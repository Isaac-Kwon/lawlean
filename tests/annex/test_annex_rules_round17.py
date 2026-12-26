# SPDX-License-Identifier: Apache-2.0
"""A share that is a ceiling is not a share something is reduced or raised by."""
import pytest

from lawlean.annex import rules, rules_model


@pytest.mark.parametrize("text, kind, fraction", [
    ("라목에 따른 과태료의 감경사유가 2개 이상인 경우 해당 사유에 따른 감경의 범위를 합하여 감경할 수 있으나 "
     "그 합은 100분의 75의 범위를 초과할 수 없다.", "reduction", "100분의 75"),
    ("감경 사유가 여러 개 있는 경우라도 감경할 수 있는 범위는 과태료 금액의 2분의 1을 넘을 수 없다.", "reduction", "2분의 1"),
    ("중소기업의 경우에는 연차별 가중평균액의 100분의 2를 초과하지 않는 범위에서 해당 금액의 2배를 더한다.",
     "aggravation", "100분의 2"),
])
def test_ceiling_is_not_a_share_of_change(text, kind, fraction):
    records, _, refused = rules_model.map_sentence(
        text, {"rules": [{"kind": kind, "quote": text, "fraction": fraction}]})
    assert not [r for r in records if r["kind"] == kind]
    assert [r["check"] for r in refused] == ["ceiling"]


@pytest.mark.parametrize("text, kind", [
    ("과태료 금액의 2분의 1을 넘지 않는 범위에서 감경할 수 있다.", "reduction"),
    ("처분기준의 2분의 1 범위에서 가중할 수 있되, 합산한 기간은 1년을 초과할 수 없다.", "aggravation"),
])
def test_share_up_to_which_it_is_changed_stays(text, kind):
    records, _, refused = rules_model.map_sentence(
        text, {"rules": [{"kind": kind, "quote": text, "fraction": "2분의 1"}]})
    assert [r["kind"] for r in records if r["kind"] == kind] == [kind]
    assert not refused


@pytest.mark.parametrize("text, ref, scope", [
    ("사업정지기간은 제8조 및 별표 3에 따른 사업정지 기준에 따라 부과되는 기간을 말하며, 사업정지 1개월은 30일을 기준으로 한다.",
     "제8조 및 별표 3에 따른 사업정지 기준", "사업정지기간"),
    ("영업정지기간은 별표 2에 따라 산정된 기간(그 기간을 늘리거나 줄인 경우에는 그에 따라 늘어나거나 줄어든 기간을 말한다)을 "
     "말한다.", "별표 2", "영업정지기간"),
    ("이 기준에 명시되지 아니한 사항으로 처분의 대상이 되는 사항이 있을 때에는 이 기준 중 가장 유사한 사항에 따라 처분한다.",
     "이 기준 중 가장 유사한 사항", "not named in the standards"),
])
def test_reference_names_a_source_not_its_sentence(text, ref, scope):
    _, records, _ = rules._read_sentence(text)
    got = [r for r in records if r["kind"] == "reference"]
    assert [(r["params"]["ref"], r["scope"]) for r in got] == [(ref, scope)]


def test_reference_to_an_ordinance_by_its_name_alone():
    _, records, _ = rules._read_sentence("영업정지기간은 위반행위의 종류와 위반정도 등을 고려하여 보건복지부령으로 정하는 기간"
                                         "(늘리거나 줄이는 경우에는 늘거나 줄어든 기간을 말한다)을 말한다.")
    assert [r["params"]["ref"] for r in records] == ["보건복지부령"]


def one(text, **raw):
    records, _, refused = rules_model.map_sentence(text, {"rules": [{"quote": text, **raw}]})
    return records, [r["check"] for r in refused]


@pytest.mark.parametrize("text, kind, value, check", [
    ("신탁을 설정하는 경우에만 4년분부터의 특허료를 감경한다.", "reduction", "4년", "bound"),
    ("특별재난지역으로 선포된 날부터 1년간 적용하고 수수료를 감면한다.", "reduction", "1년", "bound"),
    ("제출명령에 위반한 경우에는 업무정지기간을 180일로 한다.", "reduction", "180일", "kind"),
])
def test_period_that_is_not_an_amount_of_change(text, kind, value, check):
    records, checks = one(text, kind=kind, value=value)
    assert not [r for r in records if r["kind"] == kind] and checks == [check]


@pytest.mark.parametrize("text", [
    "일반조종면허와 요트조종면허를 모두 소지한 사람의 경우에는 사용한 기구에 필요한 면허에 대해서만 취소해야 한다.",
    "처분권자는 행정처분(허가를 취소하여야 하는 경우는 제외한다) 전에 위반사항의 개선을 권고할 수 있다.",
])
def test_only_if_and_aside_are_not_exclusions(text):
    quote = "허가를 취소하여야 하는 경우는 제외한다" if "(" in text else text
    records, _, _ = rules_model.map_sentence(text, {"rules": [{"kind": "exclusion", "quote": quote}]})
    assert all(r["_note"] for r in records if r["kind"] == "exclusion")


def test_aside_of_the_count_is_an_exception_of_it():
    text = "위반행위(제2호파목의 위반행위는 제외한다)의 횟수에 따른 과태료의 가중된 부과기준은 최근 2년간 같은 위반행위로 과태료 부과처분을 받은 경우에 적용한다."
    records, _, _ = rules_model.map_sentence(text, {"rules": [
        {"kind": "repeat_window", "quote": text, "number": []},
        {"kind": "exclusion", "quote": "제2호파목의 위반행위는 제외한다", "conditions": ["제2호파목의 위반행위는 제외한다"]}]})
    assert [r["kind"] for r in records] == ["repeat_window"]
    assert [c["text"] for c in records[0]["unless"]] == ["제2호파목의 위반행위는 제외한다"]


def test_amount_not_paid_again_is_not_a_reduction():
    records, checks = one("재검사를 받는 경우에는 산정된 검사수수료에서 2만원을 제외한 나머지 금액을 추가로 내야 한다.",
                          kind="reduction", value="2만원")
    assert not [r for r in records if r["kind"] == "reduction"] and checks == ["kind"]


def test_share_of_the_sum_is_not_a_share_of_the_standard():
    records, checks = one("각각의 처분기준이 업무 정지인 경우에는 각각의 처분기준을 합산한 기간의 2분의 1까지 가중할 수 있다.",
                          kind="aggravation", fraction="2분의 1")
    assert not [r for r in records if r["kind"] == "aggravation"] and checks == ["base"]
