# SPDX-License-Identifier: Apache-2.0
"""Round 26: a sentence that goes on from a lead stands under the exception of the lead."""

from collections import Counter

import pytest

from lawlean.annex import rules_reach

GOES_ON = "이 경우 그 처분이 업무정지인 경우에는 그 처분기준의 2분의 1 범위에서 감경할 수 있고, 지정취소인 경우에는 6개월의 업무정지로 감경할 수 있다."
PATH = ["1.", "라."]


def rec(kind: str, source: str, unless: str = "", path=PATH, items: dict | None = None, **params) -> dict:
    r = {"kind": kind, "params": params, "scope": "", "modality": "may", "limit": None, "applies_to": None,
         "conditions": [], "source": source, "path": list(path), "unparsed": "", "origin": "model"}
    if unless:
        r["unless"] = [{"mark": "", "text": unless, "of": "inline"}]
    if items:
        r["items"] = items
    return r


def run(records: list[dict], segments: list[tuple]) -> list[dict]:
    got = {"rules": records,
           "segments": [{"path": list(p), "text": t, "rules": [], "status": "full"} for p, t in segments]}
    rules_reach.inherit_exception("a", got, Counter(), [])
    return got["rules"]


def words(r: dict) -> list[str]:
    return [c["text"] for c in r.get("unless") or []]


ROWS = [  # L012585.T1 and .T3, L008749.T3, L004925.T1 and .T3, L005367.T1: the lead excepts row 가.
    "처분권자는 다음의 어느 하나에 해당하는 경우에는 제2호의 개별기준(제2호가목은 제외한다)에 따른 처분을 감경할 수 있다.",
    "처분권자는 다음의 어느 하나에 해당하는 경우에는 제2호(가목은 제외한다)의 개별기준에 따른 처분을 감경할 수 있다.",
    "처분권자는 위반행위의 동기 등을 고려하여 제2호에 따른 처분(제2호가목에 따른 처분은 제외한다)을 감경하거나 면제할 수 있다.",
]


@pytest.mark.parametrize("lead", ROWS)
def test_the_reduction_and_the_replacement_take_the_exception(lead):
    items = {"except": "제2호가목", "list": [{"under": "제2호", "mark": "가"}]}
    out = run([rec("reduction", lead, "제2호가목", items=dict(items)), rec("reduction", GOES_ON, fraction="1/2"),
               rec("replacement", GOES_ON, value="6개월")], [(PATH, lead), (PATH, GOES_ON)])
    for r in out[1:]:
        assert words(r) == ["제2호가목"] and r["items"]["except"] == "제2호가목" and not r["unparsed"]


def test_an_exception_of_the_reduction_does_not_reach_the_raise():
    # L004797.T4: "가중하거나 감경(… 제외한다)할 수 있다"
    lead = "처분권자는 다음의 사유를 고려하여 처분을 가중하거나 감경(법 제47조의2제1항제1호 및 제2호에 해당하는 경우는 제외한다)할 수 있다."
    bar = "법 제47조의2제1항제1호 및 제2호에 해당하는 경우"
    out = run([rec("aggravation", lead), rec("reduction", lead, bar), rec("aggravation", GOES_ON),
               rec("reduction", GOES_ON), rec("replacement", GOES_ON)], [(PATH, lead), (PATH, GOES_ON)])
    assert [words(r) for r in out[2:]] == [[], [bar], [bar]]


def test_a_lead_without_a_record_is_read_from_its_brackets():
    # L010021.T3
    lead = "처분을 가중(가중하는 경우에도 6개월을 초과할 수 없다)하거나 감경(법 제13조제1항제1호에 해당하는 경우는 제외한다)할 수 있다."
    out = run([rec("aggravation", GOES_ON), rec("replacement", GOES_ON)], [(PATH, lead), (PATH, GOES_ON)])
    assert [words(r) for r in out] == [[], ["법 제13조제1항제1호에 해당하는 경우"]]


def test_the_sentences_under_a_lead_that_announces_them():
    # L014024.T4
    lead = "제2호(가목 및 라목은 제외한다)의 개별기준에서 정한 처분을 다음의 기준에 따라 낮출 수 있다."
    under = "영업폐쇄의 경우에는 30일 이상의 영업정지로 낮출 수 있다."
    got = {"rules": [rec("reduction", lead, "가목 및 라목은 제외한다", ["1.", "다."]),
                     rec("replacement", under, path=["1.", "다.", "2)"])],
           "segments": [{"path": ["1.", "다."], "text": lead}, {"path": ["1.", "다.", "2)"], "text": under}]}
    rules_reach.bare_item_exception("a", got, Counter(), [])
    rules_reach.inherit_exception("a", got, Counter(), [])
    assert words(got["rules"][1]) == ["제2호가목 및 라목"] and got["rules"][1]["items"]["except"] == "제2호가목 및 라목"


def test_an_exception_of_one_measure_does_not_reach_another():
    # L012205.T4: the bracket excepts the payment ban only, and the sentence after speaks of the registration ban
    lead = "지급제한 기준(제2호가목부터 라목까지에 따른 지급제한 기준은 제외한다) 또는 등록제한 기준의 2분의 1 범위에서 감경할 수 있다."
    after = "이 경우 제2호가목 및 나목에 따른 등록제한 기간은 연 단위로 감경한다."
    out = run([rec("reduction", lead, "제2호가목부터 라목까지에 따른 지급제한 기준은 제외한다",
                   items={"except": "제2호가목부터 라목까지"}), rec("reduction", after)], [(PATH, lead), (PATH, after)])
    assert not words(out[1]) and not out[1].get("items") and not out[1]["unparsed"]


def test_no_exception_for_a_sentence_of_its_own_or_of_another_item():
    lead = ROWS[0]
    own = "처분권자는 위반행위의 동기를 고려하여 처분을 감경할 수 있다."
    other = ["1.", "마."]
    out = run([rec("reduction", lead, "제2호가목"), rec("reduction", own), rec("reduction", GOES_ON, path=other)],
              [(PATH, lead), (PATH, own), (other, GOES_ON)])
    assert [words(r) for r in out[1:]] == [[], []]


def test_a_proviso_between_leaves_the_reach_open():
    lead, proviso = ROWS[0], "다만, 위반행위가 중대한 경우에는 감경 기간을 줄인다."
    out = run([rec("reduction", lead, "제2호가목"), rec("reduction", GOES_ON)],
              [(PATH, lead), (PATH, proviso), (PATH, GOES_ON)])
    assert out[1]["unparsed"]
