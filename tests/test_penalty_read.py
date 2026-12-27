# SPDX-License-Identifier: Apache-2.0
"""Penalties read by code and the sym/p6 sanction form. The sentences are made up."""
from lawlean.lean.symir import cap_of_penalties, check_penalties
from lawlean.llmops import penalty_read as PR


def test_reads_custody_money_and_choice():
    r = PR.read("예제_금지를 어긴 자는 3년 이하의 징역 또는 3천만원 이하의 벌금에 처한다.")
    assert r == {"penalties": [{"kind": "징역", "max": 3, "unit": "년"}, {"kind": "벌금", "max": 30000000, "unit": "원"}],
                 "combine": "or"}


def test_reads_life_term_behind_hanja_and_cumulative():
    r = PR.read("예제_물건을 만든 자는 무기(無期) 또는 5년 이상의 징역에 처한다. 1억원 이하의 벌금을 병과할 수 있다.")
    assert {"kind": "무기징역"} in r["penalties"] and r["combine"] == "may_both"


def test_parenthesis_and_lower_ratio():
    r = PR.read("예제_자는 2천만원(제2호의 자는 가액의 100분의 30) 이하의 벌금에 처한다.")
    assert r["penalties"] == [{"kind": "벌금", "max": 20000000, "unit": "원"}]
    r = PR.read("예제_금액의 100분의 13 이상 100분의 20 이하에 상당하는 벌금에 처한다.")
    assert r["penalties"] == [{"kind": "벌금", "ratio": [20, 100]}]


def test_levy_sentence_has_no_amount():
    assert PR.read("제1항에 따른 과태료는 대통령령으로 정하는 바에 따라 예제_장관이 부과ㆍ징수한다.") == {"levy": {"by": "대통령령"}}


def test_may_impose_slot_is_read():
    text = "예제_장관은 3억원 이하의 과징금을 부과할 수 있다."
    spans = [{"slot": "N1", "uid": "L1.A1.P1", "hint": "permission|power", "text": text, "start": 0, "end": len(text)}]
    art = {"kind": "article", "num": 1, "branch": 0, "text": "", "children": []}
    assert PR.slot_readings("L1", art, spans)["N1"]["penalties"] == [{"kind": "과징금", "max": 300000000, "unit": "원"}]


ART = {"law": "L1", "slots": [{"slot": "N1", "unit": "L1.A1.P1.I1"}],
       "penalties": {"N1": {"penalties": [{"kind": "징역", "max": 1, "unit": "년"},
                                          {"kind": "벌금", "max": 10000000, "unit": "원"}], "combine": "or", "lead": True}}}


def test_missing_or_different_amount_is_asked():
    ans = {"sanctions": [{"id": "A1.P1.I1", "penalties": [{"kind": "징역", "max": 12, "unit": "개월"}]}]}
    got = PR.problems(ans, ART)
    assert len(got) == 2 and "벌금" in got[0] and "징역" not in got[0] and "combine" in got[1]
    ans["sanctions"][0]["penalties"].append({"kind": "벌금", "max": 10000000, "unit": "원"})
    ans["sanctions"][0]["combine"] = "or"
    assert PR.problems(ans, ART) == []


def test_form_and_cap():
    entry = {"id": "A1", "penalties": [{"kind": "벌금", "max": 3, "unit": "배", "of": "예제_가액"}]}
    assert check_penalties(entry) == []
    assert cap_of_penalties(entry, {"예제_가액": {"kind": "measure"}}) == [{"when": "⊤", "ratio": [3, 1], "of": "예제_가액"}]
    assert check_penalties({"id": "A2", "imposer": "예제_장관", "levy": {"by": "대통령령"}}) == []
    assert check_penalties({"id": "A3", "penalties": [{"kind": "과태료"}]})
