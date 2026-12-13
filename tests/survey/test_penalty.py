# SPDX-License-Identifier: Apache-2.0
"""PA5: conversion table, amounts, severity, violation type."""
from __future__ import annotations

from lawlean.survey import penalty


def test_conversion_table_is_marked_and_sourced():
    rows = penalty.load_table()
    assert {r["role"] for r in rows} >= {"main", "band_low", "band_high"}
    for r in rows:
        assert r["source"] and r["reason"]
        assert "owner must confirm before publication" in r["status"]
    assert "owner must confirm before publication" in penalty.TABLE.read_text(encoding="utf-8")


def test_amounts_take_the_largest_term_and_sum_free_won():
    rec = {"amounts": [{"kind": "won", "won": 30000000}, {"kind": "term", "months": 36}, {"kind": "term", "months": 12}]}
    assert penalty.amounts(rec) == (36.0, 30000000)
    assert penalty.amounts({"amounts": []}) == (0.0, 0)


def test_severity_puts_fine_on_the_month_scale():
    assert penalty.severity(12, 10_000_000, 1_000_000) == 22


TITLES = {"L1.A5": "신고", "L1.A6": "표지(標識)의 표시", "L1.A7": "정의", "L2.A9": "변경 신고"}


def rec(*uids, status="decided"):
    return {"breach": {"status": status, "refs": [{"uid": u} for u in uids]}}


def test_duty_comes_from_the_cited_article_title():
    assert penalty.duty_of(rec("L1.A5.P1"), TITLES) == ("신고", ["L1.A5"])
    assert penalty.duty_of(rec("L2.A9.P2.I1", "L2.A9.P3"), TITLES) == ("변경신고", ["L2.A9"])


def test_wrong_items_of_the_independent_judge_have_no_duty():
    # catch-all 위반 with nothing resolvable, a definitions article, two different duties, an undecided breach
    assert penalty.duty_of({"breach": {"status": "decided", "refs": []}}, TITLES) is None
    assert penalty.duty_of(rec("L1.A7.P1"), TITLES) is None
    assert penalty.duty_of(rec("L1.A5.P1", "L2.A9.P1"), TITLES) is None
    assert penalty.duty_of(rec("L1.A5.P1", status="undecided"), TITLES) is None
    assert penalty.duty_of(rec("L9.A1.P1"), TITLES) is None


def test_incidental_words_of_the_condition_do_not_make_the_duty():
    # 표시한 표지, 민원사무처리과정, a 준용 clause: only the cited article counts
    r = {"condition": "제6조를 위반하여 표시한 표지를 사용한 자", **rec("L1.A6.P1")}
    assert penalty.duty_of(r, TITLES)[0] == "표지의표시"


def test_non_duty_titles_carry_a_reason():
    assert all(v.strip() for v in penalty.NON_DUTY.values())


def test_quartiles_ordered():
    q1, q3 = penalty.quartiles([1, 2, 3, 4, 5, 6, 7, 8])
    assert q1 < q3


def test_type_fence_flags_a_far_article_and_names_the_median_as_reference():
    sev = {f"A{i}": v for i, v in enumerate([20, 22, 24, 26, 28, 30, 32, 34, 36, 38] * 2)}
    sev["BIG"] = 5000.0
    lo, hi, ref = penalty.type_fence(sev)
    assert 5000.0 > hi and lo < 20 and hi < 200
    assert sev[ref] in (28, 30, 32)
    assert sev["A1"] >= lo and sev["A1"] <= hi


def test_ratio_band_edges_are_inside():
    assert not penalty.outside_band(500_000, 500_000, 2_000_000)
    assert penalty.outside_band(250_000, 500_000, 2_000_000)
    assert penalty.outside_band(2_777_778, 500_000, 2_000_000)


def test_band_follows_the_table_rows():
    rows = {r["role"]: float(r["won_per_month"]) for r in penalty.load_table()}
    assert rows["band_low"] < rows["main"] < rows["band_high"]
    assert penalty.outside_band(rows["band_high"] * 1.5, rows["band_low"], rows["band_high"])


def test_fence_is_at_least_a_factor_two_around_the_median():
    sev = {f"A{i}": 110.0 for i in range(20)}
    sev["B"] = 150.0
    lo, hi, ref = penalty.type_fence(sev)
    assert lo <= 55.0 and hi >= 219.9 and sev["B"] <= hi


def test_title_variants_of_one_duty_share_a_key():
    assert penalty.norm_title("비밀 누설의 금지") == penalty.norm_title("비밀누설금지 등") == "비밀누설금지"
    assert penalty.norm_title("비밀유지의무") == "비밀유지의무"
