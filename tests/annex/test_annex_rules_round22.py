# SPDX-License-Identifier: Apache-2.0
"""Round 22: a record says no more than its sentence, and rule sentences the audit's queries stopped at."""

from collections import Counter

from lawlean.annex import rules, rules_forms


def apart(records: list[dict]) -> list[dict]:
    got = {"rules": records, "segments": [{"path": r["path"], "text": r["source"], "rules": [r["kind"]]}
                                          for r in records]}
    rules_forms.hold_apart("a", got, Counter(), [])
    return got["rules"]


def rec(kind: str, source: str, conditions=(), limit=None, scope="", **params) -> dict:
    return {"kind": kind, "params": params, "scope": scope, "modality": "must", "limit": limit, "applies_to": None,
            "conditions": [{"mark": "", "text": c, "of": "inline"} for c in conditions], "source": source,
            "path": ["1."], "unparsed": ""}


def test_a_bound_of_a_tier_is_no_ceiling():
    s = "거래 금액이 30억원 이하인 경우에는 그 금액의 100분의 10 이내를 부과한다."
    [r] = apart([rec("cap", s, limit={"kind": "fixed", "value": "30억원"}, value="30억원")])
    assert r["kind"] == "other" and r["limit"] is None and r["unparsed"]


def test_a_ceiling_stays():
    s = "과태료의 총액은 30억원을 초과할 수 없다."
    [r] = apart([rec("cap", s, limit={"kind": "fixed", "value": "30억원"}, value="30억원")])
    assert r["kind"] == "cap"


def test_one_act_under_two_standards_is_not_several_violations():
    s = "하나의 행위가 둘 이상의 과태료 부과기준에 해당하는 경우에는 그 중 금액이 큰 기준을 적용한다."
    [r] = apart([rec("heaviest", s, scope="several violations")])
    assert r["scope"] == "one violation, several criteria" and r["conditions"]


def test_either_one_act_or_several_violations_stays():
    s = "위반행위가 둘 이상이거나 하나의 행위가 둘 이상의 기준에 해당하는 경우에는 무거운 기준에 따른다."
    [r] = apart([rec("heaviest", s, scope="several violations")])
    assert r["scope"] == "several violations"


def test_a_condition_is_the_case_and_the_cure():
    s = "행정처분이 경고인 경우에는 1개월 이상의 기간을 정하여 개선할 것을 알리고, 그 기간 동안 위반행위가 개선되지 않으면 2차 위반한 것으로 본다."
    [r] = apart([rec("repeat_count_basis", s, conditions=[s])])
    assert [c["text"] for c in r["conditions"]] == ["행정처분이 경고인 경우", "그 기간 동안 위반행위가 개선되지 않으면"]


def test_the_subject_of_a_base_amount_is_no_condition():
    s = "1일당 과징금의 금액은 위반행위를 한 영업자의 연간 총매출액을 기준으로 산출한다."
    [r] = apart([rec("base_amount", s, conditions=["위반행위를 한 영업자의"], basis="위반행위를 한 영업자의 연간 총매출액")])
    assert r["conditions"] == []


def test_a_counting_scope_excludes_nothing():
    s = "과태료의 부과기준은 가목을 제외한 위반행위의 횟수에 따른 기준을 적용한다."
    out = apart([rec("repeat_count_basis", s), rec("exclusion", s, what="excluded")])
    assert [r["kind"] for r in out] == ["repeat_count_basis"]


def test_connected_violations_are_never_added_or_raised():
    proviso = ("다만, 위반내용이 인과관계에 있어 같은 사안인 경우로서 둘 이상의 개별기준을 적용할 수 있을 때에는 그 중 "
               "무거운 행정처분만 적용하고 합산ㆍ가중하여 처분하지 않는다.")
    status, got, _ = rules.parse_sentence(proviso)
    assert status == "full" and got[0]["kind"] == "heaviest" and got[0]["params"]["alone"]
    got[0]["path"] = ["1."]
    out = apart([rec("aggravation", "무거운 처분기준에 가중한다.", scope="several violations"), got[0]])
    assert out[0]["unless"][0]["text"] == got[0]["conditions"][0]["text"]


def test_the_sentences_now_read():
    for sentence, kinds in [
        ("과태료 부과 시 위반행위가 2가지 분류 이상인 경우에는 중한 과태료를 부과하되, 그 금액의 2분의 1까지 가중할 수 있다.",
         ["heaviest", "aggravation"]),
        ("도시철도채권의 최저 매입 금액은 5천원으로 한다.", ["floor"]),
        ("비고: 위 표 모목에 따라 부과할 수 있는 과태료의 최고한도액은 20만원으로 한다.", ["cap"]),
        ("점용료는 1원 단위까지 산정하되, 그 산정한 금액 중 100원 미만은 버린다(예: 1,950원→1,900원).", ["rounding"]),
        ("위 표의 제9호에 따른 항공교통업무정지처분을 하는 경우 인명피해와 재산 피해가 같이 발생한 경우에는 해당 "
         "항공교통업무정지기간을 합산하여 처분하되, 합산하는 경우에도 항공교통업무정지기간은 180일을 초과할 수 없다.",
         ["sum_of_several", "cap"]),
        ("제2호부터 제4호까지의 규정에 따라 가중된 처분을 하는 경우 가중처분의 적용 차수는 그 위반행위 전 처분 차수"
         "(제2호에 따른 기간 내에 처분이 둘 이상 있었던 경우에는 높은 차수를 말한다)의 다음 차수로 한다.",
         ["repeat_count_basis"]),
    ]:
        status, got, rest = rules.parse_sentence(sentence)
        assert (status, [r["kind"] for r in got]) == ("full", kinds), (sentence, rest)


def test_the_period_of_the_basis_is_no_condition():
    s = "행정처분일이 속한 연도의 전년도 1년간의 총 매출액을 기준으로 한다."
    [r] = apart([rec("base_amount", s, conditions=["행정처분일이 속한 연도의 전년도 1년간의"])])
    assert r["conditions"] == []
