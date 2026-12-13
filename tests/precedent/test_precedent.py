# SPDX-License-Identifier: Apache-2.0
"""Quotes are verbatim, sources are official, Lean names exist, and courts outrank 유권해석."""
from __future__ import annotations

import json

import pytest

from lawlean.precedent import export, model

CASES = export.load_cases()


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_case_file(case):
    text = (export.CASES / f"{case['id']}.txt").read_text(encoding="utf-8")
    year, month, day = (int(x) for x in case["decided"].split("-"))
    assert text.startswith(f"[대법원 {year}. {month}. {day}. 선고 {case['case_no']} 판결]")
    assert case["source_url"].startswith("https://www.law.go.kr/")
    for quote in case["quotes"]:
        assert quote["text"] in text
    lean = (export.LEAN / "Precedent" / "Controller.lean").read_text(encoding="utf-8")
    for holding in case["holdings"]:
        for name in holding["lean"]:
            assert f"def {name} " in lean or f"theorem {name} " in lean


def test_export_has_lean():
    data = export.export()
    assert len(data["cases"]) == 3
    assert all(c["lean"].startswith("/-") for c in data["cases"])
    assert "A19" in data["statute"]["L011357.A19"]


def reading(rid, authority, answer, issued="2025-01-01", **kw):
    return model.Reading(rid, "q", answer, authority, issued, "u", rid, **kw)


def test_court_outranks_later_authoritative_interpretation():
    court = reading("J", model.Authority.LOWER_COURT, "no", "2020-01-01")
    agency = reading("Y", model.Authority.MOLEG, "yes", "2026-01-01")
    result = model.prevailing([agency, court])
    assert result.winner == court and result.outranked == (agency,)
    assert all(a.is_court == (a < model.Authority.MOLEG) for a in model.Authority)


def test_equal_rank_disagreement_is_left_open():
    pair = [reading("a", model.Authority.SUPREME, "yes"), reading("b", model.Authority.SUPREME, "no")]
    assert model.prevailing(pair).winner is None


def test_superseded_reading_is_ignored():
    old = reading("a", model.Authority.SUPREME, "yes", superseded_by="b")
    new = reading("b", model.Authority.SUPREME_EN_BANC, "no")
    assert model.prevailing([old, new]).winner == new


def test_excluded_factors_round_trip():
    r = reading("a", model.Authority.SUPREME, "yes", excluded_factors=("~여부와 관계없이",))
    d = r.to_dict()
    assert d["excluded_factors"] == ["~여부와 관계없이"]
    assert model.Reading.from_dict(json.loads(json.dumps(d, ensure_ascii=False))) == r


def test_old_data_without_excluded_factors_loads():
    old = reading("a", model.Authority.MOLEG, "yes").to_dict()
    assert "excluded_factors" not in old          # not written when empty: old data stays identical
    assert model.Reading.from_dict(old).excluded_factors == ()


@pytest.mark.parametrize("case", CASES, ids=[c["id"] for c in CASES])
def test_excluded_factors_in_case_files_are_quoted(case):
    text = (export.CASES / f"{case['id']}.txt").read_text(encoding="utf-8")
    for holding in case["holdings"]:
        for factor in holding.get("excluded_factors", []):
            assert factor["quote"] in text and factor["en"] and factor["ko"]
    assert any(h.get("excluded_factors") for h in case["holdings"])
