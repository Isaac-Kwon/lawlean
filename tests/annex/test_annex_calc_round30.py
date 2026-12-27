# SPDX-License-Identifier: Apache-2.0
"""Note marks of a figure, and a passage held against `as_of`."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from test_annex_calc import cell, record, table, won  # noqa: E402
from lawlean.annex import calc_run  # noqa: E402


def ask(rec, unit="원", **more):
    return calc_run.safe_answer({"id": "q", "annex": rec["id"], "unit": unit, "row": ["가."], "column": ["2차"],
                                 **more}, rec, None, False, {}, None)


def dated(t, since="2026-10-02"):
    return {**record(t), "in_force": {"date": since, "source": "laws.jsonl"}}


def test_a_figure_with_a_note_mark_is_given_with_a_doubt():
    t = table([(["가."], "2차", won(1900))])
    t["cells"][0].update(literal="1,9001", footnotes=["1"])
    got = ask(record(t))
    assert got["value"] == "1900" and any("mark of note 1" in d for d in got["doubts"])


def test_a_figure_whose_mark_is_not_cut_is_no_passage():
    t = {"section": "", "cells": [cell(0, 1, None, ["가."], ["2차"])]}
    t["cells"][0].update(literal="504")
    assert ask(record(t))["status"] == "passage"
    t["cells"][0]["context_missing"] = ["footnote"]
    got = ask(record(t))
    assert got["status"] == "refused" and not got.get("passages")
    assert "504" not in got["reason"] and "mark of a note" in got["reason"]


def test_a_passage_is_held_against_as_of():
    t = {"section": "2019년 12월 31일까지 적용되는 기준", "cells": [cell(0, 1, None, ["가."], ["2차"])]}
    t["cells"][0].update(literal="별도 협의")
    assert ask(dated(t))["status"] == "passage"
    for day in ("2026-10-01", "2026-12-27"):
        got = ask(dated(t), as_of=day)
        assert got["status"] == "refused" and "passages" not in got and day in got["reason"]
