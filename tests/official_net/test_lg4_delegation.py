# SPDX-License-Identifier: Apache-2.0
"""LG4: delegation analyses (A2 A3 A4 A6 A10 A12) and the --laws / --sample options of every official_net command,
on a hand-made cache and hand-made corpus tables. No network, no real answers."""
import json
import subprocess
import sys

import pytest

from lawlean.cli import schema
from lawlean.official_net import registry
from lawlean.platform import view
from lawlean.tui.forms import shown
from test_official_net import analyse, law, lines, listed, put, rows_of, script, world  # noqa: F401

NEW = ("delegation_agreement", "notice_delegation", "ordinance_delegation", "redelegation", "delegation_depth",
       "citation_marks")
OLD = ("batch_corpus", "repealed", "deleted_refs", "cross_ministry", "relation_types", "lex_specialis")


def rec(kind, title, serial, article="", **more):
    """One record of lsDelegated: 위임구분 (kind), the target's title and serial number, its article."""
    field = {"시행령": "위임법령", "시행규칙": "위임법령", "인용법령": "위임법령", "위임행정규칙": "위임행정규칙",
             "위임자치법규": "위임자치법규"}[kind]
    return {"위임구분": kind, field + "제목": title, field + "일련번호": str(serial),
            **({"위임법령조문번호": article} if article else {}), **more}


def delegated(title, **by_article):
    return {"법령": {"법령정보": {"법령명": title}, "위임조문정보": [
        {"조정보": {"조문번호": art}, "위임정보": recs} for art, recs in by_article.items()]}}


def head(path, serial, rid, name):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(f"---\n행정규칙일련번호: '{serial}'\n행정규칙ID: '{rid}'\n행정규칙명: {name}\n---\n본문\n", encoding="utf-8")


@pytest.fixture
def lg4(world, tmp_path):                                                                      # noqa: F811
    cache, graph, data = world / "cache", world / "graph", world / "data"
    pin = [law(1, "시험 법", 11, kind="법률"), law(2, "시험 법 시행령", 22, kind="대통령령"),
           law(3, "시험 법 시행규칙", 33, kind="부령"), law(7, "인용 법", 77, kind="법률")]
    lines(graph / "laws.jsonl", pin)
    put(cache / "lawList" / "all.json", {"law": [
        {**listed(n, name, mst, "갑부"), "법령구분명": kind} for n, name, mst, kind in
        ((1, "시험 법", 11, "법률"), (2, "시험 법 시행령", 22, "대통령령"), (3, "시험 법 시행규칙", 33, "부령"),
         (7, "인용 법", 77, "법률"), (8, "밖의 법", 88, "법률"))]})
    put(cache / "lsDelegated" / "L000001-11.json", delegated(
        "시험 법",
        **{"2": [rec("시행령", "시험 법 시행령", 22, "3"), rec("인용법령", "인용 법", 77, "5")],
           "3": [rec("인용법령", "밖의 법", 88, "1")],
           "4": [rec("위임행정규칙", "시험 고시", 901), rec("위임행정규칙", "없는 고시", 999),
                 rec("인용법령", "없는 법", 99, "1")],
           "5": [rec("위임자치법규", "시험 조례", 5001)],
           "7": [rec("시행령", "시험 법 시행령", 22, "3"), rec("시행규칙", "시험 법 시행규칙", 33, "1"),
                 rec("인용법령", "인용 법", 77, "5")],
           "9": [rec("인용법령", "인용 법", 77, "6")]}))
    put(cache / "lsDelegated" / "L000002-22.json", delegated(
        "시험 법 시행령",
        **{"1": [rec("인용법령", "인용 법", 77, "1")],
           "3": [rec("시행규칙", "시험 법 시행규칙", 33, "1"), rec("위임행정규칙", "시험 고시 2", "")]}))
    put(cache / "lsDelegated" / "L000003-33.json", delegated("시험 법 시행규칙", **{"1": [rec("위임자치법규", "시험 조례", 5001)]}))
    put(cache / "admrulList" / "all.json", {"admrul": [
        {"행정규칙일련번호": "901", "행정규칙명": "시험 고시", "현행연혁구분": "현행", "소관부처명": "갑부"}]})
    head(data / "admrule-kr" / "갑" / "본문.md", 901, 1001, "시험 고시")
    head(data / "admrule-kr" / "을" / "본문.md", 902, 1002, "시험 고시 2")
    ordin = [{"법령ID": "000001", "법령조번호": art, "자치법규ID": oid, "자치법규조번호": oart, "자치법규일련번호": "9" + oid,
              "법령명한글": "시험 법", "자치법규명": f"시 조례 {oid}"} for art, oid, oart in
             (("제2조", "3001", "제3조"), ("제5조", "3002", "전체"), ("제2조", "3003", "제1조"), ("제2조", "3001", "제9조"),
              ("제6조", "3001", "제3조"))]
    put(cache / "lnkLsOrdJo" / "all.json", {"lnkOrdJoSearch": {"law": ordin}})

    def unit(uid, text):
        return {"uid": uid, "law_uid": uid.split(".")[0], "text": text, "deleted": False, "tags": []}

    lines(graph / "units_ordinance.jsonl", [
        unit("O3001.A3", "「시험 법」 제2조 및 제6조의2에 따라 정한다."), unit("O3001.A4", "「시험 법」 제8조에 따른다."),
        unit("O3002.A1", "법 제5조에 따라 정한다."), unit("O3002.A2", "다른 내용이다.")])
    delegation = lambda src, to, **kw: {"src": src, "kind": "delegation", "to": to, "surface": f"{to}으로 정한다", **kw}  # noqa: E731
    ref = lambda src, dst: {"src": src, "kind": "ref", "dst": dst, "surface": "인용"}                                   # noqa: E731
    lines(graph / "edges.jsonl", [
        delegation("L000001.A2", "대통령령"), delegation("L000001.A5", "조례"), delegation("L000001.A6", "부령"),
        delegation("L000001.A9", "고시"), delegation("L000001.A7", "대통령령"), delegation("L000001.A7.P1", "부령"),
        ref("L000001.A2", "L000007.A5"), ref("L000001.A9.P1", "L000007.A5"), ref("L000001.A8", "L000007.A1")])
    return world


def get(world, name, *extra):
    graph = [] if name in ("ordinance_delegation", "delegation_depth") else ["--graph", str(world / "graph")]
    return analyse(world, name, *extra, *graph)


def test_agreement_per_class(lg4):
    rows, summary, dest = get(lg4, "delegation_agreement")
    got = {(r["uid"], r["delegation_class"]): r["class"] for r in rows}
    assert got[("L000001.A4", "위임행정규칙")] == "api_only" and got[("L000001.A6", "시행규칙")] == "graph_only"
    assert ("L000001.A2", "시행령") not in got and ("L000001.A5", "위임자치법규") not in got        # they agree
    assert got[("L000002.A3", "시행규칙")] == "api_only"
    table = {r["delegation_class"]: r for r in rows_of(dest / "class_agreement.jsonl")}
    assert table["시행령"]["both"] == 2 and table["시행령"]["recall"] == 1.0
    assert table["위임행정규칙"]["both"] == 0 and table["위임행정규칙"]["recall"] == 0.0
    assert summary["counts"]["시행령.both"] == 2 and any(v["kind"] == "chart" for v in view.load(dest)["views"])
    assert ("L000001.A7", "시행규칙") not in got                      # a unit of the article (A7.P1) has the word
    other = got_row = next(r for r in rows if r["uid"] == "L000002.A3" and r["delegation_class"] == "위임행정규칙")
    assert other["class"] == "api_only" and other["other_classes_at_article"] == "시행규칙"


def test_notice_delegation_resolves_against_admrule_kr(lg4):
    rows, summary, _ = get(lg4, "notice_delegation", "--admrule", str(lg4 / "data" / "admrule-kr"))
    got = {(r["uid"], r["target_title"]): r["class"] for r in rows}
    assert got[("L000001.A4", "시험 고시")] == "resolved_serial" and got[("L000001.A4", "없는 고시")] == "not_in_corpus"
    assert got[("L000002.A3", "시험 고시 2")] == "resolved_name"
    assert got[("L000001.A9", "")] == "text_only"
    assert summary["counts"]["resolved"] == 2 and summary["counts"]["official_links"] == 3
    assert next(r for r in rows if r["target_title"] == "시험 고시")["in_admrul_list"] == "current"


def test_notice_delegation_needs_the_admrule_checkout(lg4, capsys):
    code = script("official_notice_delegation").main(
        ["--units", str(lg4 / "graph"), "--cache", str(lg4 / "cache"), "--admrule", str(lg4 / "none"),
         "--dest", str(lg4 / "x"), "--plain"])
    assert code == 2 and "admrule-kr" in capsys.readouterr().err


def test_ordinance_delegation_checks_the_ordinance_text(lg4):
    rows, summary, _ = get(lg4, "ordinance_delegation")
    got = {(r["uid"], r["ordinance"], r["ordinance_article"]): r["class"] for r in rows}
    assert got[("L000001.A2", "O3001", "3")] == "cites_article"
    assert got[("L000001.A6", "O3001", "3")] == "cites_law_other_article"
    assert got[("L000001.A5", "O3002", "전체")] == "short_form_only"
    assert got[("L000001.A2", "O3003", "1")] == "ordinance_not_in_corpus"
    assert got[("L000001.A2", "O3001", "9")] == "article_not_in_ordinance"
    assert got[("L000001.A8", "O3001", "4")] == "text_only"
    assert summary["counts"]["links"] == 5 and summary["counts"]["agreeing_share"] == 0.3333


def test_redelegation_chains(lg4):
    rows, summary, dest = get(lg4, "redelegation")
    assert {(r["uid"], r["onward_class"]): r["class"] for r in rows} == {
        ("L000001.A2", "시행규칙"): "redelegation", ("L000001.A2", "위임행정규칙"): "redelegation",
        ("L000001.A7", "위임행정규칙"): "redelegation"}
    steps = rows_of(dest / "steps" / "chains.jsonl")
    assert {(r["uid"], r["onward_class"], r["class"]) for r in steps} >= {("L000001.A7", "시행규칙", "named_by_act")}
    assert summary["counts"]["named_by_act"] == 1


def test_depth_and_fanout(lg4):
    rows, summary, dest = get(lg4, "delegation_depth")
    assert [r["law"] for r in rows] == ["L000001"]
    root = rows[0]
    assert root["depth"] == 3 and root["class"] == "depth_3" and "시험 조례" in root["longest_chain"]
    assert root["direct"] >= 4 and summary["counts"]["depth.3"] == 1
    fan = rows_of(dest / "fanout.jsonl")
    assert fan[0]["law"] == "L000001" and any(v["kind"] == "chart" for v in view.load(dest)["views"])


def test_citation_marks_against_the_graph(lg4):
    rows, summary, _ = get(lg4, "citation_marks")
    got = {(r["uid"], r["cited_title"]): r["class"] for r in rows}
    assert got[("L000001.A7", "인용 법")] == "cited_elsewhere"
    assert got[("L000001.A9", "인용 법")] == "other_target_article"
    assert got[("L000002.A1", "인용 법")] == "not_cited_in_graph"
    assert got[("L000001.A3", "밖의 법")] == "target_not_in_corpus"
    assert ("L000001.A2", "인용 법") not in got                         # the graph cites L000007.A5 from there
    assert summary["counts"]["agree"] == 1 and summary["counts"]["target_unresolved"] == 1


def test_laws_restriction_and_sample(lg4):
    rows, summary, dest = get(lg4, "delegation_agreement", "--laws", "시험 법 시행령", "--sample", "1")
    assert {r["law"] for r in rows} == {"L000002"} and summary["laws_filter"] == ["시험 법 시행령"]
    picked = rows_of(dest / "sample.jsonl")
    assert len(picked) == 1 and picked[0] in rows and summary["sample"] == 1
    assert any(o["id"] == "sample" for o in view.load(dest)["outputs"])
    again = get(lg4, "delegation_agreement", "--laws", "L000002", "--sample", "1")[2]
    assert rows_of(again / "sample.jsonl") == picked                    # seeded: the same rows


def test_laws_that_are_unknown_leave_nothing_and_are_said(lg4):
    rows, summary, _ = get(lg4, "citation_marks", "--laws", "없는 법령")
    assert rows == [] and summary["laws_unresolved"] == ["없는 법령"]


ONE_LAW = {"batch_corpus": "L000002", "repealed": "L000003", "deleted_refs": "L000001", "cross_ministry": "L000001",
           "relation_types": "L000001", "lex_specialis": "L000001"}


@pytest.mark.parametrize("name", OLD)
def test_the_lg2_commands_take_laws_and_sample(world, isolated_config, name):
    extra = ["--batch-laws", str(world / "batch.jsonl")] if name == "batch_corpus" else []
    graph = [] if name in ("batch_corpus", "repealed", "cross_ministry") else ["--graph", str(world / "graph")]
    every = analyse(world, name, *extra, *graph)[0]
    rows, summary, dest = analyse(world, name, *extra, *graph, "--laws", ONE_LAW[name], "--sample", "1")
    assert rows and len(rows) <= len(every) and summary["laws_filter"] == [ONE_LAW[name]]
    assert len(rows_of(dest / "sample.jsonl")) == 1 and summary["sample"] == 1
    assert analyse(world, name, *extra, *graph, "--laws", "zzz")[0] == []


def test_every_new_command_is_registered_with_laws_and_sample():
    steps = schema.PIPELINES["official"][1]
    for name in NEW + OLD:
        sid = "official_" + name
        group, command = registry.STAGE_COMMANDS[sid]
        cmd = schema.find(group, command)
        assert sid in steps and cmd.summary_ko and cmd.description_ko
        shown_names = {o.name for o in shown(cmd)}
        assert {"laws", "sample", "snapshot"} <= shown_names, sid
        assert all(o.help_ko for o in cmd.options if o.name in ("laws", "sample"))


@pytest.mark.parametrize("name", NEW)
def test_help_runs(name):
    from pathlib import Path
    root = Path(__file__).resolve().parents[2]
    out = subprocess.run([sys.executable, str(root / "scripts" / f"official_{name}.py"), "--help"], capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == 0 and "--laws" in out.stdout and "--sample" in out.stdout


def test_skip_reasons(isolated_config):
    from lawlean.platform import config
    cfg = config.load()
    assert "lnkLsOrdJo" in registry.skip_reason(cfg, "official_ordinance_delegation", {})
    cache = cfg.data / "collection" / "lawgo-api"
    put(cache / "lsDelegated" / "x.json", {})
    assert "admrule-kr" in registry.skip_reason(cfg, "official_notice_delegation", {})
    (cfg.data / "admrule-kr").mkdir()
    assert registry.skip_reason(cfg, "official_notice_delegation", {}) is None
