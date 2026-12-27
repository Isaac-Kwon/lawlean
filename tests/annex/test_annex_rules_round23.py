# SPDX-License-Identifier: Apache-2.0
"""Round 23: typed items, exemption kept, rounding to a unit, fragments and repeated records."""

from collections import Counter

from lawlean.annex import rules, rules_forms


def run(step, records: list[dict]) -> list[dict]:
    got = {"rules": records, "segments": [{"path": r["path"], "text": r["source"], "rules": [r["kind"]],
                                          "status": "partial"} for r in records]}
    step("a", got, Counter(), [])
    return got["rules"]


def rec(kind: str, source: str, conditions=(), unparsed="", **params) -> dict:
    return {"kind": kind, "params": params, "scope": "", "modality": "must", "limit": None, "applies_to": None,
            "conditions": [{"mark": "", "text": c, "of": "inline"} for c in conditions], "source": source,
            "path": ["1."], "unparsed": unparsed}


def test_items_are_listed_with_their_heading():
    assert rules_forms.typed_items("제2호가목부터 다목까지 및 마목") == [
        {"under": "제2호", "from": "가", "to": "다"}, {"under": "제2호", "mark": "마"}]
    assert rules_forms.typed_items("제2호나목1)ㆍ2)") == [{"under": "제2호", "mark": "나", "sub": ["1)", "2)"]}]
    assert rules_forms.typed_items("제2호나목1)부터 5)까지") == [
        {"under": "제2호", "mark": "나", "sub_from": "1)", "sub_to": "5)"}]
    assert rules_forms.typed_items("위 표 제5호, 제5호의2 및 제11호") == [
        {"under": "위 표", "mark": "제5호"}, {"under": "위 표", "mark": "제5호의2"}, {"under": "위 표", "mark": "제11호"}]
    assert rules_forms.typed_items("같은 것") is None


def test_a_record_refused_for_its_items_is_held_to_them():
    s = "가목부터 다목까지의 규정에 따른 처분기준의 2분의 1의 범위에서 감경할 수 있다."
    [r] = run(rules_forms.type_items, [rec("reduction", s, unparsed="not held: item_scope: x", fraction="1/2")])
    assert r["items"]["list"] == [{"under": "", "from": "가", "to": "다"}] and not r["unparsed"]
    assert r["conditions"][0]["of"] == "items"


def test_a_pointer_to_another_item_limits_nothing():
    s = "라목에 따라 감경하여 부과할 과태료 금액의 100분의 20의 범위에서 추가로 감경할 수 있다."
    [r] = run(rules_forms.type_items, [rec("reduction", s, unparsed="not held: item_scope: x")])
    assert "items" not in r and r["unparsed"]


def test_an_exemption_that_may_be_given_is_kept():
    s = "과태료 금액의 2분의 1 범위에서 그 금액을 줄이거나 면제할 수 있다."
    [r] = run(rules_forms.hold_apart, [rec("reduction", s, fraction="1/2")])
    assert r["params"]["waiver"] == "allowed"


def test_a_condition_cut_by_a_bracket_is_one_again():
    s = "각각의 처분기준(업무정지인 경우는 제외한다)이 다른 경우에는 무거운 처분기준에 따른다."
    [r] = run(rules_forms.hold_apart, [rec("heaviest", s, conditions=["각각의 처분기준", "이 다른 경우에는"])])
    assert [c["text"] for c in r["conditions"]] == ["각각의 처분기준이 다른 경우에는"]


def test_a_record_read_twice_is_one():
    s = "업무정지 1개월은 30일로 본다."
    out = run(rules_forms.hold_apart, [rec("unit_conversion", s, month_days="30"),
                                       rec("unit_conversion", s, month_days="30")])
    assert len(out) == 1


def test_rounding_half_up_to_a_unit():
    status, [r], _ = rules.parse_sentence("이 경우 2,500원 미만은 버리고, 2,500원 이상은 5천원으로 올린다.")
    assert status == "full" and r["params"] == {"below": "5천원", "mode": "half_up", "half": "2,500원"}


def test_items_left_out_are_not_items_held_for():
    named = rules_forms._named_items
    assert named("지급제한 기준(제2호가목부터 라목까지에 따른 지급제한 기준은 제외한다)의 2분의 1") == {
        ("제2호가목부터 라목까지", "except")}
    assert named("최근 1년간(제2호수목의 위반행위는 최근 5년간으로 한다) 같은 위반행위") == {("제2호수목", "except")}
    assert named("위반행위(제2호서목의 위반행위만 해당한다)의 횟수") == {("제2호서목", "only")}
    assert named("별표 4 제1호가목에 따른 영업정지처분이 2개 이상인 경우") == set()
    assert named("제2호라목부터 사목까지 및 자목부터 카목까지의 위반행위 횟수에 따른") == {
        ("제2호라목부터 사목까지 및 자목부터 카목까지", "only")}
    assert rules_forms.typed_items("제2호라목부터 사목까지 및 자목부터 카목까지") == [
        {"under": "제2호", "from": "라", "to": "사"}, {"under": "제2호", "from": "자", "to": "카"}]
    assert named("나목 및 제2호에 따른 처분기준의 2분의 1") == set()
