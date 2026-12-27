# SPDX-License-Identifier: Apache-2.0
"""Penalties read by code and the sym/p6 sanction form. The sentences are made up."""
from lawlean.lean.symir import cap_of_penalties, check_penalties, penalty_notes, to_lean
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
    assert r["penalties"] == [{"kind": "벌금", "ratio": [20, 100], "base_unread": True}]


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


def test_per_day_base_and_range_ceiling():
    r = PR.read("예제_위원회는 1일당 장부가액에 1만분의 3을 곱한 금액을 초과하지 아니하는 범위에서 이행강제금을 부과할 수 있다.")
    assert r["penalties"] == [{"kind": "이행강제금", "ratio": [3, 10000], "per": "일", "base": "장부가액"}]
    assert PR.read("예제_위원회는 2억원의 범위에서 과징금을 부과할 수 있다.")["penalties"] == [
        {"kind": "과징금", "max": 200000000, "unit": "원"}]


def test_alternative_in_brackets_and_added_part():
    r = PR.read("예제_장관은 3억원(제2호의 경우에는 5억원) 이하의 과징금을 부과할 수 있다.")
    assert [p["max"] for p in r["penalties"]] == [300000000, 500000000] and r["penalties"][1]["alt"] == "제2호의 경우에는"
    r = PR.read("예제_장관은 매출액의 100분의 5 이하의 금액과 정화비용을 더한 금액을 과징금으로 부과할 수 있다.")
    assert r["penalties"][0]["added"] and r["penalties"][0]["base"] == "매출액"


def test_per_day_amount_is_never_asked_as_a_flat_cap():
    art = {"law": "L1", "slots": [{"slot": "N1", "unit": "L1.A1.P1"}],
           "penalties": {"N1": {"penalties": [{"kind": "이행강제금", "max": 2000000, "unit": "원", "per": "일"}], "combine": None}}}
    plain = {"sanctions": [{"id": "A1.P1", "penalties": [{"kind": "이행강제금", "max": 2000000, "unit": "원"}]}]}
    assert "per" in PR.problems(plain, art)[0]                     # asked once
    assert PR.mark_review(plain, art) == 1                         # it stays: review, and no total cap
    assert cap_of_penalties(plain["sanctions"][0], {}) == []
    assert "검토 필요" in penalty_notes(plain["sanctions"][0])[0]
    good = {"sanctions": [{"id": "A1.P1", "penalties": [{"kind": "이행강제금", "max": 2000000, "unit": "원", "per": "일"}]}]}
    assert PR.problems(good, art) == [] and PR.mark_review(good, art) == 0
    assert cap_of_penalties(good["sanctions"][0], {}) == [] and "1일당" in penalty_notes(good["sanctions"][0])[0]


def one(sentence):
    return PR.read(sentence)["penalties"]


def test_periods_and_number_of_times():
    p = one("예제_장관은 명령이 이행될 때까지 매달 100만원 이하의 범위에서 이행강제금을 부과할 수 있다.")[0]
    assert p["per"] == "월" and p["max"] == 1000000
    p = one("예제_장관은 1년에 2회, 매회 1억원의 범위에서 이행강제금을 부과ㆍ징수할 수 있다.")[0]
    assert p["per"] == "회" and p["times"] == "1년에 2회"
    p = one("예제_장관은 매년 1회 1억원의 범위에서 이행강제금을 부과할 수 있다.")[0]
    assert p["per"] == "회" and p["times"] == "매년 1회"


def test_base_is_the_whole_phrase_or_not_read():
    base = lambda t: one(t)[0].get("base")
    assert base("예제_장관은 정지 대신 갑사업 또는 을사업 매출액의 100분의 3 이하의 과징금을 부과할 수 있다.") == "갑사업 또는 을사업 매출액"
    assert base("예제_장관은 그 자에게 위반행위와 관련한 매출액의 100분의 3 이하의 과징금을 부과할 수 있다.") == "위반행위와 관련한 매출액"
    assert base("예제_장관은 부정판매한 자에 대하여 판매금액의 50배 이하의 범위에서 과징금을 부과할 수 있다.") == "판매금액"
    assert base("예제_위원회는 1일당 다음 각 호의 구분에 따른 금액에 1만분의 3을 곱한 금액을 초과하지 아니하는 범위에서 이행강제금을 부과할 수 있다.") \
        == "다음 각 호의 구분에 따른 금액"
    p = one("예제_장관은 그가 물건을 판매한 금액의 2배 이하의 범위에서 과징금을 부과할 수 있다.")[0]
    assert p["base_unread"] and "base" not in p


def test_bracket_without_case_added_part_and_formula():
    got = one("예제_장관은 2억원(예제_관리업자는 1억원) 이하의 과징금을 부과할 수 있다.")
    assert [p["max"] for p in got] == [200000000, 100000000] and got[1]["alt"] == "예제_관리업자는"
    assert one("예제_장관은 이익의 3배 이하에 해당하는 금액과 원상회복에 드는 비용을 과징금으로 부과할 수 있다.")[0]["added"]
    p = one("예제_장관은 처분한 자에게 해당 토지의 양도차액에 상응하는 금액의 범위에서 과징금을 부과할 수 있다.")[0]
    assert p["formula"] and p["base"] == "해당 토지의 양도차액" and "max" not in p
    p = one("예제_장관은 미달된 양에 해당하는 금액을 초과하지 아니하는 범위에서 과징금을 부과할 수 있다.")[0]
    assert p["formula"] and p["base_unread"]


def test_fallback_amount_is_never_the_general_ceiling():
    sent = "다만, 매출액이 없거나 산정이 곤란한 경우에는 5억원 이하의 과징금을 부과할 수 있다."
    r = PR.read(sent)
    assert r["penalties"][0]["when"] == "매출액이 없거나 산정이 곤란한 경우"
    art = {"law": "L1", "slots": [{"slot": "N1b", "unit": "L1.A1.P1"}], "penalties": {"N1b": r}}
    ans = {"sanctions": [{"id": "A1.P1", "penalties": [{"kind": "과징금", "max": 500000000, "unit": "원"}]}]}
    assert "when" in PR.problems(ans, art)[0]
    PR.mark_review(ans, art)
    assert cap_of_penalties(ans["sanctions"][0], {}) == []


def test_cases_told_apart_by_when_need_no_combine():
    entry = {"id": "A1", "penalties": [{"kind": "과징금", "max": 2, "unit": "원"},
                                       {"kind": "과징금", "max": 1, "unit": "원", "when": "예제_업자(x)"}]}
    assert check_penalties(entry) == []
    assert [c["when"] for c in cap_of_penalties(entry, {})] == ["¬(예제_업자(x))", "예제_업자(x)"]
    assert check_penalties({"id": "A2", "penalties": [{"kind": "과징금", "max": 1, "unit": "원", "per": "주"}]})


def test_lean_says_what_the_cap_leaves_out():
    entry = {"id": "L1.A1.P1", "src": "L1.A1.P1", "sort": "과태료", "imposer": "예제_장관", "mandatory": False,
             "subject": "⊤", "trigger": "⊤", "penalties": [{"kind": "이행강제금", "max": 5, "unit": "원", "per": "일"}], "cap": []}
    lean = to_lean({"law": "L1", "vocab": [], "norms": [], "sanctions": [entry], "deemings": []}, allow_dangling=True,
                   autofix=True)
    text = lean if isinstance(lean, str) else lean[0]
    assert "상한에서 뺌" in text and "1일당" in text and "capOk := fun w x m => True" in text
