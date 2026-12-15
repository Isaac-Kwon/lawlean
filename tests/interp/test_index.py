# SPDX-License-Identifier: Apache-2.0
import interp_fixtures as fx
from interp_run import analyse, rows

from lawlean.interp.graph import Graph
from lawlean.interp.job import IJob


def test_index_counts_interpretations_per_unit(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, dest = analyse("index", tmp_path, g, c, threshold=2)
    by = {r["uid"]: r for r in rows(dest)}
    # 1001 cites the item, 1002 cites the article: the article counts both, the item only itself
    assert by["L011357.A15"]["count"] == 2 and by["L011357.A15.P1.I3"]["count"] == 1
    assert by["L011357.A15"]["class"] == "contested" and by["L011357.A15.P1.I3"]["class"] == "few"
    assert by["L011357.A15.P1"]["count"] == 1 and by["L011357.A15.P1"]["direct"] == 0
    # "같은 법 제17조" reads the law before it
    assert by["L011357.A17"]["count"] == 1
    # the related-law field of a ministry, with and without 「」
    assert by["L005678.A2"]["count"] == 2 and by["L001234.A90"]["count"] >= 2
    assert not any(r["uid"].startswith("L011357.A99") for r in rows(dest))


def test_index_old_title_missing_unit_and_unresolved_names(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, dest = analyse("index", tmp_path, g, c)
    cites = rows(dest, "cites.jsonl")
    old = [x for x in cites if x["serial"] == "1006"]
    assert old and old[0]["old_name"] and old[0]["law_uid"] == fx.PIPA and old[0]["missing"]
    deleted = [x for x in cites if x["serial"] == "1005"]
    assert deleted and deleted[0]["deleted"]
    unresolved = {r["name"] for r in rows(dest, "unresolved_names.jsonl")}
    assert "산업재해보상보험법" in unresolved and "청소년보호법" in unresolved
    assert job.counts["interpretations"] == 10 and job.counts["unresolved_names"] >= 2


def test_index_laws_filter_and_sample(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, dest = analyse("index", tmp_path, g, c, laws=["근로기준법"], sample=1)
    assert {r["law_uid"] for r in rows(dest)} == {fx.LABOR}
    assert len(rows(dest, "sample.jsonl")) == 1


def test_extraction_of_the_related_field(tmp_path):
    g = fx.graph(tmp_path / "g")
    with IJob(tmp_path / "o", g, tmp_path / "c", tmp_path / "d", settle=0) as job:
        graph = Graph(job)
    got = graph.related("식품위생법  제1조(목적) / 청소년보호법 제24조제2항 / 기타 / 「근로기준법」 제81조")
    assert [c["uid"] for c in got] == ["L005678.A1", "L001234.A81"]
    assert [c["uid"] for c in graph.related("개인정보 보호법")] == ["L011357"]
