# SPDX-License-Identifier: Apache-2.0
"""Round 26, second part: what items name, an exception of one measure, references, and what a lead leaves open."""

from collections import Counter

from lawlean.annex import rules, rules_reach


def rec(kind: str, source: str, path=("1.",), unless: str = "", conditions=(), **params) -> dict:
    r = {"kind": kind, "params": params, "scope": "", "modality": "may", "limit": None, "applies_to": None,
         "conditions": [{"mark": "", "text": t, "of": of} for t, of in conditions], "source": source,
         "path": list(path), "unparsed": "", "origin": "model"}
    if unless:
        r["unless"] = [{"mark": "", "text": unless, "of": "inline"}]
    return r


def run(step, records: list[dict], segments: list[tuple]) -> list[dict]:
    got = {"rules": records,
           "segments": [{"path": list(p), "text": t, "rules": [], "status": "full"} for p, t in segments]}
    step("a", got, Counter(), [])
    return got["rules"]


def named(words: str, source: str, paths: list) -> str:
    r = rec("reduction", source, ("1.", "라."))
    r["items"] = {"only": words, "list": [{"under": "", "mark": "가"}]}
    got = {"rules": [r], "segments": [{"path": p, "text": "", "rules": []} for p in paths]}
    rules_reach.items_name("a", got, {"tables": [{"cells": [{"row_key": ["가. 위반"]}]}]}, Counter(), [])
    return r["items"]["list"][0]["names"]


def test_a_mark_without_a_number_names_the_general_rules_beside_it():
    paths = [["1.", "가."], ["1.", "나."], ["1.", "라."]]
    assert named("가목 및 나목", "가목 및 나목에 따른 처분을 감경할 수 있다.", paths) == "paragraph"
    assert named("가목", "제2호가목에 따른 처분을 감경할 수 있다.", paths) != "paragraph"
    assert named("가목", "위 표의 가목은 적용하지 않는다.", paths) != "paragraph"


def test_an_exception_of_one_measure_is_not_an_exception_of_the_rows():
    words = "제2호가목에 따른 지급제한 기준은 제외한다"
    source = f"지급제한 기준({words}) 또는 등록제한 기간의 2분의 1 범위에서 감경할 수 있다."
    r = rec("reduction", source, unless=words)
    r["items"] = {"except": "제2호가목", "list": [{"under": "제2호", "mark": "가"}]}
    [out] = run(rules_reach.one_measure, [r], [(["1."], source)])
    assert not out.get("items") and not out["unless"] and out["unparsed"]
    assert out["except_of_measure"]["measure"] == "지급제한" and out["except_of_measure"]["items"] == "제2호가목"


def test_a_reference_takes_no_grounds():
    s = "다음의 어느 하나에 해당하는 경우에는 제5호에 따른 효력정지기간을 줄일 수 있다."
    out = run(rules_reach.reference_without_grounds,
              [rec("reference", s, conditions=[("가벼운 경우", "listed")]),
               rec("reduction", s, conditions=[("가벼운 경우", "listed")])], [(["1."], s)])
    assert not out[0]["conditions"] and not out[0]["unparsed"] and out[1]["conditions"]


def test_a_bracket_after_raise_or_lower_leaves_the_raise_open():
    s = "처분을 가중하거나 감경(반드시 취소하여야 하는 경우는 제외한다)할 수 있다."
    after = "이 경우 그 처분기준의 2분의 1 범위에서 가중하거나 감경할 수 있다."
    out = run(rules_reach.raise_left_open, [rec("aggravation", after), rec("reduction", after)],
              [(["1."], s), (["1."], after)])
    assert out[0]["unparsed"] and not out[1]["unparsed"]


def test_a_proviso_under_an_arrears_condition_is_left_open():
    lead = "위반행위자가 과태료를 체납하고 있지 않은 경우에는 2분의 1 범위에서 줄일 수 있다."
    proviso = "다만, 7)에 해당하는 경우에는 2분의 1을 줄여야 한다."
    [out] = run(rules_reach.arrears_left_open, [rec("reduction", proviso)], [(["1."], lead), (["1."], proviso)])
    assert out["unparsed"]


def test_the_items_under_a_lead_stand_in_its_case():
    lead = "특별한 사유가 있다고 인정될 때는 처분을 다음의 기준에 따라 낮출 수 있다."
    under = "영업정지의 경우에는 2분의 1 범위에서 낮출 수 있다."
    r = rec("reduction", lead, ("1.", "다."), conditions=[("특별한 사유가 있다고 인정될 때는", "inline")])
    r["unparsed"] = "다음의 기준에 따라 / the listed grounds were not found"
    out = run(rules_reach.carry_lead_case, [r, rec("reduction", under, ("1.", "다.", "1)"))],
              [(["1.", "다."], lead), (["1.", "다.", "1)"], under)])
    assert not out[0]["unparsed"] and [c["text"] for c in out[1]["conditions"]] == ["특별한 사유가 있다고 인정될 때는"]


def test_a_lead_that_names_a_notice_is_still_read():
    # L010021.T3
    s = ("처분권자는 다음 각 목에 해당하는 사유를 고려하여 방송미디어통신위원회의 고시로 정하는 바에 따라 그 처분을 "
         "가중(가중하는 경우에도 6개월을 초과할 수 없다)하거나 감경(법 제13조제1항제1호에 해당하는 경우는 제외한다)할 수 있다.")
    status, got, _ = rules.parse_sentence(s)
    assert status == "full" and [r["kind"] for r in got] == ["aggravation", "reduction", "cap"]
    assert all(r["source"] == s for r in got)
