# SPDX-License-Identifier: Apache-2.0
"""Penalties read by code and the sym/p6 sanction form. The sentences are made up."""
from lawlean.annot import irscore
from lawlean.corpus import slots
from lawlean.lean.symir import cap_of_penalties, check_penalties, penalty_notes, to_lean
from lawlean.extract import money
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
    assert r["penalties"] == [{"kind": "벌금", "ratio": [20, 100], "min_ratio": [13, 100], "base_unread": True}]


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
    r = PR.read("예제_장관은 매출액의 100분의 5 이하에 해당하는 금액과 정화에 드는 비용을 과징금으로 부과할 수 있다.")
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


PROVISO = ("예제_장관은 3억원 이하의 과징금을 부과할 수 있다. 다만, 과징금의 금액은 2억원을 초과할 수 없다. "
           "다만, 매출액이 없는 경우에는 1억원 이하의 과징금을 부과할 수 있다.")
ARTICLE = {"kind": "article", "num": 1, "branch": 0, "text": PROVISO, "children": []}


def test_penalty_provisos_get_linked_slots_only_for_p7():
    old = slots.article_slots("L1", ARTICLE, True)
    new = slots.article_slots("L1", ARTICLE, True, True)
    assert [s["slot"] for s in old] == ["N1", "N1b"] and not any("except_of" in s for s in old)
    assert [(s["slot"], s.get("except_of")) for s in new] == [("N1", None), ("N1b", "N1"), ("N1c", "N1")]
    assert "N1 의 예외" in slots.render(new) and "예외" not in slots.render(old)


def test_proviso_amount_is_an_exception_and_not_a_second_ceiling():
    listed = {s["slot"]: s for s in slots.article_slots("L1", ARTICLE, True, True)}
    spans = [dict(s, hint=listed[s["slot"]]["hint"],
                  **({"except_of": listed[s["slot"]]["except_of"]} if "except_of" in listed[s["slot"]] else {}))
             for s in irscore.slot_spans("L1", ARTICLE, True, True)]
    got = PR.slot_readings("L1", ARTICLE, spans)
    assert got["N1c"]["except_of"] == "N1" and got["N1c"]["penalties"][0]["when"]
    art = {"law": "L1", "slots": [{"slot": k, "unit": "L1.A1"} for k in ("N1", "N1c")],
           "penalties": {k: got[k] for k in ("N1", "N1c")}}
    item = lambda won, **kw: dict(kind="과징금", max=won, unit="원", **kw)
    together = {"sanctions": [{"id": "A1", "penalties": [item(300000000), item(100000000, when="예제_매출없음(x)")]}]}
    assert PR.problems(together, art) == [] and PR.mark_review(together, art) == 0
    assert [c["when"] for c in cap_of_penalties(together["sanctions"][0], {})] == ["¬(예제_매출없음(x))", "예제_매출없음(x)"]
    apart = {"sanctions": [{"id": "A1", "penalties": [item(300000000)]},
                           {"id": "A1", "penalties": [item(100000000, when="예제_매출없음(x)")]}]}
    assert any("함께" in p for p in PR.problems(apart, art))
    PR.mark_review(apart, art)
    assert all(cap_of_penalties(e, {}) == [] for e in apart["sanctions"])


def test_fixed_amounts_and_decimals():
    p = one("예제_장관은 예제_의무를 어긴 자에게 500만원의 이행강제금을 부과한다.")
    assert p == [{"kind": "이행강제금", "max": 5000000, "unit": "원", "exact": True}]
    assert one("예제_재산가액의 100분의 20에 해당하는 금액의 이행강제금을 부과한다.")[0]["exact"]
    assert "exact" not in one("예제_재산가액의 100분의 20에 해당하는 금액 이하의 이행강제금을 부과한다.")[0]
    assert one("예제_자는 이익의 1.5배에 상당하는 금액 이하의 벌금에 처한다.")[0]["max"] == 1.5
    good = {"id": "A1", "penalties": [{"kind": "이행강제금", "max": 5000000, "unit": "원", "exact": True}]}
    assert check_penalties(good) == [] and cap_of_penalties(good, {}) == [{"when": "⊤", "won": 5000000, "exact": True}]
    half = {"penalties": [{"kind": "벌금", "max": 1.5, "unit": "배", "of": "예제_이익"}]}
    assert cap_of_penalties(half, {"예제_이익": {"kind": "measure"}})[0]["ratio"] == [3, 2]


def test_higher_of_is_one_ceiling_or_not_read():
    r = PR.read("예제_자는 5년 이하의 징역 또는 관세액의 10배와 물품원가 중 높은 금액 이하에 상당하는 벌금에 처한다.")
    money_items = [p for p in r["penalties"] if p["kind"] == "벌금"]
    assert money_items == [{"kind": "벌금", "higher_of": [{"max": 10, "unit": "배", "base": "관세액"}, {"base": "물품원가"}]}]
    entry = {"id": "A1", "penalties": [{"kind": "벌금", "higher_of": [{"max": 10, "unit": "배", "of": "예제_관세액"}, {"of": "예제_원가"}]}]}
    vocab = {k: {"kind": "measure"} for k in ("예제_관세액", "예제_원가")}
    assert check_penalties(entry) == [] and len(cap_of_penalties(entry, vocab)[0]["any"]) == 2
    assert cap_of_penalties(entry, {"예제_원가": {"kind": "measure"}}) == []
    r = PR.read("예제_자는 그가 판 물건값의 3배와 5억원 중 높은 금액 이하의 벌금에 처한다.")
    assert r["unread"] and r["penalties"] == []


def test_what_is_not_understood_is_not_read_and_not_asked():
    r = PR.read("예제_자는 세율에서 1천분의 20을 뺀 세율로 산출한 금액의 5배 이하의 과태료에 처한다.")
    assert r["unread"] and not PR.sure(r) and "못 읽음" in PR.note_of(r)
    r = PR.read("예제_장관은 1일당 임대료를 더한 금액의 1천분의 3 이하의 이행강제금을 부과한다.")
    art = {"law": "L1", "slots": [{"slot": "N1", "unit": "L1.A1"}], "penalties": {"N1": r}}
    ans = {"sanctions": [{"id": "A1", "penalties": [{"kind": "이행강제금", "max": 5, "unit": "원"}]}]}
    assert PR.problems(ans, art) == [] and PR.mark_review(ans, art, asked=False) == 1
    assert cap_of_penalties(ans["sanctions"][0], {}) == []


def test_narrowing_conditions_are_carried():
    for sent in ("이 경우 그 물건을 판 때에는 그 판매금액의 4배 이상 10배 이하에 해당하는 벌금을 병과한다.",
                 "제2항의 경우 그 물건을 판 때에는 그 판매가격의 10배 이하에 해당하는 벌금을 병과한다.",
                 "예제_가액이 1억원을 초과하는 때에는 그 가액의 3배 이하의 벌금에 처한다."):
        assert PR.read(sent)["penalties"][0]["when"], sent
    got = one("다만, 이익이 없는 경우에는 3억원(예제_재범자의 경우에는 5억원)을 초과하지 아니하는 범위에서 과징금을 부과할 수 있다.")
    assert all(p["when"] for p in got) and got[-1]["alt"]
    assert one("예제_자는 1억원 이하의 벌금형을 과하되, 위반행위를 하면 해당 조문의 벌금형을 과한다.")[-1]["by_ref"]


def test_tax_recovery_is_not_a_penalty_for_p7():
    back = {"kind": "article", "num": 2, "branch": 0, "children": [],
            "text": "다음 각 호의 경우에는 감면받은 취득세를 추징한다."}
    assert slots.recovery(back["text"])
    assert not slots.recovery("제1항의 죄로 얻은 재산은 몰수하며, 몰수할 수 없는 때에는 그 가액을 추징한다.")
    assert not slots.recovery("범죄수익은 추징한다.")
    old = slots.article_slots("L1", back, True)
    new = slots.article_slots("L1", back, True, True)
    assert [s["hint"] for s in old] == ["sanction"] and [s["hint"] for s in new] == ["obligation"]


def test_an_amount_inside_the_condition_is_not_a_ceiling():
    got = PR.read("이 경우 거래한 대금 총액의 3배에 상당하는 금액이 1억원을 초과하는 때에는 3년 이하의 징역 또는 "
                  "거래한 대금 총액의 3배에 상당하는 금액 이하의 벌금에 처한다.")
    fines = [p for p in got["penalties"] if p["kind"] == "벌금"]
    assert len(fines) == 1 and "초과하는 때" in fines[0]["when"]


def test_fourth_reading_repairs():
    fixed = PR.read("예제_이익의 2배에 상당하는 과태료를 부과한다.")["penalties"][0]
    assert fixed["exact"] and fixed["max"] == 2
    term = PR.read("6개월 이상 3년 이하의 징역에 처한다.")["penalties"][0]
    assert (term["min"], term["min_unit"], term["max"], term["unit"]) == (6, "개월", 3, "년")
    kept = PR.read("다만, 예제_매출이 없는 경우등에는 3억원 이하의 과징금을 부과할 수 있다.")["penalties"][0]
    assert kept["when"].endswith("경우등")
    swapped = PR.read("예제_이익(예제_이익을 산정할 수 없는 경우에는 예제_가액)의 2배 이상 5배 이하의 벌금에 처한다.")
    assert swapped["penalties"][0]["base_unread"] and not PR.sure(swapped)
    added = PR.read("예제_죄를 저질러 징역에 처하는 경우에는 예제_가액의 2배 이상 10배 이하의 벌금을 병과한다.")
    assert "징역에 처하는 경우" in added["penalties"][0]["when"]
    listed = PR.read("다음 각 호의 구분에 따른 금액 이하의 과징금을 부과할 수 있다.")["penalties"][0]
    assert listed["formula"] and listed["base"] == "다음 각 호의 구분에 따른 금액"
    for limit in ("이 경우 과징금의 하한액은 2억원으로 한다.", "이 경우 과징금의 금액은 500억원을 초과할 수 없다."):
        assert PR.read(limit)["unread"] and not PR.sure(PR.read(limit))


def test_decimal_won_amount():
    assert money.amounts("1.5억원 이하")[0][2] == 150000000
    assert PR.read("1.5억원 이하의 과태료를 부과한다.")["penalties"][0]["max"] == 150000000


def test_a_term_is_not_given_for_the_whole_when_a_fine_stands_beside_it():
    bare = PR.read("제1항의 경우에는 10년 이하의 자격정지와 벌금을 병과할 수 있다.")
    assert bare["unread"] and not bare["penalties"]
    both = PR.read("5년 이상의 유기징역에 처하되, 예제_수수액에 상당하는 금액 이하의 벌금을 병과할 수 있다.")
    assert [p["kind"] for p in both["penalties"]] == ["징역", "벌금"] and both["penalties"][1]["formula"]


def test_byeonggwa_of_a_later_sentence_or_another_paragraph_reaches_the_items():
    from lawlean.llmops import penalty_read
    lead = "다음 각 호의 어느 하나에 해당하는 자는 5년 이하의 징역 또는 5천만원 이하의 벌금에 처한다."
    assert penalty_read.joint({"L1.A1": lead + " 이 경우 징역과 벌금을 병과(倂科)할 수 있다."}) == [("L1.A1", "may_both")]
    assert penalty_read.joint({"L1.A1": "", "L1.A1.P1": lead, "L1.A1.P2": "제1항의 징역과 벌금은 병과(倂科)할 수 있다."}) \
        == [("L1.A1.P1", "may_both")]
    assert penalty_read.joint({"L1.A1.P3": "제1항에 따라 징역에 처하는 경우에는 제1항에 따른 벌금을 병과할 수 있다."}) == []
    items = [{"kind": "징역", "max": 5, "unit": "년"}, {"kind": "벌금", "max": 50000000, "unit": "원"}]
    art = {"law": "L1", "key": "L1.A1", "slots": [{"slot": "N1", "unit": "L1.A1.I1"}],
           "penalties": {"N1": {"penalties": items, "combine": "may_both"}}}
    ans = {"sanctions": [{"id": "A1.I1", "src": "L1.A1.I1", "combine": "or", "penalties": items}]}
    assert penalty_read.apply_joint(ans, art) == 1 and ans["sanctions"][0]["combine"] == "may_both"
    assert penalty_read.problems(ans, art) == []


def test_byeonggwa_named_for_some_items_reaches_those_only():
    from lawlean.llmops import penalty_read
    lead = "다음 각 호의 어느 하나에 해당하는 자는 3년 이하의 징역이나 3천만원 이하의 벌금에 처한다."
    got = penalty_read.joint({"L1.A1": lead + " 다만, 제1호 및 제6호의 경우 징역형과 벌금형은 병과할 수 있다."})
    assert got == [("L1.A1.I1", "may_both"), ("L1.A1.I6", "may_both")]
    assert penalty_read.joint({"L1.A1.P3": "제1항제2호와 제2항의 징역과 벌금은 병과할 수 있다."}) \
        == [("L1.A1.P1.I2", "may_both"), ("L1.A1.P2", "may_both")]
    own = "제1항을 위반한 자는 5년 이하의 징역 또는 5천만원 이하의 벌금에 처하거나 이를 병과할 수 있다."
    assert penalty_read.joint({"L1.A1.P3": own}) == [("L1.A1.P3", "may_both")]
