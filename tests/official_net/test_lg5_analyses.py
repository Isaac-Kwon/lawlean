# SPDX-License-Identifier: Apache-2.0
"""The LG5 analyses (B3 B4 B8 B9 C4 F3 H3) on hand-made caches with the field formats of real answers."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.cli import schema  # noqa: E402
from lawlean.official_net import registry  # noqa: E402
from lawlean.platform import view  # noqa: E402

SAMPLES = json.loads((Path(__file__).parent / "fixtures_lg5" / "samples.json").read_text(encoding="utf-8"))
IDS = ["official_article_dates", "official_renumbering", "official_amend_stats", "official_rule_pins",
       "official_english_lag", "official_annex_stats", "official_rule_owners"]


def script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def put(path, doc):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def rows_of(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def ver(n, mst, eff, kind="일부개정", code="현행", prom=None, ministry="갑부"):
    return {"법령ID": f"00000{n}", "법령일련번호": str(mst), "시행일자": eff, "공포일자": prom or eff, "제개정구분명": kind,
            "현행연혁코드": code, "법령명한글": f"시험법{n}", "소관부처명": ministry, "법령구분명": "법률"}


def art(no, when, changed="N", move_before="000000", move_after="000000", note="", branch=None):
    a = {"조문번호": str(no), "조문시행일자": when, "조문변경여부": changed, "조문이동이전": move_before,
         "조문이동이후": move_after, "조문제개정유형": "일부개정", "조문여부": "조문", "조문내용": f"제{no}조"}
    if note:
        a["조문참고자료"] = note
    if branch:
        a["조문가지번호"] = str(branch)
    return a


def body(n, eff, arts):
    return {"법령": {"기본정보": {"법령ID": f"00000{n}", "시행일자": eff}, "조문": {"조문단위": arts}}}


@pytest.fixture
def world(tmp_path):
    cache, graph = tmp_path / "cache", tmp_path / "graph"
    put(cache / "eflawList" / "all.json", {"law": [ver(1, 11, "20200101"), ver(1, 12, "20270101", "타법개정", "시행예정"),
                                                   ver(2, 21, "20190101", "제정", "연혁"), ver(2, 22, "20210101", "일괄개정"),
                                                   ver(2, 23, "20220101", "타법개정")]})
    put(cache / "eflawPendingList" / "all.json", {"law": [ver(1, 12, "20270101", "타법개정", "시행예정", "20261020")]})
    put(cache / "eflaw" / "11-20200101.json", body(1, "20200101", [
        art(1, "20200101"), art(2, "20200101", move_before="000100", note="[제1조에서 이동 <2019.5.5>]"),
        art(3, "20210101", branch=2)]))
    put(cache / "eflaw" / "12-20270101.json", body(1, "20270101", [art(1, "20270101", "Y"), art(2, "20280101"),
                                                                    art(3, "20200101")]))
    lines(graph / "laws.jsonl", [{"uid": "L000001", "title": "시험법1", "mst": 11, "effective": "2020-01-01",
                                  "promulgated": "2020-01-01"}])
    lines(graph / "units.jsonl", [{"uid": "L000001.A5", "text": "제1조를 따른다.", "tags": ["<개정 2018.1.1>"],
                                   "deleted": False}])
    lines(graph / "edges.jsonl", [{"src": "L000001.A5", "kind": "ref", "dst": "L000001", "dst_missing": "L000001.A1",
                                   "surface": "제1조"}])
    put(cache / "elawList" / "all.json", {"law": [{"법령ID": "000001", "법령일련번호": "901", "공포일자": "20150101",
                                                   "법령명한글": "시험법1", "법령명영문": "TEST ACT"}]})
    put(cache / "elaw" / "901.json", {"Law": {"InfSection": {"ancYd": "20150101", "ancNo": "1", "lsId": "000001",
                                                             "lsNmEng": "TEST ACT"}}})
    byl = {"별표종류": "별표", "별표번호": "000100", "관련법령ID": "000001", "관련법령일련번호": "11", "관련법령명": "시험법1"}
    put(cache / "licbyl" / "all.json", {"licBylSearch": {"licbyl": [byl, {**byl, "별표종류": "서식", "별표번호": "000200"},
                                                                    {**byl, "별표번호": "000300", "관련법령일련번호": "5"}]}})
    put(cache / "admrulList" / "all.json", {"admrul": [
        {"행정규칙ID": "7", "행정규칙일련번호": "70", "행정규칙명": "정 고시", "소관부처명": "갑부", "현행연혁구분": "현행",
         "발령일자": "20250101", "시행일자": "20250101"}]})
    put(cache / "ordinList" / "all.json", {"law": [{"자치법규ID": "8", "자치법규일련번호": "80", "자치법규명": "갑 조례",
                                                    "공포일자": "20200101", "시행일자": "20200101"}]})
    info = {**SAMPLES["admrul"]["AdmRulService"]["행정규칙기본정보"], "행정규칙일련번호": "70", "담당부서기관명": "", "전화번호": "",
            "소관부처명": "을부", "현행여부": "Y"}
    put(cache / "admrul" / "00" / "70.json", {"AdmRulService": {"행정규칙기본정보": info}})
    lines(graph / "docs_admrule.jsonl", [{"uid": "R7", "title": "정 고시", "promulgated": "2024-01-01",
                                          "effective": "2024-01-01"}])
    lines(graph / "docs_ordinance.jsonl", [{"uid": "O8", "title": "갑 조례", "promulgated": "2020-01-01",
                                            "effective": "2020-02-02"}])
    return tmp_path


def analyse(world, name, *extra):
    dest = world / "out" / name
    code = script(f"official_{name}").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                            "--dest", str(dest), "--plain", *extra])
    assert code == 0
    doc = view.load(dest)
    assert doc["title_ko"] and not view.validate(doc) and (dest / "README.md").is_file()
    return rows_of(dest / "rows.jsonl"), json.loads((dest / "summary.json").read_text(encoding="utf-8")), dest


def test_article_dates(world, isolated_config):
    rows, summary, dest = analyse(world, "article_dates", "--sample", "2")
    got = {(r["uid"], r["role"]): r["class"] for r in rows}
    assert got[("L000001.A1", "pending")] == "pending_change"
    assert got[("L000001.A2", "pending")] == "later_than_version"
    assert got[("L000001.A3_2", "in_force")] == "later_than_version" and len(rows_of(dest / "sample.jsonl")) == 2
    assert any(r["uid"] == "L000001.A3_2" and r["effective"] == "20210101" for r in rows_of(dest / "unit_dates.jsonl"))
    assert summary["counts"]["pending_laws"] == 1


def test_renumbering(world, isolated_config):
    rows, summary, dest = analyse(world, "renumbering", "--graph", str(world / "graph"))
    assert [(r["old_number"], r["new_number"], r["class"], r["moved_on"]) for r in rows] == [
        ("제1조", "제2조", "dangling_old_number", "20190505")]
    assert summary["counts"]["moves"] == 1 and rows_of(dest / "renumber_map.jsonl")


def test_amend_stats(world, isolated_config):
    rows, summary, dest = analyse(world, "amend_stats")
    by = {r["law"]: r["class"] for r in rows}
    assert by == {"L000001": "mostly_own", "L000002": "bulk_amended"} or by["L000002"] == "bulk_amended"
    assert summary["counts"]["not_yet_in_force"] == 1
    assert any(v["chart"] == "line" for v in view.load(dest)["views"] if v["kind"] == "chart")


def test_rule_pins(world, isolated_config):
    rows, _, _ = analyse(world, "rule_pins")
    assert {(r["uid"], r["class"]) for r in rows} == {("R7", "stale_pin"), ("O8", "effective_differs")}


def test_english_lag(world, isolated_config):
    rows, _, _ = analyse(world, "english_lag")
    assert rows[0]["class"] == "behind_over_3y" and rows[0]["korean_versions_after"] >= 1


def test_annex_stats(world, isolated_config):
    rows, summary, _ = analyse(world, "annex_stats")
    assert (rows[0]["tables"], rows[0]["forms"], rows[0]["class"]) == (1, 1, "both")
    assert summary["counts"]["law.older_version_rows"] == 1


def test_rule_owners(world, isolated_config):
    rows, _, dest = analyse(world, "rule_owners")
    assert {r["class"] for r in rows} == {"no_department", "no_phone", "ministry_differs_from_list"}
    assert rows_of(dest / "ministries.jsonl")


def test_laws_filter(world, isolated_config):
    rows, _, _ = analyse(world, "amend_stats", "--laws", "시험법2")
    assert {r["law"] for r in rows} == {"L000002"}


def test_commands_registered():
    steps = schema.PIPELINES["official"][1]
    for sid in IDS:
        group, name = registry.STAGE_COMMANDS[sid]
        cmd = schema.find(group, name)
        assert cmd.summary_ko and cmd.description_ko and sid in steps
