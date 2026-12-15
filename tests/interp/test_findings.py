# SPDX-License-Identifier: Apache-2.0
import json

import interp_fixtures as fx
import pytest
from interp_run import analyse, rows


def findings_file(tmp_path):
    f = tmp_path / "check" / "defects.jsonl"
    fx.lines(f, [{"id": "F-1", "code": "N4", "at": "L011357.A15.P1.I3", "law": "L011357", "info": "x"},
                 {"id": "F-2", "code": "N4", "at": "L011357.A15.P1", "law": "L011357", "info": "y"},
                 {"id": "F-3", "code": "X3", "at": "L011357.A18.P5", "law": "L011357", "info": "z"},
                 {"id": "F-4", "code": "X3", "at": "L011357.A64_2", "law": "L011357", "info": "w"},
                 {"id": "F-5", "code": "R1", "at": "L011357", "law": "L011357", "info": "law level"},
                 {"id": "F-6", "code": "R2", "at": "L005678.A2", "law": "L005678", "info": "other law"}])
    return f


def test_findings_on_interpreted_provisions(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, dest = analyse("findings", tmp_path, g, c, findings=[str(findings_file(tmp_path))], threshold=2)
    by = {r["id"]: r for r in rows(dest)}
    assert by["F-1"]["class"] == "on_cited_unit" and by["F-1"]["count"] == 1
    assert by["F-2"]["class"] == "on_cited_unit" and by["F-2"]["contested"] is True      # article 15 has two
    assert "F-3" not in by and "F-4" not in by and "F-5" not in by                        # nothing cites them
    assert by["F-6"]["article_count"] == 2
    codes = {r["code"]: r for r in rows(dest, "by_code.jsonl")}
    assert codes["N4"]["findings"] == 2 and codes["N4"]["on_cited"] == 2 and codes["X3"]["on_cited"] == 0
    assert "interpretation" in by["F-1"]["latest"] or by["F-1"]["latest"].startswith("expc:")


def test_findings_reuse_an_index_run(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, idx = analyse("index", tmp_path / "a", g, c)
    job, dest = analyse("findings", tmp_path / "b", g, c, findings=[str(findings_file(tmp_path))], index=str(idx))
    assert {r["id"] for r in rows(dest)} == {"F-1", "F-2", "F-6"}
    assert json.loads((dest / "summary.json").read_text(encoding="utf-8"))["counts"]["on_cited"] == 3


def test_findings_need_a_source(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    with pytest.raises(SystemExit):
        analyse("findings", tmp_path, g, c)


def test_findings_default_to_current_runs(tmp_path):
    from lawlean.interp.findings import current_runs
    runs = tmp_path / "out" / "runs"
    runs.mkdir(parents=True)
    cur = tmp_path / "out" / "current"
    cur.mkdir()
    (cur / "17_check.txt").write_text("20261215-000000-17_check-aaaa\n", encoding="utf-8")
    (cur / "official_annex_refs.txt").write_text("20261215-000001-official_annex_refs-bbbb", encoding="utf-8")
    assert current_runs(runs) == ["20261215-000000-17_check-aaaa", "20261215-000001-official_annex_refs-bbbb"]
    assert current_runs(None) == []
