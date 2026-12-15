# SPDX-License-Identifier: Apache-2.0
"""D1 recall and D3 outside definitions on the tiny dictionary of fixtures.terms_cache."""
import fixtures as fx
from run import analyse, rows

from lawlean.officialcheck import definitions


def graph_with_terms(dest):
    g = fx.graph(dest)
    fx.lines(g / "terms.jsonl", [
        {"term": "시설", "law_uid": fx.ACT, "definition_text": "건물과 그 부속물을 말한다."},
        {"term": "기관", "law_uid": fx.OTHER, "definition_text": "국가기관을 말한다."},
        {"term": "우리만", "law_uid": fx.ACT, "definition_text": "우리만 정의."}])
    fx.lines(g / "units.jsonl", [fx.unit("L000003.A1", "협회는 기관의 시설을 말한다."), fx.unit("L000001.A1", "시설과 협회를 둔다.")])
    return g


def test_recall(tmp_path):
    graph, cache = graph_with_terms(tmp_path / "graph"), fx.terms_cache(tmp_path / "cache")
    job, dest = analyse(definitions.recall, tmp_path, graph, cache)
    got = {(r["term"], r["class"]) for r in rows(dest)}
    assert ("시설", "defined_elsewhere_in_ours") in got and ("협회", "missed") in got
    assert job.counts["matched"] >= 2 and job.counts["ours_only"] == 1 and 0 < job.counts["recall"] < 1
    _, dest = analyse(definitions.recall, tmp_path / "s", graph, cache, laws=["새이름법"], sample=1)
    assert {r["law_uid"] for r in rows(dest)} <= {fx.OTHER} and len(rows(dest, "sample.jsonl")) <= 1


def test_outside(tmp_path):
    graph, cache = graph_with_terms(tmp_path / "graph"), fx.terms_cache(tmp_path / "cache")
    job, dest = analyse(definitions.outside, tmp_path, graph, cache)
    by = {r["term"]: r for r in rows(dest)}
    # 협회: defined by the act family, used by the act (own) and by the other law (outside only)
    assert by["협회"]["laws_without"] == 1 and by["협회"]["laws_with_own_definition"] == 1
    assert "시설" not in by or by["시설"]["laws_without"] == 0          # both laws define it
    assert job.counts["pairs_outside_only"] == 1
    assert definitions.used_terms("개인정보처리자는 시설에서", {"개인정보처리자", "시설"}) == {"개인정보처리자", "시설"}
