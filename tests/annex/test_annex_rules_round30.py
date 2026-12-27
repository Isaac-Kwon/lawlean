# SPDX-License-Identifier: Apache-2.0
"""A lead that points at a list of cases ("다음 1) 및 2)의 사유를 고려하여"): the cases are listed grounds, also of the
"이 경우" sentence. The sentences are shortened from L012301.T2, L007464.T2 and L011456.T3."""
from collections import Counter

import pytest

from lawlean.annex import calc_run, rules, rules_reach

CASE = "위반행위가 사소한 부주의나 오류로 인한 것으로 인정되는 경우"
OTHER = "위반 행위자가 처음 해당 위반행위를 한 경우"
LEADS = {
    "L012301.T2": ["다. 처분권자는 다음 1) 및 2)의 사유를 고려하여 처분을 경감할 수 있다. 이 경우 업무정지는 처분기준의 2분의 1의 "
                   "범위에서 감경할 수 있고, 지정취소인 경우에는 6개월 이상의 업무정지 처분으로 경감할 수 있다."],
    "L007464.T2": ["다. 처분권자는 위반행위의 동기ㆍ내용 및 위반의 정도 등 아래에 해당하는 사유를 고려하여 그 처분을 감경할 수 있다. 이 "
                   "경우 그 처분이 업무정지인 경우에는 그 처분기준의 2분의 1 범위에서 감경할 수 있다."],
    "L011456.T3": ["다. 위반행위의 동기ㆍ내용 및 위반의 정도 등 1)부터 2)까지에 해당하는 사유를 고려하여 그 처분을 감경할 수 있다. 이 "
                   "경우 그 처분이 영업정지인 경우에는 그 처분기준의 2분의 1의 범위에서 감경할 수 있다."]}


def read(annex: str) -> dict:
    got = rules.parse([*LEADS[annex], f"1) {CASE}", f"2) {OTHER}"])
    rules_reach.reach(annex, got, {}, Counter(), [])
    return got


def ask(got: dict, action="업무정지", **facts) -> dict:
    cell = {"r": 1, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": f"{action} 6개월", "columns": ["1차"],
            "row_key": ["다. 위반행위"], "value": {"type": "suspension", "action": action,
                                                  "period": [{"value": "6", "unit": "개월"}]}}
    return calc_run.safe_answer({"id": "t", "annex": "A", "unit": "susp", "row": ["다."], "column": ["1차"],
                                 "facts": {"reduce": True, **facts}},
                                {"id": "A", "title": "행정처분", "tables": [{"cells": [cell]}]}, got, True, {}, None)


@pytest.mark.parametrize("annex", LEADS)
def test_the_reductions_list_the_cases(annex):
    got = read(annex)
    records = [r for r in got["rules"] if r["kind"] in ("reduction", "replacement")]
    assert records and all([c["text"] for c in r["conditions"] if c["of"] == "listed"] == [CASE, OTHER]
                           for r in records), records


@pytest.mark.parametrize("annex", LEADS)
def test_the_ground_given_denied_and_not_stated(annex):
    got, action = read(annex), "영업정지" if annex == "L011456.T3" else "업무정지"
    assert ask(got, action, holds=[CASE])["value"] == "3..6"
    assert ask(got, action, not_holds=[CASE, OTHER])["value"] == "6"
    assert ask(got, action)["value"] == "3..6"                       # `reduce` says one of the listed cases holds


def test_words_that_point_at_a_list_the_record_does_not_have_stay():
    r = {"kind": "reduction", "params": {}, "unparsed": "", "source": "s",
         "conditions": [{"mark": "", "of": "inline", "text": "다음 1) 및 2)의 사유를 고려하여"}]}
    rules_reach.weighing("a", {"rules": [r], "segments": []}, Counter(), [])
    assert r["conditions"] and r["unparsed"]


def test_general_words_without_a_list_are_weighed():
    r = {"kind": "reduction", "params": {}, "unparsed": "", "source": "s",
         "conditions": [{"mark": "", "of": "inline", "text": "위반행위의 동기ㆍ내용 및 횟수 등을 고려하여"}]}
    rules_reach.weighing("a", {"rules": [r], "segments": []}, Counter(), [])
    assert not r["conditions"] and not r["unparsed"]
