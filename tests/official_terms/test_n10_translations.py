# SPDX-License-Identifier: Apache-2.0
"""N10: English renderings of the same legal term."""
import json

import pytest
from fx_nt import *  # noqa: F401,F403
from fx_nt import analyse, eworld, lines, put, rows_of, term, unit, world  # noqa: F401
from lawlean.official_terms import translations  # noqa: E402


def test_translations(eworld, isolated_config):
    t = [term("L000001", "알파", "L000001.A2", "law", item=1), term("L000001", "베타", "L000001.A2", "law", item=2),
         term("L000001", "감마", "L000001.A2", "law", item=1),
         term("L000002", "알파", "L000002.A2", "law", item=1), term("L000002", "베타", "L000002.A2", "law", item=2)]
    t[2]["defined_in"] = "L000001.A2.P2.I1"
    lines(eworld / "graph" / "terms.jsonl", t)
    put(eworld / "cache" / "lstrm" / "1.json", {"LsTrmService": {"법령용어코드": "011402", "법령용어명_한글": "알파", "법령용어정의": "x"}})
    rows, summary, _ = analyse(eworld, "translations")
    by = {r["term"]: r for r in rows}
    assert by["알파"]["class"] == "number_only" and by["알파"]["n_variants"] == 2
    assert by["베타"]["class"] == "consistent" and by["알파"]["in_lstrm"] is True and by["베타"]["in_lstrm"] is False
    assert summary["counts"]["paired"] == 5 and summary["counts"]["single"] == 1


def test_english_definition_parser():
    got = translations.english_defs('Article 2 (Definitions)(1) The terms used: 1. The term "child" means a; 2-2. The term "x y" means b.(2) 1. "Zed" means z.')
    assert got == [(1, "1", "child"), (1, "2_2", "x y"), (2, "1", "Zed")]


def test_english_definition_parser():
    got = translations.english_defs('Article 2 (Definitions)(1) The terms used: 1. The term "child" means a; 2-2. The term "x y" means b.(2) 1. "Zed" means z.')
    assert got == [(1, "1", "child"), (1, "2_2", "x y"), (2, "1", "Zed")]
