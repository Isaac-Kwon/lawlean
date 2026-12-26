# SPDX-License-Identifier: Apache-2.0
"""What a sentence states and no record holds (`rules_lost`)."""
from __future__ import annotations

from collections import Counter

import pytest

from lawlean.annex import rules, rules_lost, rules_model


def rec(kind, conditions=(), unless=(), limit=None, scope="", **params):
    r = rules._rec(kind, "may", scope=scope, conditions=[{"mark": "", "text": c, "of": "inline"} for c in conditions],
                   limit=limit)
    r["params"] = params
    if unless:
        r["unless"] = [{"mark": "", "text": c, "of": "inline"} for c in unless]
    return r


def kinds(text, *records, **kw):
    return {k for k, _ in rules_lost.lost(text, list(records), **kw)}


@pytest.mark.parametrize("text, record, kind", [
    ("과태료 금액의 상한은 100만원으로 한다.", rec("cap", ref="제2호"), "amount"),
    ("처분기준의 2분의 1 범위에서 줄일 수 있다.", rec("reduction", mode="up_to"), "share"),
    ("총 정지기간은 1년을 초과할 수 없다.", rec("cap", value="6개월"), "period"),
    ("3회 이상 위반한 때에는 가중한다.", rec("aggravation", conditions=["위반한 때"]), "count"),
    ("5대를 초과하는 1대마다 3일을 더한다.", rec("per_unit_addition", per="1", unit="대", add="3일"), "count"),
    ("영업에 한정하여 영업정지처분을 한다.", rec("exclusion", what="excluded"), "only"),
    ("최근 1년간(제2호나목은 제외한다) 적용한다.", rec("repeat_window", years="1"), "except"),
    ("제2호다목부터 사목까지의 과태료 금액을 줄일 수 있다.", rec("reduction", mode="unstated"), "item_scope"),
    ("처분은 6개월을 초과할 수 없다.", rec("other", text="6개월"), "ceiling"),
])
def test_a_piece_no_record_holds_is_named(text, record, kind):
    assert kind in kinds(text, record)


@pytest.mark.parametrize("text, record", [
    ("최근 1년 이내 같은 위반행위로 처분을 받은 경우에 적용한다.",
     rec("repeat_window", conditions=["같은 위반행위로 처분을 받은 경우"], years="1")),
    ("처분을 받은 경우[제2호바목1)에 해당하는 경우는 제외한다]에 적용한다.",
     rec("repeat_window", conditions=["처분을 받은 경우"], unless=["제2호바목1)에 해당하는 경우"])),
    ("나목에 따라 산정된 과징금 금액의 2분의 1 범위에서 줄일 수 있다.",
     rec("reduction", fraction="1/2", mode="up_to")),
    ("「대기환경보전법」 제92조제12호에 따라 300만원 이하의 벌금을 문다.",
     rec("cap", value="300만원", limit={"kind": "fixed", "value": "300만원"})),
    ("처분기준의 1차 위반, 2차 위반이란 처분을 받은 횟수를 말한다.", rec("repeat_count_basis", next="prior_plus_1")),
])
def test_a_held_piece_is_not_named(text, record):
    assert not rules_lost.lost(text, [record])


def test_a_lone_second_item_narrows_only_beside_another_table():
    text = "제2호의 규정에 따른 과태료 금액을 줄일 수 있다."
    r = rec("reduction", mode="unstated")
    assert "item_scope" not in kinds(text, r)
    assert "item_scope" in kinds(text, r, second_table=True)


def test_the_items_a_reduction_is_stated_for_are_its_scope():
    r = rec("reduction", fraction="1/2")
    rules_lost.item_scope([r], "제2호 및 제3호의 개별기준에 따른 사용금지기간의 2분의 1 범위에서 줄일 수 있다.")
    assert r["scope"] == "제2호 및 제3호의 개별기준"


def test_a_full_model_sentence_that_loses_a_figure_is_partial():
    text = "과태료 금액의 상한은 100만원으로 한다."
    record = {**rec("cap", ref="제2호"), "source": text, "path": ["1."], "unparsed": "", "run": "r", "sentence_id": "s"}
    got = {"segments": [{"path": ["1."], "text": text, "status": "full", "rules": ["cap"], "unparsed": "",
                         "read_by": "model"}], "rules": [record]}
    stats, log = Counter(), []
    rules_model._check_lost("A.T1", got, stats, log)
    s = got["segments"][0]
    assert s["status"] == "partial" and s["missing"][0][0] == "amount"
    assert record["unparsed"].startswith("not held: amount")
    assert stats["model.lost.amount"] == 1 and log[0]["check"] == "lost"


def test_grounds_announced_by_classes_are_attached():
    got = rules.parse(["가. 장관은 다음 각 구분에 따른 규정에 해당하는 사유를 고려하여 처분 기준의 2분의 1 범위에서 그 처분을 줄일 수 있다.",
                       "1) 위반행위가 사소한 부주의나 오류로 인한 것으로 인정되는 경우"])
    assert any(c["of"] == "listed" for r in got["rules"] for c in r["conditions"])


def test_announced_grounds_that_no_record_holds_are_named():
    r = rec("reduction", conditions=["다음 1)부터 3)까지의 사유를 고려하여"], fraction="1/2", mode="up_to")
    text = "다음 1)부터 3)까지의 사유를 고려하여 2분의 1 범위에서 감경할 수 있다."
    assert "grounds" in kinds(text, r)
    r["conditions"].append({"mark": "1)", "text": "경미한 경우", "of": "listed"})
    assert "grounds" not in kinds(text, r)


@pytest.mark.parametrize("lead", ["다음 1)부터 3)까지의 규정에 해당하는 사유를", "다음의 해당 사유를", "다음 각 세목에 해당하는 사유를",
                                  "다음의 구분에 따른 사유를"])
def test_the_grounds_under_these_announcements_are_attached(lead):
    got = rules.parse([f"가. 처분권자는 {lead} 고려하여 그 처분기준의 2분의 1 범위에서 감경할 수 있다.",
                       "1) 위반행위가 사소한 부주의나 오류로 인한 것으로 인정되는 경우"])
    assert any(c["of"] == "listed" for r in got["rules"] for c in r["conditions"])


def test_a_replacement_without_a_direction_holds_the_case_of_mitigation():
    text = "감차명령을 감경하는 경우에는 90일 이상의 운행정지로 한다."
    r = rec("replacement", value="90일", mode="at_least")
    assert "case" not in kinds(text, r, pattern=True)
    r["params"]["direction"] = "heavier"
    assert "case" in kinds(text, r, pattern=True)


@pytest.mark.parametrize("text, raw_ref, want", [
    ("물류창고업자의 경우 법 제21조의9제1항에 따른 과징금의 상한을 넘을 수 없다.", "법 제18조제1항", "법 제21조의9제1항"),
    ("법 제32조제1항과 제2항에 따른 과태료 금액의 상한을 넘을 수 없다.", "제2항", "법 제32조제1항과 제2항"),
])
def test_the_ceiling_cites_the_articles_named_for_it(text, raw_ref, want):
    raw = {"conditions": ["물류창고업자의 경우"]} if "물류" in text else {}
    assert rules_model._listed_ref(rules_model._part_ref(raw_ref, raw, text), text) == want


def test_more_than_a_share_is_not_the_share():
    text = "100분의 50을 넘는 금액을 줄일 수 있다."
    assert "bound" in kinds(text, rec("reduction", fraction="50/100", mode="exact"))


def test_a_pattern_sentence_is_partial_only_for_a_hard_piece():
    text = "영업에 한정하여 영업정지처분을 한다."
    record = {**rec("exclusion", what="excluded"), "source": text, "path": ["1."], "unparsed": ""}
    got = {"segments": [{"path": ["1."], "text": text, "status": "full", "rules": ["exclusion"], "unparsed": ""}],
           "rules": [record]}
    stats, log = Counter(), []
    rules_model.check_patterns("A.T1", got, stats, log)
    assert got["segments"][0]["status"] == "full" and log[0]["check"] == "flag_pattern"
