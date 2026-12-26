# SPDX-License-Identifier: Apache-2.0
"""A blank cell where no amount is printed, and a row that has lost a label of the first column."""
from lawlean.annex import calc_run


def cell(r, c, amount, keys, column="1차", mark=None):
    value = {"type": "money", "value": amount + "0000", "unit": "원"} if amount else {"type": "not_printed"}
    out = {"r": r, "c": c, "rs": 1, "cs": 1, "role": "value", "literal": amount or "", "row_key": keys,
           "columns": [column], "value": value}
    if mark:
        out["context_missing"] = [mark]
    return out


def ask(cells, **q):
    record = {"id": "A", "title": "과태료의 부과기준", "tables": [{"cells": cells}]}
    return calc_run.safe_answer({"id": "t", "annex": "A", "unit": "원", **q}, record, None, True, {}, None)


BLANKS = [cell(1, 1, "6", ["가. 지연신고"]), cell(1, 2, "", ["가. 지연신고"], "2차"),
          cell(2, 1, "", ["나. 거짓신고"]), cell(2, 2, "9", ["나. 거짓신고"], "2차")]


def test_a_blank_cell_that_is_asked_for_is_refused_and_the_row_quoted():
    got = ask(BLANKS, row=["가."], column=["2차"])
    assert got["status"] == "refused"
    assert "the amount is not printed in this row: \"가. 지연신고\", whose other cells say \"6" in got["reason"]


def test_a_blank_cell_does_not_compete_with_the_amount_of_its_row():
    assert ask(BLANKS, row=["가."])["value"] == "60000"


def test_a_printed_amount_that_covers_the_column_asked_wins_over_the_blank():
    one = {**cell(1, 1, "6", ["가. 지연신고"]), "columns_covered": [["1차"], ["2차"]]}
    assert ask([one, cell(1, 2, "", ["가. 지연신고"], "2차")], row=["가."], column=["2차"])["value"] == "60000"


def test_the_amount_of_another_row_is_not_taken_for_a_blank_one():
    assert ask(BLANKS, column=["1차"])["status"] == "refused"


def test_a_lost_label_is_refused_where_another_row_has_the_key():
    cells = [cell(1, 1, "1", ["남성", "30세 미만"]), cell(2, 1, "2", ["30세 미만"], mark="parent_label")]
    got = ask(cells, row=["30세"])
    assert got["status"] == "refused"
    cells = [cell(1, 1, "2", ["남성", "30세 이상"]), cell(2, 1, "2", ["30세 미만"], mark="parent_label"),
             cell(3, 1, "2", ["여성", "30세 미만"])]
    got = ask(cells, row=["30세 미만"])
    assert got["status"] == "refused" and "above it: \"남성\"" in got["reason"]


def test_a_lost_label_is_given_with_a_doubt_where_the_key_is_alone():
    cells = [cell(1, 1, "1", ["남성", "30세 미만"]), cell(2, 1, "2", ["그 밖의 경우"], mark="parent_label")]
    got = ask(cells, row=["그 밖의"])
    assert got["value"] == "20000"
    assert any("has lost" in d and "남성" in d for d in got["doubts"])
