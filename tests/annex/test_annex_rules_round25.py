# SPDX-License-Identifier: Apache-2.0
"""Round 25: a proviso belongs to the sentence before it, and an exemption says what it shares."""

from collections import Counter

from lawlean.annex import rules_reach


def run(step, records: list[dict], texts: list[tuple]) -> dict:
    got = {"rules": records, "segments": [{"path": p, "text": t, "rules": [], "status": "full"} for p, t in texts]}
    step("a", got, Counter(), [])
    return got


def rec(kind: str, source: str, path=("1.",), **params) -> dict:
    return {"kind": kind, "params": params, "scope": "", "modality": "may", "limit": None, "applies_to": None,
            "conditions": [], "source": source, "path": list(path), "unparsed": "", "origin": "model"}


ALONE = "다음의 어느 하나에 해당하는 경우 과태료를 면제할 수 있다."
ARREARS = "다만, 과태료를 체납하고 있는 위반행위자에 대해서는 그렇지 않다."


def test_the_arrears_bar_of_an_exemption_is_on_the_exemption():
    got = run(rules_reach.bar_waivers, [rec("exclusion", ALONE, ("1.", "다."), waiver="allowed")],
              [(["1.", "다."], ALONE), (["1.", "다."], ARREARS)])
    assert [c["text"] for c in got["rules"][0]["unless"]] == ["과태료를 체납하고 있는 위반행위자"]


def test_a_bar_on_the_exemption_alone_leaves_the_reduction():
    both = "처분을 면제하거나 2분의 1의 범위에서 경감할 수 있다."
    bar = "다만, 등록취소에 해당하는 행정처분에 대해서는 이를 면제할 수 없다."
    got = run(rules_reach.bar_waivers, [rec("reduction", both, waiver="allowed", fraction="1/2")],
              [(["1."], both), (["1."], bar)])
    [r] = got["rules"]
    assert r["params"]["waiver"] == "allowed_except" and r["params"]["waiver_unless"] == [bar] and not r.get("unless")


def test_an_exemption_says_what_it_shares():
    both = "과태료 금액의 2분의 1 범위에서 줄이거나 면제할 수 있다."
    got = run(rules_reach.mark_waivers, [rec("reduction", both, waiver="allowed"), rec("exclusion", ALONE, waiver="allowed")], [])
    assert [r["params"]["waiver_shares"] for r in got["rules"]] == ["sentence", "alone"]


def test_an_item_that_is_a_general_rule_is_told_from_a_row():
    s = "가목 및 나목에 따른 처분을 감경할 수 있다."
    table = {"tables": [{"cells": [{"row_key": ["가. 첫째"]}, {"row_key": ["나. 둘째"]}]}]}
    entry = lambda mark: {"under": "", "mark": mark}
    got = {"rules": [{**rec("reduction", s), "items": {"only": "가목 및 나목", "list": [entry("가"), entry("나")]}},
                     {**rec("aggravation", "나목에 따른 과징금 금액의 2분의 1 범위에서 늘릴 수 있다."), "items": {"only": "나목", "list": [entry("나")]}},
                     {**rec("other", "법 제82조제1항제8호에 따른"), "items": {"only": "제8호", "list": [entry("제8호")]}}],
           "segments": [{"path": ["1.", "나."], "text": s}]}
    rules_reach.items_name("a", got, table, Counter(), [])
    first, second, act = got["rules"]
    assert [e["names"] for e in first["items"]["list"]] == ["row", "row"]
    assert [e["names"] for e in second["items"]["list"]] == ["paragraph"]
    assert "items" not in act


def test_grounds_carry_to_the_sentence_that_goes_on():
    first, then = "다음의 어느 하나에 해당하는 경우에는 감경할 수 있다.", "이 경우 그 처분기준의 2분의 1 범위에서 감경할 수 있다."
    a, b = rec("reduction", first), rec("reduction", then)
    a["conditions"] = [{"mark": "1)", "text": "사소한 부주의", "of": "listed"}]
    run(rules_reach.carry_grounds, [a, b], [(["1."], first), (["1."], then)])
    assert [c["text"] for c in b["conditions"]] == ["사소한 부주의"]


def test_an_opening_case_is_a_condition():
    s = "하나의 행위가 둘 이상의 위반행위에 해당하는 경우에는 무거운 기준에 따른다."
    got = run(rules_reach.carry_case, [rec("heaviest", s)], [])
    assert got["rules"][0]["conditions"][0]["text"] == "하나의 행위가 둘 이상의 위반행위에 해당하는 경우"


def test_up_to_is_not_exactly():
    got = run(rules_reach.up_to, [rec("aggravation", "과태료 금액의 2분의 1까지 가중할 수 있다.", fraction="1/2", mode="exact"),
                                  rec("reduction", "영업정지기간 7일을 감경한다.", value="7일", mode="exact")], [])
    assert [r["params"]["mode"] for r in got["rules"]] == ["up_to", "exact"]


def test_grounds_stay_under_their_heading():
    s = "다음의 가중 사유 또는 감경 사유가 있는 때에는 2분의 1 범위에서 가중하거나 감경할 수 있다."
    record = {"general_rules": [{"text": s + " 1) 가중 사유 가) 고의인 경우 2) 감경 사유 가) 부주의인 경우"}]}
    grounds = [{"mark": "가)", "text": t, "of": "listed"} for t in ("고의인 경우", "부주의인 경우")]
    a, b = rec("aggravation", s), rec("reduction", s)
    a["conditions"], b["conditions"] = list(grounds), list(grounds)
    got = {"rules": [a, b], "segments": []}
    rules_reach.split_grounds("a", got, record, Counter(), [])
    assert [c["text"] for c in a["conditions"]] == ["고의인 경우"]
    assert [c["text"] for c in b["conditions"]] == ["부주의인 경우"]
