# SPDX-License-Identifier: Apache-2.0
"""C3: Korean-English parallel articles."""
import json

import pytest
from fx_nt import *  # noqa: F401,F403
from fx_nt import analyse, eworld, lines, put, rows_of, term, unit, world  # noqa: F401
from fx_nt import script  # noqa: E402,F401
from lawlean.cli import schema  # noqa: E402
from lawlean.official_terms import registry  # noqa: E402


def test_parallel(eworld, isolated_config):
    units = [unit("L000001.A1", "article", "목적", "가" * 200, {}), unit("L000001.A2", "article", "정의", "정의 ", {}),
             unit("L000001.A3", "article", "삭제", "삭제", {}, True), unit("L000001.A4", "article", "다른", "나" * 200, {}),
             unit("L000002.A1", "article", "목적", "가" * 20, {}), unit("L000002.A2", "article", "정의", "정정", {})]
    lines(eworld / "graph" / "units.jsonl", units)
    rows, summary, dest = analyse(eworld, "parallel")
    by = {r["uid"]: r["class"] for r in rows}
    assert by["L000001.A7"] == "english_only" and by["L000001.A4"] == "numbering_mismatch"
    c = summary["counts"]
    assert c["deleted_both"] == 0 or c["english_articles"] == 7
    assert c["headings"] == 1 and c["aligned"] >= 3 and 0 < c["alignment_rate"] <= 1 and c["laws_with_english"] == 2
    pairs = rows_of(dest / "pairs.jsonl")
    assert len(pairs) == 7 and pairs[0]["en_head"]
    gloss = rows_of(dest / "glossary.jsonl")
    assert any(g["korean"] == "목적" and g["english"] == "Purpose" and g["identifier_candidate"] == "purpose" for g in gloss)
    assert {r["class"] for r in rows_of(dest / "sample.jsonl")} >= {"aligned", "english_only"}


def test_missing_data(world, isolated_config):
    code = script("official_terms_parallel").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                                   "--dest", str(world / "out"), "--plain"])
    assert code == 2


def test_registered():
    assert {s.id for s in __import__("lawlean.platform.stages", fromlist=["STAGES"]).STAGES} >= set(registry.ITEMS)
    for _, (_, _, cmd, *_rest) in registry.ITEMS.items():
        assert schema.find("analysis", cmd)
    assert all(s in registry.SUMMARY_KO for s in ("analysis.official-term-scope",))
