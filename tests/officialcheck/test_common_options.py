# SPDX-License-Identifier: Apache-2.0
"""The common options of LAWGO_ANALYSES section 6 on the LG3 items: --laws narrows the rows, --sample writes sample.jsonl."""
import pytest

import fixtures as fx
from run import analyse, rows

from lawlean.officialcheck import annex, names, terms


def test_laws_and_sample_of_the_names_items(tmp_path):
    graph, cache = fx.graph(tmp_path / "graph"), fx.names_cache(tmp_path / "cache")
    _, dest = analyse(names.aliases, tmp_path / "a", graph, cache, laws=["가나다에 관한 법률"], sample=5)
    assert rows(dest) == [] and rows(dest, "sample.jsonl") == []
    _, dest = analyse(names.renames, tmp_path / "b", graph, cache, laws=["L000003"], sample=1)
    assert len(rows(dest)) == 1 and len(rows(dest, "sample.jsonl")) == 1
    _, dest = analyse(names.renames, tmp_path / "c", graph, cache, laws=["가나다에 관한 법률"])
    assert rows(dest) == []
    with pytest.raises(SystemExit):
        analyse(names.renames, tmp_path / "d", graph, cache, laws=["없는법"])


def test_laws_and_sample_of_the_term_items(tmp_path):
    graph, cache = fx.graph(tmp_path / "graph"), fx.terms_cache(tmp_path / "cache")
    _, dest = analyse(terms.conflicts, tmp_path / "a", graph, cache, laws=["새이름법"], sample=1)
    assert [r["term"] for r in rows(dest)] == ["시설"] and len(rows(dest, "sample.jsonl")) == 1
    _, dest = analyse(terms.conflicts, tmp_path / "b", graph, cache, laws=["L000001"])
    assert sorted(r["term"] for r in rows(dest)) == ["시설", "협회"]
    _, dest = analyse(terms.homonyms, tmp_path / "c", graph, cache, sample=3)
    assert len(rows(dest, "sample.jsonl")) == len(rows(dest))


def test_laws_and_sample_of_annex_refs(tmp_path):
    graph, cache, data = tmp_path / "graph", tmp_path / "cache", tmp_path / "data"
    fx.annex_workspace(graph, cache, data)
    _, dest = analyse(annex.annex_refs, tmp_path / "a", graph, cache, data=data, laws=["L000002"], sample=2)
    assert {r["uid"] for r in rows(dest)} == {"L000002.A1"} and len(rows(dest, "sample.jsonl")) == 1
    # an ordinance or rule uid selects that document of its corpus
    _, dest = analyse(annex.annex_refs, tmp_path / "b", graph, cache, data=data, laws=["O9"])
    assert {r["uid"] for r in rows(dest)} == {"O9.A1"}
    _, dest = analyse(annex.annex_refs, tmp_path / "c", graph, cache, data=data, laws=["L000002", "O9"])
    assert {r["uid"] for r in rows(dest)} == {"L000002.A1", "O9.A1"}
