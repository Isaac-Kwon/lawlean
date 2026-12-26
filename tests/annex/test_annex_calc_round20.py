# SPDX-License-Identifier: Apache-2.0
"""A row with no proven key, and a row that such rows follow."""
from lawlean.annex import calc_run


def cell(r, literal, keys, mark=None, value=True, column="과태료 금액"):
    out = {"r": r, "c": 1, "rs": 1, "cs": 1, "role": "value", "literal": literal, "row_key": keys,
           "columns": [column]}
    if value:
        out["value"] = {"type": "money", "value": literal.replace("만원", "0000"), "unit": "원"}
    if mark:
        out["context_missing"] = [mark]
    return out


RECORD = {"id": "A", "title": "과태료의 부과기준", "tables": [{"cells": [
    cell(1, "10만원", ["가. 신고하지 않은 경우"], "row_runs_on"),
    cell(2, "20만원", [], "row_key_above"),
    cell(3, "30만원", ["나. 거짓으로 신고한 경우"])]}]}


def ask(q):
    return calc_run.safe_answer({"id": "t", "annex": "A", "column": ["과태료"], "unit": "원", **q}, RECORD, None, True,
                                {}, None)


def test_a_row_that_keyless_rows_follow_is_not_answered_by_its_key():
    got = ask({"row": ["가."]})
    assert got["status"] == "refused"
    assert "\"10만원\"" in got["reason"] and "follow it: \"20만원\"" in got["reason"]


def test_a_row_with_no_proven_key_is_refused_and_the_key_above_named():
    record = {**RECORD, "tables": [{"cells": RECORD["tables"][0]["cells"][:2]}]}
    record["tables"][0]["cells"][0] = cell(1, "20만원", ["가. 신고하지 않은 경우"])
    got = calc_run.safe_answer({"id": "t", "annex": "A", "column": ["과태료"], "unit": "원"}, record, None, True, {},
                               None)
    assert got["status"] == "refused"
    assert "stands under \"가. 신고하지 않은 경우\"" in got["reason"] and "the row says \"20만원\"" in got["reason"]


def test_a_row_without_marks_is_answered():
    assert ask({"row": ["나."]})["value"] == "300000"


def test_a_cell_of_words_in_a_marked_row_is_refused_with_the_reason():
    record = {"id": "A", "title": "기준", "tables": [{"cells": [
        cell(1, "서면으로 통지", ["가. 통지"], "row_runs_on", value=False, column="방법"),
        cell(2, "전자문서 포함", [], "row_key_above", value=False, column="방법")]}]}
    got = calc_run.safe_answer({"id": "t", "annex": "A", "row": ["가."], "column": ["방법"], "unit": "action"}, record,
                               None, True, {}, None)
    assert got["status"] == "refused" and "may be only the first part" in got["reason"]
