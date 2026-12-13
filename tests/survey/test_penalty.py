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
