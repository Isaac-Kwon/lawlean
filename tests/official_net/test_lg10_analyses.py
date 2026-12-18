# SPDX-License-Identifier: Apache-2.0
"""The LG10 analyses (A8 B6 B10 E7 F2) on hand-made caches with the field formats of real answers."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.cli import schema  # noqa: E402
from lawlean.official_net import registry  # noqa: E402
from lawlean.platform import view  # noqa: E402
from lawlean.tui.forms import shown  # noqa: E402

DONE = ["list_topics", "annex_sanctions"]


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


def analyse(world, name, *extra):
    dest = world / "out" / name
    code = script(f"official_{name}").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                            "--dest", str(dest), "--plain", *extra])
    assert code == 0
    doc = view.load(dest)
    assert doc["title_ko"] and not view.validate(doc) and (dest / "README.md").is_file()
    return rows_of(dest / "rows.jsonl"), json.loads((dest / "summary.json").read_text(encoding="utf-8")), dest


@pytest.fixture
def world(tmp_path):
    cache, graph = tmp_path / "cache", tmp_path / "graph"
    graph.mkdir()
    return tmp_path


def test_list_topics(world, isolated_config):
    cache = world / "cache"

    def row(n, title, day):
        return {"id": str(n), "안건명": title, "안건번호": f"x-{n}", "법령해석일련번호": str(n), "해석일자": day,
                "해석기관명": "국세청"}
    put(cache / "ntsCgmExpcList" / "all.json", {"CgmExpc": {"cgmExpc": [
        row(1, "1세대1주택 양도소득세 비과세 여부", "2020.01.02"), row(2, "상속세 및 증여세 과세가액", "2021.03.04"),
        row(3, "무엇인지 모르는 제목", "2021.05.06"), row(4, "부가가치세 면세 및 법인세 손금", "2021.07.08"),
        row(4, "부가가치세 면세 및 법인세 손금", "2021.07.08")]}})
    put(cache / "moefCgmExpcList" / "all.json", {"CgmExpc": {"cgmExpc": [row(9, "국가계약 입찰 참가자격", "2019.01.01")]}})
    put(cache / "expcCgmExpc" / "1.json", {})                       # unrelated body directory
    put(cache / "kcsCgmExpcList" / "all.json", {"CgmExpc": {"cgmExpc": [row(5, "관세 환급", "2018.01.01")]}})
    put(cache / "kcsCgmExpc" / "5.json", {"x": 1})                  # has bodies: not list-only
    rows, summary, dest = analyse(world, "list_topics")
    got = {(r["ministry"], r["topic"]): r["titles"] for r in rows}
    assert got[("nts", "양도소득세")] == 1 and got[("nts", "부가가치세")] == 1 and got[("nts", "법인세")] == 1
    assert got[("nts", "(unclassified)")] == 1 and ("moef", "국가계약·재정") in got
    assert not any(m == "kcs" for m, _ in got) and summary["counts"]["nts.titles"] == 4
    assert summary["counts"]["duplicate_rows"] == 1 and summary["counts"]["nts.titles_with_several_topics"] == 2
    assert len(summary["vocab_sha256"]) == 64 and rows_of(dest / "by_year.jsonl")
    rows, _, _ = analyse(world, "list_topics", "--laws", "상속세")
    assert {r["topic"] for r in rows} == {"상속·증여세"}


def test_missing_data(world, isolated_config):
    assert script("official_list_topics").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                                "--dest", str(world / "o"), "--plain"]) == 2


@pytest.mark.parametrize("name", DONE)
def test_help_and_commands(name):
    sid = "official_" + name
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / f"{sid}.py"), "--help"], capture_output=True,
                         text=True, encoding="utf-8")
    assert out.returncode == 0 and "--laws" in out.stdout and "--sample" in out.stdout
    group, command = registry.STAGE_COMMANDS[sid]
    cmd = schema.find(group, command)
    assert sid in schema.PIPELINES["official"][1] and cmd.summary_ko and cmd.description_ko
    assert {"laws", "sample", "snapshot"} <= {o.name for o in shown(cmd)}
    assert all(o.help_ko for o in cmd.options if o.name in ("laws", "sample"))


def law(n, title, parent=None, kind="법률"):
    return {"uid": f"L00000{n}", "law_id": f"00000{n}", "mst": n * 10, "title": title, "kind": kind,
            "parent_uid": parent, "promulgated": "2020-01-01", "effective": "2020-01-01"}


def test_annex_sanctions(world, isolated_config):
    cache, graph = world / "cache", world / "graph"
    lines(graph / "laws.jsonl", [law(1, "시험법"), law(2, "시험법 시행령", "L000001", "대통령령"),
                                 law(3, "다른법"), law(4, "별표없는법")])
    (graph / "analysis").mkdir()
    (graph / "analysis" / "unsanctioned_duties.csv").write_text(
        "article,law,title\nL000001.A3,시험법,신고\nL000001.A4,시험법,등록\nL000003.A1,다른법,허가\nL000004.A1,별표없는법,검사\n",
        encoding="utf-8")
    byl = {"별표종류": "별표", "관련법령명": "x", "소관부처명": "갑부"}
    put(cache / "licbyl" / "all.json", {"licBylSearch": {"licbyl": [
        {**byl, "관련법령ID": "000002", "관련법령일련번호": "20", "별표번호": "000001",
         "별표명": "과태료의 부과기준(제5조 관련)"},
        {**byl, "관련법령ID": "000002", "관련법령일련번호": "20", "별표번호": "000002", "별표명": "행정처분 기준"},
        {**byl, "관련법령ID": "000002", "관련법령일련번호": "15", "별표번호": "000003", "별표명": "벌칙 (옛 버전)"},
        {**byl, "관련법령ID": "000003", "관련법령일련번호": "30", "별표번호": "000001", "별표명": "행정처분기준"},
        {**byl, "관련법령ID": "000004", "관련법령일련번호": "40", "별표번호": "000001", "별표명": "신청서", "별표종류": "서식"}]}})
    rows, summary, dest = analyse(world, "annex_sanctions", "--graph", str(graph))
    got = {r["uid"]: (r["class"], r["annex_in"]) for r in rows}
    assert got == {"L000001.A3": ("annex_fine_table", "subordinate"), "L000001.A4": ("annex_fine_table", "subordinate"),
                   "L000003.A1": ("annex_disposition", "own")}
    assert summary["counts"]["no_sanction_annex"] == 1 and summary["counts"]["unsanctioned_duties"] == 4
    assert rows_of(dest / "laws.jsonl")
    rows, _, _ = analyse(world, "annex_sanctions", "--graph", str(graph), "--laws", "다른법")
    assert [r["uid"] for r in rows] == ["L000003.A1"]


def test_annex_sanctions_without_stage_03(world, isolated_config):
    assert script("official_annex_sanctions").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                                    "--dest", str(world / "o"), "--plain"]) == 2
