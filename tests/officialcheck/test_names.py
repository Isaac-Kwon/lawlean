# SPDX-License-Identifier: Apache-2.0
"""C1 official short names and C2 old titles on a tiny graph and cache."""
import json

import fixtures as fx
from run import analyse, rows

from lawlean.officialcheck import names


def test_aliases(tmp_path):
    graph, cache = fx.graph(tmp_path / "graph"), fx.names_cache(tmp_path / "cache")
    job, dest = analyse(names.aliases, tmp_path, graph, cache, sample=1)
    got = {(r["uid"], r["class"]) for r in rows(dest)}
    assert got == {("L000003.A1", "bare_alias_other_target"), ("L000003.A2", "alias_unresolved")}
    assert json.loads((dest / "aliases_official.json").read_text(encoding="utf-8")) == {"가나법": "가나다에 관한 법률"}
    assert rows(dest, "aliases.jsonl")[0]["candidates"] == 2 and len(rows(dest, "sample.jsonl")) == 1
    assert job.counts["candidates"] == 2


def test_renames(tmp_path):
    graph, cache = fx.graph(tmp_path / "graph"), fx.names_cache(tmp_path / "cache")
    job, dest = analyse(names.renames, tmp_path, graph, cache)
    assert [(r["uid"], r["class"], r["official_law"]) for r in rows(dest)] == \
        [("L000003.A3", "old_title_unresolved", "L000003")]
    history = rows(dest, "titles.jsonl")
    assert [h["old_title"] for h in history] == ["옛이름법"]           # the title of a later date is not an old one
    assert job.counts["class"]["historical_reference"] == 1


def test_snapshot_is_reused(tmp_path):
    graph, cache = fx.graph(tmp_path / "graph"), fx.names_cache(tmp_path / "cache")
    _, dest = analyse(names.aliases, tmp_path, graph, cache)
    fx.answer(cache, "lsAbrv/zz.json", {"LawSearch": {"law": fx.version("000003", "새이름법", "20210101", "새법")}})
    _, again = analyse(names.aliases, tmp_path / "second", graph, cache, snapshot=dest)
    assert len(rows(again, "aliases.jsonl")) == 1
