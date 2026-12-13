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


def test_violation_type_is_the_latest_verb_stem():
    stems = ["제출", "신고", "보고"]
    assert penalty.violation_type("신고를 하지 아니하고 서류를 제출하지 아니한 자", stems) == "제출"
    assert penalty.violation_type("그 밖의 자", stems) == ""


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
