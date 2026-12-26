# SPDX-License-Identifier: Apache-2.0
"""Items named by an exception, items under a lead sentence, one per kind of sanction, and an amount printed once."""
from lawlean.annex import calc_rules, calc_run

GROUND = ("위반의 정도가 경미하다고 인정되는 경우에는 그 처분기준을 다음의 구분에 따라 감경할 수 있다.")
SEVERAL = "둘 이상의 위반행위를 한 경우로서 각각의 처분기준이 다른 경우에는 다음의 기준에 따라 처분한다."


def rules_of(actions, facts=None, segments=(), rows=()):
    out = calc_rules.Rules({"segments": list(segments), "rules": []}, False, facts or {})
    out.actions = list(actions)
    out.rows = list(rows)
    return out


def test_an_exception_that_names_an_item_is_settled_by_the_row():
    words = "제2호파목의 위반행위는 제외한다"
    assert rules_of((), rows=[("아",)]).among(words) is False
    assert rules_of((), rows=[("파",)]).among(words) is True
    assert rules_of((), rows=[None]).among(words) is None


def test_an_item_of_one_kind_is_chosen_by_the_sanction_of_the_row():
    lead = [{"path": ["다."], "text": GROUND, "status": "none"}]
    item = {"kind": "reduction", "path": ["다.", "1)"]}
    stop = rules_of((("영업정지",),), segments=lead)
    assert stop.judge("영업정지처분의 경우에는", item) is True
    assert stop.judge("등록취소처분의 경우", item) is False
    assert rules_of((("사업정지",),), segments=lead).judge("영업정지처분의 경우에는", item) is None
    assert rules_of((("",),), segments=lead).judge("영업정지처분의 경우에는", item) is None


def test_a_lead_on_a_ground_is_read_by_its_items_only_where_a_reduction_is_asked():
    items = [{"kind": "reduction", "path": ["다.", "1)"], "conditions": [{"text": "영업정지처분의 경우에는"}]}]
    segments = [{"path": ["다.", "1)"], "text": "영업정지처분의 경우에는 …", "status": "full"}]
    for facts, got in (({"reduce": True}, True), ({"reduce": "unknown"}, False), ({}, False)):
        rules = calc_rules.Rules({"segments": segments, "rules": items}, False, facts)
        assert rules._read_by_items(["다."], GROUND, "") is got
    rules = calc_rules.Rules({"segments": segments, "rules": items}, False, {"reduce": True})
    assert not rules._read_by_items(["다."], "제2호(가목은 제외한다)의 " + GROUND, "")


def test_an_item_of_several_violations_applies_only_under_its_lead():
    lead = [{"path": ["다."], "text": SEVERAL, "status": "partial"}]
    cap = {"kind": "cap", "path": ["다.", "2)"], "params": {"value": "1년"}, "source": "", "conditions": []}
    assert rules_of((), segments=lead).state(cap) is None
    assert rules_of((), segments=lead)._lead(cap) == "differ"


def test_an_amount_printed_once_for_a_group_of_rows_says_so():
    cell = {"r": 1, "c": 1, "rs": 9, "cs": 1, "role": "value", "literal": "3만원", "columns": ["범칙금액"],
            "value": {"type": "money", "value": "30000", "unit": "원"}, "row_key": ["2. 신호 위반"],
            "joined_by": "printed_once", "covers_rows": [1, 9]}
    record = {"id": "A", "title": "범칙금액", "tables": [{"cells": [cell]}]}
    got = calc_run.safe_answer({"id": "t", "annex": "A", "unit": "원", "row": ["2."]}, record, None, True, {}, None)
    assert got["value"] == "30000"
    assert any("printed once for a group of 9" in d for d in got["doubts"])


def test_no_empty_label_in_the_message_about_a_lost_label():
    def cell(r, keys, mark=None):
        out = {"r": r, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": "1", "columns": ["1차"], "row_key": keys,
               "value": {"type": "money", "value": "10000", "unit": "원"}}
        if mark:
            out["context_missing"] = [mark]
        return out
    record = {"id": "A", "title": "과태료", "tables": [{"cells": [cell(1, ["그 밖의 경우"], "parent_label")]}]}
    got = calc_run.safe_answer({"id": "t", "annex": "A", "unit": "원", "row": ["그 밖의"]}, record, None, True, {}, None)
    assert got["value"] == "10000"
    assert not any('""' in d for d in got["doubts"])
