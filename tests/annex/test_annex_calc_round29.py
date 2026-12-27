# SPDX-License-Identifier: Apache-2.0
"""Periods of validity, amounts in a foreign currency, a section title that is a picture, a unit taken over."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_annex_calc import FINES, cell, record, table, won  # noqa: E402
from lawlean.annex import calc_rules  # noqa: E402


def ask(rec, unit="원", row=("가.",), column=("2차",), **more):
    q = {"id": "q", "annex": rec["id"], "unit": unit, "row": list(row), "column": list(column), **more}
    return calc_rules.answer(q, rec, None, False)


def headed(*blocks, section="", title="과태료의 부과기준", since="1990-01-01"):
    return {**record(table(FINES, section)), "title": title, "in_force": {"date": since, "source": "laws.jsonl"},
            "other_text": [{"block": i, "text": t} for i, t in enumerate(blocks)]}


def test_a_period_over_the_annex():
    rec = headed("■ 직제 [별표 1] <개정 2026. 2. 19.> [적용일자: 2026년 4월 29일까지]")
    got = ask(rec)
    assert (got["status"], got["value"], got["valid_until"]) == ("value", "2000000", "2026-04-29")
    assert got["doubts"][0].startswith("holds only until 2026-04-29")
    got = ask(rec, as_of="2026-04-29")
    assert got["status"] == "value" and not any("holds only" in d for d in got["doubts"])
    got = ask(rec, as_of="2026-04-30")
    assert (got["status"], got["value"], got["valid_until"]) == ("refused", None, "2026-04-29")
    assert "holds only until 2026-04-29" in got["reason"]


def test_a_period_from_to():
    rec = headed("[적용일자: 2026년 3월 31일부터 2026년 4월 22일까지]")
    got = ask(rec)
    assert (got["valid_from"], got["valid_until"]) == ("2026-03-31", "2026-04-22")
    assert ask(rec, as_of="2026-03-30")["status"] == "refused"
    assert ask(rec, as_of="2026-04-01")["status"] == "value"
    rec = headed(title="2026년 1월 1일부터 3월 31일까지 관세율을 인하하여 적용하는 물품")
    got = ask(rec)
    assert (got["valid_from"], got["valid_until"]) == ("2026-01-01", "2026-03-31")


def test_the_heading_of_a_table_and_a_column_label():
    got = ask(headed(section="2019년 12월 31일까지 적용되는 기준"), as_of="2026-12-27")
    assert got["status"] == "refused" and got["valid_until"] == "2019-12-31"
    rec = record(table([(["가."], "2030년 1월 1일부터 적용", won(5))]))
    got = ask(rec, column=("2030년",))
    assert got["value"] == "5" and got["valid_from"] == "2030-01-01"


@pytest.mark.parametrize("head", [
    "[시행일: 2027. 4. 1.] 제2호러목",
    "[대통령령 제31328호(2020. 12. 29.) 별표 1 제2호거목의 개정규정은 같은 법 부칙 제2조의 규정에 의하여 2023년 12월 31일까지 유효함]"])
def test_a_period_over_a_part_that_is_not_identified(head):
    rec = headed(head)
    got = ask(rec)
    assert got["status"] == "value" and "part of the annex" in got["doubts"][0]
    assert "valid_from" not in got and "valid_until" not in got
    got = ask(rec, as_of="2026-12-27")
    assert got["status"] == "refused" and "which rows" in got["reason"]


def test_a_date_about_the_case_is_no_period():
    rec = headed(section="2017년 1월 1일 이후 출고되거나 수입된 빈용기에 적용되는 기준")
    got = ask(rec, as_of="1990-01-02")
    assert got["status"] == "value" and "valid_from" not in got


def test_as_of_is_a_date():
    assert "YYYY-MM-DD" in ask(headed(), as_of="2026. 4. 1.")["reason"]


def money(value, currency=None, unit="달러"):
    return {"type": "foreign_money", "value": value, "unit": unit, **({"currency": currency} if currency else {})}


@pytest.mark.parametrize("currency, unit, value, reason", [
    ("USD", "달러", "5960", ""), ("USD", "USD", "5960", ""),
    ("SGD", "달러", None, "in SGD, not 달러"), (None, "달러", None, "not established"),
    ("USD", "원", None, "in USD, not 원"), ("JPY", "달러", None, "in JPY, not 달러")])
def test_a_foreign_currency(currency, unit, value, reason):
    got = ask(record(table([(["가."], "2차", money("5960", currency))])), unit=unit)
    assert got["value"] == value and reason in (got["reason"] or "")
    if value:
        assert got["unit"] == "USD"


def test_no_rule_and_no_computation_on_a_foreign_amount():
    rec = record(table([(["가."], "2차", money("5960", "USD"))]))
    for more in ({"facts": {"reduce": True}}, {"compute": ["*", "a", 2]}, {"b": {"row": ["가."]}}):
        got = ask(rec, unit="달러", **more)
        assert got["status"] == "refused" and "looked up only" in got["reason"]


def pictured(*others):
    first = table([(["가. 재질"], "2차", won(1))], "⟦picture⟧")
    first["cells"][0]["context_missing"] = ["section_title"]
    return record(first, *others)


def test_a_title_that_is_a_picture():
    assert ask(pictured())["status"] == "value"
    assert ask(pictured(table([(["다."], "규격", won(3))])))["status"] == "value"
    got = ask(pictured(table([(["나. 재질"], "2차", won(2))])), row=("가.",))
    assert got["status"] == "refused" and "which section" in got["reason"]


@pytest.mark.parametrize("source, said", [("title", True), ("caption", True), ("caption_uniform", True),
                                          ("row", True), ("header", False), ("column", False)])
def test_a_unit_taken_over(source, said):
    v = {**won(5), "unit_from": {"source": source, "text": "단위: 원"}}
    got = ask(record({"section": "", "cells": [cell(0, 1, v, ["가."], ["2차"])]}))
    assert got["value"] == "5" and any("taken over" in d and "단위: 원" in d for d in got["doubts"]) == said


def test_as_of_before_the_text():
    rec = headed(since="2026-10-02")
    got = ask(rec, as_of="2026-10-01")
    assert got["status"] == "refused" and "2026-10-02" in got["reason"] and "2026-10-01" in got["reason"]
    got = ask(rec, as_of="2026-10-02")
    assert (got["status"], got["in_force_from"], got["in_force_source"]) == ("value", "2026-10-02", "laws.jsonl")
    assert not any("not yet in force" in d for d in ask(rec)["doubts"])


@pytest.mark.parametrize("head", ["[별표 1] <개정 2019. 1. 1., 2026. 4. 21.>", "[별표 1] <신설 2026. 4. 21.>",
                                  "삭제 <2026. 4. 21.>"])
def test_as_of_before_an_amendment_of_the_annex(head):
    rec = headed(head)
    got = ask(rec, as_of="2026-04-20")
    assert got["status"] == "refused" and "2026-04-21" in got["reason"]
    assert ask(rec, as_of="2026-04-21")["status"] == "value"


def test_a_text_not_yet_in_force():
    got = ask(headed(since="2027-01-01"))
    assert got["status"] == "value" and got["doubts"][0].startswith("the text is not yet in force on 2026-12-09")


def test_as_of_where_the_date_of_the_text_is_not_known():
    rec = {**headed(), "in_force": None}
    assert "cannot be checked" in ask(rec, as_of="2026-12-27")["reason"]
    assert ask(rec)["status"] == "value"


def test_the_date_of_the_instrument_is_put_on_its_records(tmp_path):
    from lawlean.annex.calc_run import in_force
    (tmp_path / "laws.jsonl").write_text(
        '{"uid": "L000001", "mst": 5, "effective": "2027-01-01", "file": "kr/a.md"}\n', encoding="utf-8")
    tables = {"a": {"law_uid": "L000001", "mst": "5"}, "b": {"law_uid": "L000001", "mst": "4"}}
    in_force(tables, tmp_path)
    assert tables["a"]["in_force"]["date"] == "2027-01-01" and "in_force" not in tables["b"]
