# SPDX-License-Identifier: Apache-2.0
"""N9: defined terms used outside the scope of their definition."""
import json

import pytest
from fx_nt import *  # noqa: F401,F403
from fx_nt import analyse, eworld, lines, put, rows_of, term, unit, world  # noqa: F401
from lawlean.official_terms.common import sample_by_class  # noqa: E402


def test_term_scope(world, isolated_config):
    rows, summary, dest = analyse(world, "scope")
    got = {(r["term"], r["class"], r["used_article"]) for r in rows}
    assert got == {("을을", "outside_division", "L000001.A4"), ("병병", "outside_article", "L000001.A3"),
                   ("정정", "before_definition", "L000001.A1")}
    c = summary["counts"]
    assert c["in_scope"] == 4 and c["family_definition_only"] == 1 and c["defined_in_other_family"] == 1
    assert c["links_law_not_in_pin"] == 1 and c["answers_without_links"] == 1 and c["terms_not_defined_in_pin"] == 1
    assert c["scope.division.outside"] == 1
    sample = rows_of(dest / "sample.jsonl")
    assert {r["class"] for r in sample} >= {"outside_division", "family_definition_only", "defined_in_other_family"}


def test_term_scope_laws_filter(world, isolated_config):
    rows, _, _ = analyse(world, "scope", "--laws", "시험법 시행령")
    assert rows == []


def test_sample_is_per_class_and_seeded():
    rows = [{"class": "a", "i": i} for i in range(50)] + [{"class": "b", "i": i} for i in range(5)]
    s = sample_by_class(rows, 30)
    assert sum(r["class"] == "a" for r in s) == 30 and sum(r["class"] == "b" for r in s) == 5
    assert s == sample_by_class(rows, 30)
