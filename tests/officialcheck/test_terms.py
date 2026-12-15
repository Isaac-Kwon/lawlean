# SPDX-License-Identifier: Apache-2.0
"""D2 term conflicts on a tiny dictionary."""
import fixtures as fx
from run import analyse, rows

from lawlean.officialcheck import terms


def test_conflicts(tmp_path):
    graph, cache = fx.graph(tmp_path / "graph"), fx.terms_cache(tmp_path / "cache")
    job, dest = analyse(terms.conflicts, tmp_path, graph, cache)
    got = {r["term"]: r["class"] for r in rows(dest, "terms.jsonl")}
    assert got == {"시설": "differs_across_families", "기관": "same_definition",
                   "사업자": "other_definitions_only_borrow", "협회": "differs_within_family"}
    assert sorted(r["term"] for r in rows(dest)) == ["시설", "협회"]
    first = rows(dest, "definitions.jsonl")
    assert all("개정" not in d["definition"] for d in first)
    assert job.counts["candidates"] == 2 and job.defs_counts["entries_of_other_dictionaries"] == 1
