# SPDX-License-Identifier: Apache-2.0
"""A rule about named items limits those items alone, and the range of an extra payment is no ceiling."""
from collections import Counter

from lawlean.annex import rules, rules_forms


def held(step, kind, text, params=None):
    record = rules._rec(kind, "must", **(params or {}))
    record.update(source=text, path=["1."], origin="model")
    got = {"segments": [{"path": ["1."], "text": text, "status": "full", "rules": [kind]}], "rules": [record]}
    step("A", got, Counter(), [])
    return got


def test_ceiling_of_one_item_is_held_to_it():
    got = held(rules_forms.hold_items, "cap", "제2호라목에 대한 과태료의 금액은 1천만원을 넘지 못한다.", {"value": "1천만원"})
    [r] = got["rules"]
    assert r["conditions"] == [{"mark": "", "text": "제2호라목", "of": "items"}] and not r["unparsed"]


def test_items_that_cannot_be_placed_refuse_the_record():
    got = held(rules_forms.hold_items, "cap",
               "과태료를 늘려 부과하더라도 제2호가목 및 나목에 대한 과태료의 금액은 1천만원을 넘지 못한다.", {"value": "1천만원"})
    assert got["rules"][0]["unparsed"].startswith("not held: items")
    assert got["segments"][0]["status"] == "partial"


def test_reference_to_a_sibling_sentence_is_no_item():
    got = held(rules_forms.hold_items, "cap", "다만, 가중하는 경우에도 가목 및 나목에 따른 기간은 1년을 넘지 못한다.", {"value": "1년"})
    assert not got["rules"][0]["conditions"] and not got["rules"][0]["unparsed"]


def test_range_of_an_extra_payment_is_no_ceiling():
    text = "해당 공무원에게는 월 300,000원의 범위에서 지방자치단체의 조례로 정하는 금액을 추가로 지급할 수 있다."
    got = held(rules_forms.drop_extra_ceilings, "cap", text, {"value": "300,000원"})
    assert got["rules"] == [] and got["segments"][0]["status"] == "partial" and got["segments"][0]["rules"] == []


def test_ceiling_of_an_addition_to_the_amount_stays():
    got = held(rules_forms.drop_extra_ceilings, "cap", "가산하는 경우에도 총액은 500만원을 넘을 수 없다.", {"value": "500만원"})
    assert len(got["rules"]) == 1
