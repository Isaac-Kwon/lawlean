# SPDX-License-Identifier: Apache-2.0
"""D5 triage of ungrounded words and D6 everyday terms on the tiny dictionaries of the fixtures."""
import pytest

import fixtures as fx
from run import analyse, rows

from lawlean.officialcheck import triage


def caches(tmp_path):
    cache = fx.terms_cache(tmp_path / "cache")
    fx.everyday_cache(cache)
    return fx.graph(tmp_path / "graph"), cache


def test_unknown_words(tmp_path):
    graph, cache = caches(tmp_path)
    found = fx.grounding(tmp_path / "run" / "grounding.jsonl")
    job, dest = analyse(triage.unknown_words, tmp_path, graph, cache, findings=found.parent)
    by = {r["term"]: r for r in rows(dest)}
    assert by["시설"]["class"] == "official_term" and by["시설"]["findings"] == 2 and by["시설"]["findings_in_defining_family"] == 2
    assert by["협회"]["class"] == "official_and_everyday" and by["가게"]["class"] == "everyday_term"
    assert by["외계어"]["class"] == "neither" and by["기관"]["class"] == "official_term" and by["기관"]["findings_in_defining_family"] == 1
    assert "사업자" not in by and job.counts["findings"] == 6          # rejected answers and elsewhere_in_law are left out
    _, dest = analyse(triage.unknown_words, tmp_path / "s", graph, cache, findings=found, laws=["새이름법"], sample=1)
    assert {r["term"] for r in rows(dest)} == {"기관"} and len(rows(dest, "sample.jsonl")) == 1


def test_unknown_words_needs_findings(tmp_path):
    graph, cache = caches(tmp_path)
    with pytest.raises(SystemExit):
        analyse(triage.unknown_words, tmp_path, graph, cache)
    with pytest.raises(SystemExit):
        analyse(triage.unknown_words, tmp_path / "x", graph, cache, findings=tmp_path / "nothing")


def test_everyday_terms(tmp_path):
    graph, cache = caches(tmp_path)
    job, dest = analyse(triage.everyday_terms, tmp_path, graph, cache, sample=2)
    by = {r["term"]: r for r in rows(dest)}
    assert by["가게"]["class"] == "mapped" and by["가게"]["n_links"] == 2 and by["가게"]["undefined_links"] == 1
    assert by["쓰레기"]["class"] == "no_link" and by["협회"]["class"] == "not_collected"
    assert job.counts["pairs"] == 2 and len(rows(dest, "sample.jsonl")) == 2
    _, dest = analyse(triage.everyday_terms, tmp_path / "l", graph, cache, laws=["가나다에 관한 법률"])
    assert [r["term"] for r in rows(dest)] == ["가게"] and rows(dest, "pairs.jsonl")[0]["legal_term"] == "시설"
