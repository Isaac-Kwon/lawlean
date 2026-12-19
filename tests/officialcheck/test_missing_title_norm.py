# SPDX-License-Identifier: Apache-2.0
"""Law records without `title_norm` (as a real laws table may hold) give the same results as records that have it."""
import json
import os

import fixtures as fx
from run import analyse, rows

from lawlean.officialcheck import annex, job as jobs, names, terms, triage


def strip(graph_dir):
    p = graph_dir / "laws.jsonl"
    recs = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x]
    for r in recs:
        r.pop("title_norm")
    fx.lines(p, recs)


def caches(tmp_path, bare):
    cache = fx.terms_cache(tmp_path / "cache")
    fx.everyday_cache(cache)
    graph = fx.graph(tmp_path / "graph")
    if bare:
        strip(graph)
    return graph, cache


def test_triage_and_terms_same_without_title_norm(tmp_path):
    for func, kw in ((terms.conflicts, {}), (terms.homonyms, {"laws": ["새이름법"]}), (triage.everyday_terms, {})):
        got = []
        for bare in (False, True):
            base = tmp_path / f"{func.__name__}{bare}"
            graph, cache = caches(base, bare)
            _, dest = analyse(func, base, graph, cache, **kw)
            got.append(rows(dest))
        assert got[0] == got[1] and got[0]
    got = []
    for bare in (False, True):
        base = tmp_path / f"uw{bare}"
        graph, cache = caches(base, bare)
        _, dest = analyse(triage.unknown_words, base, graph, cache, findings=str(fx.grounding(base / "g.jsonl")))
        got.append(rows(dest))
    assert got[0] == got[1] and got[0]


def test_laws_fill_title_norm(tmp_path):
    graph = fx.graph(tmp_path / "graph")
    strip(graph)
    with jobs.Job(tmp_path / "o", graph, tmp_path / "c", tmp_path / "d", settle=0) as job:
        laws = job.laws()
    assert laws["L000003"]["title_norm"] == "새이름법"
    raw = {u: {k: v for k, v in d.items() if k != "title_norm"} for u, d in laws.items()}
    assert annex.Targets(raw).titles["새이름법"] == "L000003"
    assert names.title_norm({"title": "가나 다 법"}) == "가나다법"


def test_write_jsonl_does_not_truncate_a_linked_input(tmp_path):
    src = tmp_path / "rows.jsonl"
    src.write_text('{"uid": "L1"}\n', encoding="utf-8")
    dst = tmp_path / "view" / "rows.jsonl"
    dst.parent.mkdir()
    os.link(src, dst)
    jobs.write_jsonl(dst, [{"per_law": 1}])
    assert src.read_text(encoding="utf-8") == '{"uid": "L1"}\n'
    assert json.loads(dst.read_text(encoding="utf-8")) == {"per_law": 1}
