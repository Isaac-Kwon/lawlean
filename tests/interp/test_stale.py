# SPDX-License-Identifier: Apache-2.0
import interp_fixtures as fx
from interp_run import analyse, rows

from lawlean.interp import stale


def test_article_key():
    assert stale.article_key("L011357.A28_8.P1") == ("28", "8") and stale.article_key("L011357.A15") == ("15", "0")
    assert stale.article_key("L011357") is None


def test_stale_classes(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, dest = analyse("stale", tmp_path, g, c)
    by = {(r["interpretation"], r["uid"]): r for r in rows(dest)}
    assert by["expc:1001", "L011357.A15.P1.I3"]["class"] == "article_changed" and by["expc:1001", "L011357.A15.P1.I3"]["changed_on"] == "20230915"
    assert by["expc:1002", "L011357.A15"]["class"] == "article_changed"
    assert by["expc:1002", "L011357.A17"]["class"] == "law_rewritten" and by["expc:1002", "L011357.A17"]["rewritten"] == "20200204"
    assert by["expc:1003", "L001234.A81"]["class"] == "law_amended" and by["expc:1003", "L001234.A81"]["amendments"] == 1
    assert by["expc:1005", "L011357.A20"]["class"] == "unit_deleted"
    assert not any(k[0] in ("expc:1004", "mohwCgmExpc:2001") for k in by)         # nothing took effect after them
    files = rows(dest, "bodies_read.jsonl")
    assert [f["path"] for f in files] == ["eflaw/12-20230915.json"] and len(files[0]["sha256"]) == 64
    assert job.counts["bodies_missing"] >= 1                                      # the 2020 rewrite has no body in the cache


def test_stale_min_amendments(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, dest = analyse("stale", tmp_path, g, c, min_amendments=2)
    assert not any(r["class"] == "law_amended" for r in rows(dest))
