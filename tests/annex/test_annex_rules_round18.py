# SPDX-License-Identifier: Apache-2.0
"""A share or amount chosen by ground, and an order of applying items: records no calculator reads yet."""
from collections import Counter

from lawlean.annex import rules, rules_forms


def built(*lines):
    record = {"general_rules": [{"text": x} for x in lines]}
    got = rules.parse_annex(record)
    rules_forms.attach("A", got, record, None, Counter(), [])
    return got, [r for r in got["rules"] if r["kind"] in rules_forms.KINDS]


LEAD = "부과권자는 다음의 어느 하나에 해당하는 경우에는 다음의 구분에 따른 금액의 범위에서 과태료를 늘릴 수 있다."


def test_amount_chosen_by_ground():
    got, forms = built(
        "1. 일반기준", "가. " + LEAD,
        "1) 위반행위자가 과태료 부과처분을 받은 날부터 1년 이내에 동일한 위반행위를 한 경우: 직전에 부과된 과태료 금액의 2분의 1",
        "2) 그 밖에 늘릴 필요가 있다고 인정되는 경우: 제2호의 개별기준에 따른 과태료 금액")
    [r] = forms
    assert r["kind"] == "by_ground" and r["unparsed"] == "not read by the calculator: by_ground"
    assert [(c["share"], c["base"]) for c in r["params"]["cases"]] == [("1/2", "previous_imposed"), ("1/1", "table_amount")]
    assert r["params"]["combine"]["how"] == "not_stated"
    [s] = [s for s in got["segments"] if s["text"] == LEAD]
    assert s["status"] != "full" and ["by_ground", LEAD] in s["missing"]


def test_list_read_only_in_part_is_not_held():
    _, forms = built("1. 일반기준", "가. " + LEAD, "1) 위반행위가 중대한 경우: 100분의 50의 범위",
                     "2) 그 밖의 경우: 위원회가 정하는 금액")
    assert forms == []


def test_ceiling_by_distinction_is_no_reduction_or_raise():
    _, forms = built("1. 일반기준", "가. 다만, 늘려 부과하는 경우에도 다음의 구분에 따른 금액을 넘을 수 없다.",
                     "1) 법 제1조 위반의 경우: 2천만원")
    assert forms == []


def test_order_of_application():
    _, forms = built(
        "1. 일반기준", "가. 가목부터 나목까지의 규정에 따른 가중·감경사유가 경합하는 경우에는 다음의 순서에 따라 벌금상당액을 가중하거나 감경한다.",
        "1) 가목의 위반 횟수에 의한 가중", "2) 나목의 수정신고에 의한 감경")
    [r] = forms
    assert [(x["item"], x["direction"]) for x in r["params"]["steps"]] == [("가", "raise"), ("나", "lower")]


def _held(text, *records):
    got = {"segments": [{"path": [], "text": text, "status": "full"}],
           "rules": [{**rules._rec(k, conditions=[{"mark": "", "text": c, "of": "inline"}]), "source": text, "path": []}
                     for k, c in records]}
    rules_forms.hold("X", got, Counter(), [])
    return got


def _said(r):
    return [c["text"] for c in r["conditions"]]


def test_an_opening_limit_is_on_every_record():
    got = _held("(주) 1. 피해자 본인에 한하여 세대주인 경우에는 50퍼센트를 가산하고, 노인인 경우에는 20퍼센트를 감액한다.",
                ("aggravation", "피해자 본인에 한하여"), ("reduction", "노인인 경우에는"))
    assert all("피해자 본인에 한하여" in " ".join(_said(r)) for r in got["rules"])
    assert len(_said(got["rules"][0])) == 1


def test_a_limit_on_a_step_and_on_a_thing():
    got = _held("과징금을 산정할 때(국내사업자만 해당한다) 중상자 2명을 사망자 1명으로 보되, 소수점 이하는 버린다.",
                ("rounding", ""))
    assert "국내사업자만 해당한다" in _said(got["rules"][0])
    got = _held("교육을 이수하여(처분 후에 받은 교육만 해당한다) 제출한 경우 7일을 감경하되, 대표자가 교육을 받은 경우에는 "
                "7일을 감경한다.", ("reduction", "처분 후에 받은 교육만 해당한다"), ("reduction", "대표자가 교육을 받은 경우"))
    assert "처분 후에 받은 교육만 해당한다" in _said(got["rules"][1])


def test_a_heaviest_that_loses_its_case_is_refused():
    got = _held("하위 3등급 사이의 부상이 중복된 경우에만 가장 높은 등급보다 한 등급 높은 금액으로 배상한다.",
                ("heaviest", "두 가지 이상 중복"))
    assert got["rules"][0]["unparsed"] and got["segments"][0]["status"] == "partial"


def test_two_kinds_of_damage_are_not_several_violations():
    got = _held("인명피해와 항공기 또는 제3자의 재산피해가 같이 발생한 경우에는 업무정지 기간을 합산하여 처분하되, 6개월을 "
                "초과할 수 없다.", ("sum_of_several", ""), ("cap", ""))
    assert got["rules"][0]["scope"] == "two kinds of damage of one case" and got["rules"][1]["applies_to"] == 0


def test_a_limit_of_a_clause_of_its_own_stays_there():
    got = _held("행정처분은 위반행위별로 해당 업종에 한정하여 처분하며, 가중된 기준은 최근 1년간 적용한다.", ("repeat_window", ""))
    assert got["rules"][0]["conditions"] == [{"mark": "", "text": "", "of": "inline"}]


def test_the_step_may_name_items():
    got = _held("제2호가목1)부터 7)까지에 따른 과징금을 산정할 때(국내사업자만 해당한다) 소수점 이하는 버린다.",
                ("rounding", ""))
    assert "국내사업자만 해당한다" in _said(got["rules"][0])


def _made(*parts):
    """(text, status, [(kind, conditions, params)]) per sentence -> what parse gives."""
    got = {"segments": [], "rules": []}
    for text, records in parts:
        got["segments"].append({"path": [], "where": "notes", "text": text, "status": "full",
                                "rules": [k for k, _ in records]})
        got["rules"] += [{**rules._rec(k, conditions=[{"mark": "", "text": c, "of": "inline"} for c in cs]),
                          "source": text, "path": []} for k, cs in records]
    return got


def test_the_period_of_a_case_is_no_window():
    case = "최근 3년간 2회 이상 처분을 받는 경우에는"
    got = _made((case + " 100분의 20을 가산한다.", [("repeat_window", []), ("aggravation", [case])]),
                ("이 경우 합산 금액은 1억원을 넘을 수 없다.", [("cap", [])]))
    got["rules"][2]["applies_to"] = 1
    rules_forms.drop_case_windows("X", got, Counter(), [])
    assert [r["kind"] for r in got["rules"]] == ["aggravation", "cap"] and got["rules"][1]["applies_to"] == 0
    assert got["segments"][0]["rules"] == ["aggravation"]
    stated = _made(("부과기준은 최근 3년간 위반행위로 처분을 받은 경우에 적용한다.",
                    [("repeat_window", []), ("exclusion", [])]))
    rules_forms.drop_case_windows("X", stated, Counter(), [])
    assert len(stated["rules"]) == 2


def test_a_provision_set_aside_is_not_referred_to():
    got = _made(("제2호의 기준에도 불구하고 최고한도액을 정할 수 있다.", [("cap", [])]))
    got["rules"][0]["params"]["ref"] = "제2호"
    rules_forms.drop_set_aside_refs("X", got, Counter(), [])
    r = got["rules"][0]
    assert "ref" not in r["params"] and r["sets_aside"] == "제2호" and r["unparsed"]
    assert got["segments"][0]["status"] == "partial"


def test_a_pointer_is_replaced_by_what_it_points_to():
    got = _made(("2분의 1까지 늘릴 수 있다.", [("aggravation", [])]),
                ("이 경우 상한을 넘을 수 없다.", [("cap", ["이 경우"])]))
    rules_forms.resolve_pointers("X", got, Counter(), [])
    assert got["rules"][1]["applies_to"] == 0 and got["rules"][1]["conditions"] == []
    got = _made(("보조자의 잘못으로 발생한 경우에는 그 보조자도 처분할 수 있다.", []),
                ("이 경우 그 처분은 2분의 1 범위에서 줄일 수 있다.", [("reduction", ["이 경우"])]))
    rules_forms.resolve_pointers("X", got, Counter(), [])
    assert _said(got["rules"][0]) == ["보조자의 잘못으로 발생한 경우에는"]
    got = _made(("처분을 감경할 수 있다.", [("reduction", [])]),
                ("이 경우 1개월은 30일로 본다.", [("unit_conversion", ["이 경우,"])]))
    rules_forms.resolve_pointers("X", got, Counter(), [])
    assert got["rules"][1]["conditions"] == []


def test_a_ceiling_after_a_formula_is_of_what_it_computes():
    got = _made(("가목의 과징금은 다음의 계산식에 따라 산정한다.", [("proportional_formula", [])]),
                ("이 경우 계산식에 따른 과징금은 300만원을 초과할 수 없다.", [("cap", ["이 경우"])]))
    rules_forms.resolve_pointers("X", got, Counter(), [])
    assert _said(got["rules"][1]) == ["가목의 과징금은 다음의 계산식에 따라 산정한다."]


def test_even_then_restricts_nothing():
    got = _made(("2분의 1까지 늘릴 수 있다.", [("aggravation", [])]),
                ("늘리는 경우에도 6개월을 넘을 수 없다.", [("cap", ["늘리는 경우에도"])]))
    got["rules"][1]["limit"] = {"kind": "fixed", "value": "6개월"}
    rules_forms.trim_conditions("X", got, Counter(), [])
    assert got["rules"][1]["conditions"] == [] and got["rules"][1]["applies_to"] == 0
    alone = _made(("합산하는 경우에도 6개월을 넘을 수 없다.", [("cap", ["합산하는 경우에도"])]))
    alone["rules"][0]["limit"] = {"kind": "fixed", "value": "6개월"}
    rules_forms.trim_conditions("X", alone, Counter(), [])
    assert _said(alone["rules"][0]) == ["합산하는 경우에도"]


def test_a_heaviest_keeps_its_own_case():
    both = "위반행위가 둘 이상인 경우에는 그 중 무거운 처분기준에 따르며, 처분기준이 같은 사업정지인 경우에는"
    got = _made((both + " 더하여 처분한다.", [("heaviest", [both])]))
    rules_forms.trim_conditions("X", got, Counter(), [])
    assert _said(got["rules"][0]) == ["위반행위가 둘 이상인 경우에는"]


def test_a_ceiling_on_a_sum_and_a_raise_is_put_on_neither():
    got = _made(("각 금액의 2분의 1을 더하고, 2분의 1까지 가중할 수 있다.", [("sum_of_several", []), ("aggravation", [])]),
                ("이 경우 해당 금액을 넘을 수 없다.", [("cap", ["이 경우"])]))
    rules_forms.resolve_pointers("X", got, Counter(), [])
    assert got["rules"][2]["applies_to"] is None and got["rules"][2]["conditions"] == []
