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
    r17 = by["expc:1002", "L011357.A17"]                                          # weak signal only: no stale flag
    assert r17["class"] == "weak_signal" and r17["stale"] is False and r17["weak"] == "law_rewritten,law_amended" and r17["rewritten"] == "20200204"
    r81 = by["expc:1003", "L001234.A81"]
    assert r81["class"] == "weak_signal" and r81["weak"] == "law_amended" and r81["amendments"] == 1 and not r81["stale"]
    assert by["expc:1001", "L011357.A15.P1.I3"]["stale"] is True
    assert by["expc:1005", "L011357.A20"]["class"] == "unit_deleted"
    assert not any(k[0] in ("expc:1004", "mohwCgmExpc:2001") for k in by)         # nothing took effect after them
    files = rows(dest, "bodies_read.jsonl")
    assert [f["path"] for f in files] == ["eflaw/12-20230915.json"] and len(files[0]["sha256"]) == 64
    assert job.counts["bodies_missing"] >= 1                                      # the 2020 rewrite has no body in the cache


def test_stale_min_amendments(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, dest = analyse("stale", tmp_path, g, c, min_amendments=2)
    assert not any("law_amended" in r["weak"] for r in rows(dest) if r["uid"].startswith(fx.LABOR))


def test_stale_share_counts_interpretations_once(tmp_path):
    """One interpretation citing two stale units of the same law is one stale interpretation: share <= 1."""
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    fx.expc(c, "1010", "「개인정보 보호법」 제20조 및 제15조제1항제3호", "삭제와 변경", "20120601")
    job, dest = analyse("stale", tmp_path, g, c)
    laws = {r["uid"]: r for r in rows(dest, "by_law.jsonl")}
    pipa = laws[fx.PIPA]
    assert 0 <= pipa["share"] <= 1 and pipa["stale_interpretations"] <= pipa["interpretations"]
    assert pipa["stale"] > pipa["stale_interpretations"]


def test_stale_old_title_unit_missing_is_weak(tmp_path):
    """A law name that is only an old title of a renamed law must not give unit_missing (the cited unit may belong to another law)."""
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    fx.lines(g / "laws.jsonl", [*[__import__("json").loads(x) for x in (g / "laws.jsonl").read_text(encoding="utf-8").splitlines()],
                                {**fx.law("L000058", "해사안전기본법"), "ministries": ["해양수산부"]}])
    fx.lines(g / "units.jsonl", [*[__import__("json").loads(x) for x in (g / "units.jsonl").read_text(encoding="utf-8").splitlines()],
                                 {**fx.unit("L000058.A2", "제2조(정의)"), "kind": "article"}])
    fx.answer(c, "eflawList/ship.json", {"LawSearch": {"law": [
        fx.version("000058", "해사안전법", "20100101", "제정", serial="40"), fx.version("000058", "해사안전기본법", "20250101", serial="41")]}})
    fx.ministry(c, "mofCgmExpc", "2287825", "안전관리체제 인증심사", "해사안전법 제47조", "20250704", "해양수산부")
    job, dest = analyse("stale", tmp_path, g, c)
    mine = [r for r in rows(dest) if r["interpretation"] == "mofCgmExpc:2287825"]
    assert not any(r["class"] == "unit_missing" for r in mine)
    assert all(not r["stale"] for r in mine)
