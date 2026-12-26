# SPDX-License-Identifier: Apache-2.0
"""No key of a query is passed over in silence: an unknown one refuses, an ignored one is listed."""
from __future__ import annotations

import pytest

from lawlean.annex import calc_rules
from test_annex_calc import FINES, record, table

BASE = {"id": "q", "annex": "L000001.T0", "unit": "원", "row": ["가."], "column": ["1차"]}


def ask(**more):
    return calc_rules.answer({**BASE, **more}, record(table(FINES)), None, False)


def unused(got):
    return {x["fact"] for x in got.get("unused_facts") or []}


@pytest.mark.parametrize("more, named", [
    ({"rows": ["나."]}, "rows"),
    ({"i": {"row": ["나."]}}, "i"),
    ({"_case": "x"}, "_case"),
    ({"b": {"row": ["나."], "compute": "a"}}, "compute"),
    ({"b": {"row": ["나."]}, "c": {"facts": {}}}, "facts"),
    ({"facts": {"reduces": True}}, "reduces"),
    ({"facts": {"offence": {"count": 1, "priors": [], "since": 1}}}, "since"),
    ({"facts": {"offence": {"count": 2, "priors": [{"years_ago": 1, "action": "x"}]}}}, "action"),
    ({"num": {"average": [1], "원": 1}, "compute": {"given": 1, "units": "원"}}, "units"),
    ({"compute": ["add", "a", {"quote": "가나다", "value": 1, "unit": "원"}]}, "unit"),
    ({"row": [{"word": "가."}]}, "word"),
    ({"column": ["1차"], "of": {"amount": 1}}, "amount"),
])
def test_an_unknown_key_refuses_and_is_named(more, named):
    got = ask(**more)
    assert got["status"] == "refused" and named in got["reason"], got["reason"]


def test_further_lookups_by_name_are_read():
    listed = ask(b=[{"row": ["가."], "column": ["2차"]}, {"row": ["가."]}], compute=["add", "a", "b", "c"])
    named = ask(b={"row": ["가."], "column": ["2차"]}, c={"row": ["가."]}, compute=["add", "a", "b", "c"])
    assert (named["status"], named["value"]) == ("value", "4000000") == (listed["status"], listed["value"])


@pytest.mark.parametrize("more", [{"c": {"row": ["가."]}}, {"b": {}, "d": {}}, {"b": [{}], "c": {}},
                                  {"b": {"annex": "L000002.T0"}}])
def test_lookups_that_do_not_line_up_refuse(more):
    assert ask(**more)["status"] == "refused"


@pytest.mark.parametrize("more, name", [
    ({"of": "3"}, "of"),
    ({"share": "갑"}, "share"),
    ({"year": 2026}, "year"),
    ({"num": {"㎡": 10}}, "num.㎡"),
    ({"facts": {"combine": "heaviest"}}, "combine"),
    ({"facts": {"ceiling": "9000000"}}, "ceiling"),
    ({"facts": {"round": True}}, "round"),
])
def test_a_known_key_that_is_not_read_is_listed(more, name):
    got = ask(**more)
    assert got["status"] == "refused" or name in unused(got), got
    if got["status"] != "refused":
        assert got["value"] == "1000000"


def test_a_row_condition_denied_as_written_refuses():
    rows = [(["망고(신선한 것으로 한정한다)"], "세율", {"type": "money", "value": "5", "unit": "원"})]
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "row": ["망고"], "column": ["세율"]}
    assert calc_rules.answer(q, record(table(rows)))["status"] == "conditional"
    for word in ("신선한 것", "신선한 것으로 한정한다"):
        got = calc_rules.answer({**q, "facts": {"not_holds": [word]}}, record(table(rows)))
        assert got["status"] == "refused" and "does not cover" in got["reason"], got
