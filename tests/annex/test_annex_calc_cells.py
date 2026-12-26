# SPDX-License-Identifier: Apache-2.0
"""Cells the calculator must not read too freely: two measures, a rate per bracketed unit, a bare int in compute."""
from lawlean.annex import calc_rules
from test_annex_calc import record, table, won


def ask(rows, segments=(), row="가.", column="1차", unit="원", **more):
    q = {"id": "q", "annex": "L000001.T0", "unit": unit, "row": [row], "column": [column], **more}
    rule = {"segments": [{"status": "partial", "text": t} for t in segments], "rules": []}
    return calc_rules.answer(q, record(table(rows)), rule, True)


def test_two_measures_are_named_as_words_only():
    for kind in ("alternatives", "combined"):
        rows = [(["가. 표시 위반"], "1차", {"type": kind, "value": "표시정지 6개월 및 판매정지 6개월"})]
        got = ask(rows, unit="action")
        assert got["value"] == "표시정지 6개월 및 판매정지 6개월" and got["doubts"]
        assert ask(rows, unit="susp")["status"] == "refused"
        assert ask(rows, unit="action", facts={"reduce": True})["status"] == "refused"


def per(n):
    return {**won(n), "per": "1GB"}


RATES = [(["1) 100GB 이상 ～ 1TB 미만"], "가산수수료", per(20))]


def test_a_rate_per_bracketed_unit_is_stated_and_not_multiplied():
    assert ask(RATES, row="1)", column="가산")["value"] == "20"
    got = ask(RATES, row="1)", column="가산", compute=["*", "a", 150])
    assert got["status"] == "refused" and "bracket floor" in got["reason"]
    days = [(["1) 30억원 이상"], "1일당 금액", {**won(5), "per": "업무정지 1일"})]
    assert ask(days, row="1)", column="1일당", compute=["*", "a", 30])["value"] == "150"


def test_a_bare_int_in_compute():
    rows = [(["가. 신고"], "1차", won(100))]
    assert ask(rows, compute=["*", "a", 3])["value"] == "300"
    assert calc_rules._unit_of(["mul", "a", 3], {"a": "원"}, {}) == "원"


def test_a_waiver_of_the_amount_is_an_open_ground():
    note = "인터넷으로 자료를 제공하는 경우에는 기본수수료를 무료로 한다."
    rows = [(["가. 신고"], "1차", won(100))]
    got = ask(rows, [note])
    assert got["value"] == "100" and got["open_grounds"][0]["why"].startswith("may waive")
    assert ask(rows, [note], facts={"not_holds": ["인터넷으로 자료를 제공하는"]})["open_grounds"] == []
