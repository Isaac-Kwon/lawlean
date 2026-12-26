# SPDX-License-Identifier: Apache-2.0
"""Bracket columns for different cases, maxima of the Act on money, unread sentences that can bear on an answer, "at
most" and foreign currency in formulas, and partly read sentences that change nothing. Hand-made tables; every repair
has a near miss that must not fire."""
from lawlean.annex import calc, calc_rules
from test_annex_calc import rec, record, table


def rng(lo, hi):
    end = {"closed": True}
    return {"type": "range", "of_kind": "money", "unit": "원",
            "lower": None if lo is None else {"value": str(lo), "closed": False},
            "upper": None if hi is None else {**end, "value": str(hi)}}


def won(n):
    return {"type": "money", "value": str(n), "unit": "원"}


def cell(r, c, value, columns, literal):
    return {"role": "value", "r": r, "c": c, "rs": 1, "columns": columns, "literal": literal, "row_key": [str(r)],
            "value": value}


def bracketed(first=("매출액", "소매업"), second=("매출액", "도매업"), other=((None, 10), (10, 30))):
    cells = []
    for r, (a, b) in enumerate(zip(((None, 10), (10, 20)), other)):
        cells += [cell(r, 1, rng(*a), list(first), f"{a}"), cell(r, 2, rng(*b), list(second), f"{b}"),
                  cell(r, 3, won(100 * (r + 1)), ["1일당 금액"], "x")]
    return {"cells": cells}


def ask(tb, num=15, column=("1일당",), rules_=(), segments=(), rows=None, **more):
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "column": list(column), **more}
    if num is not None:
        q["num"] = {"원": num}
    found = {"segments": [{"status": "partial", "text": t} for t in segments], "rules": list(rules_)}
    return calc_rules.answer(q, record(tb), found, True, rows)


# ── bracket columns under different headers ─────────────────────────────────────────────────────────────────────

def test_a_number_that_two_bracket_columns_place_differently_is_refused_and_the_columns_listed():
    got = ask(bracketed(), num=25)
    assert got["status"] == "refused" and '"소매업" | "도매업"' in got["reason"]


def test_a_named_bracket_column_is_used_alone():
    assert ask(bracketed(), column=("1일당", "도매업"))["value"] == "200"
    assert ask(bracketed(), column=("1일당", "소매업"))["value"] == "200"
    assert ask(bracketed(), num=25, column=("1일당", "도매업"))["value"] == "200"
    assert ask(bracketed(), num=25, column=("1일당", "소매업"))["status"] == "refused"      # no bracket holds 25


def test_columns_that_agree_need_no_name():
    assert ask(bracketed(), num=5)["value"] == "100"


def test_a_lower_and_an_upper_end_under_one_header_hold_together():
    tb = bracketed(first=("매출액",), second=("매출액",), other=((None, 30), (None, 40)))
    assert ask(tb, num=15)["value"] == "200"


# ── the maximum of the Act on an amount of money ────────────────────────────────────────────────────────────────

def money_row(*values, status="resolved"):
    candidates = [{"value": str(v), "unit": "원", "provision": "L000002.A8", "uid": f"L000002.A8.P{i}",
                   "sentence": "과징금을 부과할 수 있다."} for i, v in enumerate(values, 1)]
    return {("법 제8조", "과징금"): {"ref": "법 제8조", "kind": "과징금", "status": status,
                               "value": str(values[0]) if len(values) == 1 else None, "unit": "원", "doubts": [],
                               "reason": None, "sentence": "과징금을 부과할 수 있다.", "candidates": candidates}}


PLAIN = {"cells": [cell(0, 3, won(100), ["1일당 금액"], "x")]}
TIMES = ["*", "a", {"given": 30, "unit": ""}]


def test_an_amount_within_the_maximum_is_recorded_as_checked():
    got = ask(PLAIN, num=None, rows=money_row(5000), compute=TIMES)
    assert got["value"] == "3000" and got["checked_ceilings"][0]["value"] == "5000" and got["ceilings"] == []


def test_an_amount_above_the_one_maximum_is_cut():
    got = ask(PLAIN, num=None, rows=money_row(2000), compute=TIMES)
    assert got["value"] == "2000" and got["ceilings"][0]["source"] == "act" and got["checked_ceilings"] == []


def test_maxima_that_are_not_picked_are_named_and_not_applied():
    got = ask(PLAIN, num=None, rows=money_row(10000, 1000, status="per_provision"), compute=TIMES)
    assert got["value"] == "3000" and got["ceilings"] == [] and got["review_candidate"]
    assert "1000원" in got["open_grounds"][0]["why"]


def test_two_charges_added_are_not_cut():
    got = ask(PLAIN, num=None, rows=money_row(150), compute=["+", "a", "b"], b={"column": ["1일당"]})
    assert got["value"] == "200" and got["ceilings"] == [] and got["open_grounds"]


# ── unread sentences that can bear on an answer ─────────────────────────────────────────────────────────────────

def test_an_unread_sentence_about_a_maximum_is_named_and_a_definition_is_not():
    cap = "산정한 금액은 법 제8조의 상한을 고려한다."
    got = ask(PLAIN, num=None, segments=["거래금액은 전년도의 거래액을 기준으로 한다.", cap])
    assert [u["topic"] for u in got["unread"]] == ["maximum"] and got["unread"][0]["text"] == cap
    assert got["unread_rules"] == 2 and got["review_candidate"]


def test_an_unread_adjustment_is_not_named_where_there_is_none():
    text = "사정을 고려하여 감경할 수 있다."
    assert ask(PLAIN, num=None, segments=[text])["unread"]
    assert ask(PLAIN, num=None, segments=[text], facts={"reduce": False, "aggravate": False})["status"] != "refused"
    assert ask(PLAIN, num=None, segments=[text], facts={"reduce": False, "aggravate": False})["unread"] == []


# ── formulas quoted from the annex ──────────────────────────────────────────────────────────────────────────────

def formula(text, compute):
    return calc_rules.answer({"id": "q", "annex": "L000001.T0", "unit": "원", "compute": compute},
                             record({"cells": []}), {"segments": [], "rules": []}, True, None,
                             {"blocks": [{"t": "p", "text": text}]})


def test_a_rate_worded_as_a_most_gives_at_most():
    text = "위탁수수료의 요율은 13/1,000 이내로 한다."
    q = ["*", {"given": 1000, "unit": "원"},
         ["/", {"quote": "13/1,000 이내", "value": 13}, {"quote": "13/1,000 이내", "value": 1000}]]
    got = formula(text, q)
    assert got["value"] == "13" and got["at_most"]
    plain = formula(text.replace(" 이내", ""), ["*", {"given": 1000, "unit": "원"},
                    ["/", {"quote": "요율은 13/1,000", "value": 13}, {"quote": "요율은 13/1,000", "value": 1000}]])
    assert not plain["at_most"]


def test_a_quoted_foreign_amount_states_its_currency():
    text = "증서의 수수료는 미화 4달러로 한다."
    got = formula(text, ["*", {"given": 2, "unit": ""}, {"quote": "수수료는 미화 4달러", "value": 4}])
    assert got["value"] == "8" and got["unit"] == "미화 달러"


def test_cents_that_are_not_turned_into_dollars_are_refused():
    text = "1장당 미화 40센트로 한다."
    got = formula(text, ["*", {"given": 2, "unit": ""}, {"quote": "1장당 미화 40센트", "value": 40}])
    assert got["status"] == "refused" and "cents" in got["reason"]


# ── partly read sentences that change nothing, and names ────────────────────────────────────────────────────────

def test_no_earlier_disposition_needs_no_window():
    two = rec("repeat_window", "최근 2년간, 그 밖에는 최근 1년간 적용한다.", params={"years": "2"},
              unparsed="several periods")
    assert ask(PLAIN, num=None, rules_=[two], facts={"offence": {"count": 1, "priors": []}})["value"] == "100"
    one = {"count": 2, "priors": [{"years_ago": 0.5, "ordinal": 1}]}
    assert ask(PLAIN, num=None, rules_=[two], facts={"offence": one})["status"] == "refused"


def test_the_sentence_on_which_dates_a_window_is_measured_between_does_not_block_it():
    basis = "이 경우 위반행위에 대하여 행정처분을 한 날과 다시 같은 위반행위를 적발한 날을 각각 기준으로 하여 위반행위의 횟수를 계산한다."
    facts = {"offence": {"count": 2, "priors": [{"years_ago": 0.5, "ordinal": 1}]}}
    window = rec("repeat_window", "최근 1년간 적용한다.", params={"years": "1"}, unparsed=basis)
    assert ask(PLAIN, num=None, rules_=[window], facts=facts)["value"] == "100"
    other = {**window, "unparsed": "다만, 경고는 횟수에 넣지 아니한다."}
    assert ask(PLAIN, num=None, rules_=[other], facts=facts)["status"] == "refused"


def test_a_ceiling_that_only_overrides_another_item_is_applied():
    source = "나목에도 불구하고 산정금액이 2천원을 초과하는 경우 과징금은 2천원으로 한다."
    cap = rec("cap", source, params={"value": "2천원"}, limit={"kind": "fixed", "value": "2천원"},
              unparsed="나목에도 불구하고", conditions=[{"mark": "", "text": "산정금액이 2천원을 초과하는 경우", "of": "inline"}])
    got = ask(PLAIN, num=None, rules_=[cap], compute=TIMES)
    assert got["status"] == "value" and got["value"] == "2000"
    other = {**cap, "source": source.replace("2천원으로 한다", "3천원으로 한다")}
    assert ask(PLAIN, num=None, rules_=[other], compute=TIMES)["status"] != "value"


def test_a_marker_with_a_dot_starts_a_part_of_a_joined_label():
    labels = ["가. 거짓으로 지정받은 경우 나. 지정 후 다. 지정받은 날부터"]
    assert calc._has(labels, "다. 지정받은") and calc._has(labels, "나. 지정 후")
    assert not calc._has(["신고한다. 다만 그렇지 않다"], "만 그렇지")


def test_a_disposition_under_a_cited_item_is_decided_by_the_row():
    assert calc_rules.RE_CITED.fullmatch("법 제17조제3항제1호에 따른 지정취소")
    assert calc_rules.RE_CITED.fullmatch("법 제19조제1항제1호ㆍ제2호에 해당하는 경우는 제외한다")
    assert not calc_rules.RE_CITED.fullmatch("법 제17조제3항제1호에 따른 업무정지 기간")


def test_a_disposition_to_be_imposed_names_what_is_replaced():
    m = calc_rules.RE_IS_DISPOSITION.fullmatch("위반행위가 영업폐쇄 대상인 경우")
    assert m and m["from"] == "영업폐쇄"
