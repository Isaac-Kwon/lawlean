# SPDX-License-Identifier: Apache-2.0
"""Cases joined by "or", weighing, a proviso about items, a repeat that brings another measure, idle limit words."""

from collections import Counter

from lawlean.annex import rules, rules_reach


def rec(kind: str, source: str, conditions=(), **params) -> dict:
    return {"kind": kind, "params": params, "scope": "", "modality": "may", "limit": None, "applies_to": None,
            "conditions": [{"mark": "", "text": t, "of": "inline"} for t in conditions], "source": source,
            "path": ["1."], "unparsed": "", "origin": "model"}


def seg(text: str, *path: str) -> dict:
    return {"text": text, "path": list(path) or ["1."], "status": "full", "rules": []}


def alternatives(record: dict) -> dict:
    got = {"rules": [record], "segments": [seg(record["source"])]}
    rules_reach.alternatives("a", got, {}, Counter(), [])
    return got


def of(record: dict) -> list[str]:
    return [c["of"] for c in record["conditions"]]


def test_each_of_two_cases_suffices_and_a_case_of_its_own_row_has_its_own_record():
    a = "제2호에 따른 반환명령의 원인이 된 위반행위가 경미한 부주의로 인한 경우이거나"
    b = "제3호에 따른 지급 제한의 원인이 된 위반행위가 수령자의 책임 없는 사유로 인한 경우에는"
    got = alternatives(rec("reduction", f"{a} {b} 해당 호에 따른 지급 제한 기간의 2분의 1의 범위에서 줄일 수 있다.", [a, b]))
    assert [(r["items"]["only"], [c["text"] for c in r["conditions"]]) for r in got["rules"]] == \
        [("제2호", [a]), ("제3호", [b])]


def test_cases_joined_by_or_are_listed_grounds():
    three = ["위반 정도가 경미하거나", "검사로부터 기소유예 처분을 받거나", "법원으로부터 선고유예의 판결을 받은 경우에는"]
    got = alternatives(rec("reduction", " ".join(three) + " 경감할 수 있다.", three))
    assert of(got["rules"][0]) == ["listed"] * 3
    two = ["영업행위를 한 사실이 적발되었거나", "6개월 이내에 다시 같은 위반행위를 한 경우에는"]
    got = alternatives(rec("aggravation", f"{two[0]}, 영업정지처분을 받은 후 {two[1]} 가중한다.", two))
    assert of(got["rules"][0]) == ["inline"] * 2        # words between the two cases: where the second begins is open
    got = alternatives(rec("aggravation", " ".join(two).replace("거나 ", "거나, ") + " 가중한다.", two))
    assert of(got["rules"][0]) == ["listed"] * 2


def test_cases_that_must_all_hold_stay_conditions():
    for source, cases in (("위반행위자가 처음 위반한 경우로서 3개월 이상 모범적으로 영업한 경우에는 줄인다.",
                           ["위반행위자가 처음 위반한 경우로서", "3개월 이상 모범적으로 영업한 경우에는"]),
                          ("위반행위를 자진하여 신고하고 조사에서 진술한 경우에는 줄인다.",
                           ["위반행위를 자진하여 신고하고", "조사에서 진술한 경우에는"])):
        assert of(alternatives(rec("reduction", source, cases))["rules"][0]) == ["inline"] * 2


def test_an_or_inside_a_name_is_marked():
    got = alternatives(rec("exclusion", "무인민원발급창구 또는 통합창구를 통하여 발급하는 경우에는 감경하지 않는다.",
                           ["무인민원발급창구", "통합창구를 통하여 발급하는 경우"]))
    r = got["rules"][0]
    assert of(r) == ["inline"] * 2 and r["unparsed"]


def test_what_is_weighed_is_no_condition_and_a_case_still_is():
    weighed, case = "위반행위의 동기와 그 결과 등을 고려하여", "고의성이 없다고 인정되는 경우에는"
    mixed = "그 처분이 업무정지인 경우에는 위반행위의 동기 등을 고려하여"
    r = rec("reduction", f"{weighed} {case} 줄일 수 있다.", [weighed, case, mixed])
    rules_reach.weighing("a", {"rules": [r], "segments": []}, Counter(), [])
    assert [c["text"] for c in r["conditions"]] == [case, mixed] and r["params"]["weighed"] == [weighed]


def test_the_pieces_of_a_weighed_list_are_weighed():
    pieces = ["사업규모", "사업지역의 특수성", "경위 및 정도 등"]
    r = rec("reduction", f"{pieces[0]}, {pieces[1]}, {pieces[2]}을 고려하여 감경할 수 있다.", pieces)
    rules_reach.weighing("a", {"rules": [r], "segments": []}, Counter(), [])
    assert not r["conditions"] and r["params"]["weighed"] == pieces


def bars(proviso: str, read: bool = True) -> dict:
    lead = seg("처분을 다음의 구분에 따라 낮출 수 있다.", "1.", "다.")
    item = seg("업무정지의 경우에는 2분의 1 범위에서 낮출 수 있다.", "1.", "다.", "1)")
    got = {"segments": [lead, seg(proviso, "1.", "다."), item],
           "rules": [{**rec("reduction", s["text"]), "path": s["path"]} for s in (lead, item)]}
    if read:
        got["rules"].append({**rec("exclusion", proviso, ["제2호가목 및 사목에 해당하는 경우"], what="no reduction"),
                             "path": ["1.", "다."]})
    rules_reach.item_bars("a", got, Counter(), [])
    return got


def test_a_proviso_about_items_travels_with_its_lead():
    for proviso, read in (("다만, 제2호가목 및 사목에 해당하는 경우에는 경감할 수 없다.", True),
                          ("다만, 제2호가목 또는 아목에 해당하면 낮출 수 없다.", False)):
        got = bars(proviso, read)
        words = got["rules"][-1]["items"]["only"]
        assert words.startswith("제2호가목") and [r["items"]["except"] for r in got["rules"][:2]] == [words] * 2
    other = bars("다만, 고의인 경우에는 경감할 수 없다.", False)
    assert len(other["rules"]) == 2 and "items" not in other["rules"][0]


def test_a_repeat_that_brings_another_measure():
    s = ("다만, 위반행위에 대하여 업무정지 처분을 받은 날부터 3년 이내에 다시 같은 위반행위를 한 경우에는 "
         "수수료 수납 중단 처분을 해야 한다.")
    got = {"segments": [seg(s)], "rules": [rec("other", s)]}
    rules_reach.repeat_then("a", got, Counter(), [])
    found = {r["kind"]: r["params"] for r in got["rules"]}
    assert found["replacement"] == {"mode": "replace", "from": "업무정지", "to": "수수료 수납 중단", "direction": "heavier"}
    assert found["repeat_window"] == {"years": "3", "same": "same violation"}
    assert found["repeat_count_basis"]["start"] == "disposition_received"
    counted = {"segments": [seg(s)], "rules": [rec("repeat_window", "최근 1년간", years="1")]}
    rules_reach.repeat_then("a", counted, Counter(), [])
    assert [r["kind"] for r in counted["rules"]] == ["repeat_window", "replacement"]      # it has its own window


def test_words_of_a_limit_that_set_none_make_no_record():
    bracket = "금액의 2분의 1 범위에서 줄일 수 있다(과태료 금액의 상한ㆍ하한을 정하고 세부 기준을 위임한 경우도 포함한다)."
    for text, want in ((bracket, 0), ("숙박비는 실비 상한액에도 불구하고 낮은 금액을 지급할 수 있다.", 0),
                       ("합산하되 그 상한기간은 1년을 초과할 수 없다.", 1)):
        records: list = []
        rules.mark_limits([{**seg(text), "status": "partial"}], records)
        assert len(records) == want


def test_a_list_that_mixes_a_section_with_another_number_is_left():
    r = rec("reduction", "제3호에 따른 과태료 금액의 2분의 1 범위에서 줄일 수 있다.")
    r["items"] = {"only": "제3호", "list": [{"under": "", "mark": "제3호"}]}
    record = {"tables": [{"section": "2. 개별기준", "cells": [{"row_key": ["3. 위반"]}]}]}
    rules_reach.items_name("a", {"rules": [r], "segments": [seg("그 밖의 기준", "3.", "가.")]}, record, Counter(), [])
    assert r["items"]["list"][0]["names"] == "paragraph"
