# SPDX-License-Identifier: Apache-2.0
"""Periods of the rows of a table ("평가기간", "존속기한"), and the table an answer is taken from."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_annex_calc import cell, record, table  # noqa: E402
from lawlean.annex import calc_rules  # noqa: E402


def heads(n):
    return {"type": "quantity", "value": str(n), "unit": "명"}


def number(n):
    return {"type": "number", "value": str(n)}


def ask(rec, unit="명", row=("가.",), column=("정원",), **more):
    q = {"id": "q", "annex": rec["id"], "unit": unit, "row": list(row), "column": list(column), **more}
    return calc_rules.answer(q, rec)


def dated(*tables, title="평가대상 조직 및 정원"):
    return {**record(*tables), "title": title, "in_force": {"date": "2026-01-01", "source": "laws.jsonl"}}


def evaluated(said):
    """An organisation table: a head count and the period it is evaluated over."""
    t = {"section": "", "cells": [cell(1, 1, heads(5), ["가. 지원과"], ["정원"])]}
    if said is not None:
        end = cell(1, 2, None, ["가. 지원과"], ["평가기간"])
        end["literal"] = said
    else:                                                    # the column is there, this row states nothing in it
        end = cell(2, 2, None, ["나. 다른과"], ["평가기간"])
        end["literal"] = "2029년 1월 1일까지"
    t["cells"].append(end)
    return dated(t)


@pytest.mark.parametrize("day, status", [("2026-12-30", "value"), ("2026-12-31", "value"), ("2027-01-01", "refused")])
def test_an_evaluation_period_is_held_against_as_of(day, status):
    got = ask(evaluated("2026년 12월 31일까지"), as_of=day)
    assert got["status"] == status and got["valid_until"] == "2026-12-31"
    if status == "refused":
        assert "평가기간: 2026년 12월 31일까지" in got["reason"]


def test_without_as_of_the_period_is_said_first():
    got = ask(evaluated("2026년 12월 31일까지"))
    assert got["value"] == "5" and "holds only until 2026-12-31" in got["doubts"][0]


@pytest.mark.parametrize("said, words", [("2029년 3년 31일까지", "cannot be read as a date"), ("별도 통보 시까지", "cannot be read"),
                                         (None, "states nothing in it")])
def test_a_period_that_is_not_read_is_never_silent(said, words):
    got = ask(evaluated(said))
    assert got["status"] == "value" and words in got["doubts"][0]
    got = ask(evaluated(said), as_of="2026-12-01")
    assert got["status"] == "refused" and words in got["reason"]


def temporary():
    """A table of temporary posts: two units one under the other, each under its own 존속기한."""
    first, second = "1. 갑단(존속기한: 2026년 12월 31일)", "2. 을관(존속기한: 2027년 3월 31일)"
    cells = [cell(0, 0, None, [], [], "header"), cell(1, 1, number(4), ["주사"], []),
             cell(2, 0, None, [second], [first], "key"), cell(3, 1, number(1), ["서기관"], [])]
    cells[0]["literal"], cells[2]["literal"] = first, second
    return dated({"section": "갑부 공무원 한시정원표", "cells": cells, "header": [[first, ""]]}, title="갑부 공무원 한시정원표")


@pytest.mark.parametrize("row, until", [("주사", "2026-12-31"), ("서기관", "2027-03-31")])
def test_the_heading_over_the_row_gives_its_period(row, until):
    got = ask(temporary(), "num", [row], [])
    assert got["status"] == "value" and got["valid_until"] == until
    assert ask(temporary(), "num", [row], [], as_of=until)["status"] == "value"
    after = {"2026-12-31": "2027-01-01", "2027-03-31": "2027-04-01"}[until]
    got = ask(temporary(), "num", [row], [], as_of=after)
    assert got["status"] == "refused" and "존속기한" in got["reason"]


def test_a_table_of_temporary_posts_with_no_period_is_warned_of():
    t = table([(["주사"], "정원", heads(2))])
    got = ask(dated(t, title="갑부 공무원 한시정원표"), row=["주사"])
    assert got["value"] == "2" and any("no 존속기한 is read" in d for d in got["doubts"])


def brake(section, name, n):
    return table([(["23톤 미만"], name, heads(n))], section)


def test_one_value_in_two_tables_is_not_picked():
    two = record(brake("1. 굴착기", "정원", 10), brake("2. 기중기", "정원", 10))
    got = ask(two, row=["23톤"])
    assert got["status"] == "refused" and '"1. 굴착기" | "2. 기중기"' in got["reason"]
    got = ask(two, row=["23톤"], section=["기중기"])
    assert got["value"] == "10" and got["from_table"] == ["2. 기중기"]


def test_a_unit_in_brackets_does_not_pick_the_table():
    two = record(brake("1. 굴착기", "제동초속도(㎞/h)", 10), brake("4. 스크레이퍼", "제동초속도", 11))
    got = ask(two, row=["23톤"], column=["제동초속도(㎞/h)"])
    assert got["status"] == "refused" and "4. 스크레이퍼" in got["reason"]
    got = ask(two, row=["23톤"], column=["제동초속도(㎞/h)"], section=["굴착기"])
    assert got["value"] == "10" and got["from_table"] == ["1. 굴착기"]
    assert any("labels of the same kind" in d for d in got["doubts"])


def test_an_annex_of_one_table_names_none():
    assert "from_table" not in ask(record(brake("1. 굴착기", "정원", 10)), row=["23톤"])
