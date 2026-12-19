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

DONE = ["list_topics", "annex_sanctions", "hierarchy", "amendment_content", "rule_amendments"]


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
    assert rows_of(dest / "annex_laws.jsonl")
    rows, _, _ = analyse(world, "annex_sanctions", "--graph", str(graph), "--laws", "다른법")
    assert [r["uid"] for r in rows] == ["L000003.A1"]


def test_annex_sanctions_without_stage_03(world, isolated_config):
    assert script("official_annex_sanctions").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                                    "--dest", str(world / "o"), "--plain"]) == 2


def tree(*chain):
    """A lsStmd answer: the chain of (law id) nested as 법률 > 시행령 > 시행규칙."""
    node = None
    for name, law_id in zip(("시행규칙", "시행령", "법률")[-len(chain):], reversed(chain)):
        node = {"기본정보": {"법령ID": law_id, "법령명": "x"}, **({"시행령" if name == "법률" else "시행규칙": node} if node else {})}
    return {"법령체계도": {"기본정보": {}, "상하위법": {"법률": node}}}


def test_hierarchy(world, isolated_config):
    cache, graph = world / "cache", world / "graph"
    lines(graph / "laws.jsonl", [
        law(1, "시험법"), {**law(2, "시험법 시행령", "L000001", "대통령령"), "parent_by": "lawgo"},
        law(3, "시험법 시행규칙", None, "부령"), law(4, "무소속령", "L000001", "대통령령"),
        law(5, "다른 시행령", None, "대통령령"), law(6, "엉뚱한 시행령", "L000001", "대통령령"),
        law(7, "답 없는 시행령", None, "대통령령"), law(8, "대법원규칙", None, "대법원규칙")])
    put(cache / "lsStmd" / "L000002-20.json", tree("000001", "000002"))
    put(cache / "lsStmd" / "L000003-30.json", tree("000001", "000002", "000003"))
    put(cache / "lsStmd" / "L000004-40.json", tree("000004"))
    put(cache / "lsStmd" / "L000005-50.json", tree("000005"))
    put(cache / "lsStmd" / "L000006-60.json", tree("000009", "000006"))
    put(cache / "lsStmd" / "L000008-80.json", tree("000008"))
    rows, summary, dest = analyse(world, "hierarchy")
    got = {r["uid"]: r["class"] for r in rows}
    assert got == {"L000003": "official_only", "L000004": "ours_only", "L000005": "parentless_both",
                   "L000006": "parent_differs"}
    c = summary["counts"]
    assert c["agree"] == 1 and c["no_lsstmd_answer"] == 2 and c["parentless_both_root_kind"] == 1
    assert rows_of(dest / "kinds.jsonl") and (dest / "steps" / "parentless.jsonl").is_file()
    assert next(r for r in rows if r["uid"] == "L000003")["official"] == "L000002"
    rows, _, _ = analyse(world, "hierarchy", "--laws", "시험법 시행규칙")
    assert [r["uid"] for r in rows] == ["L000003"]


def test_hierarchy_without_cache(world, isolated_config):
    assert script("official_hierarchy").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                              "--dest", str(world / "o"), "--plain"]) == 2


OLD = ["제1조(목적) 이 법은 시험한다.", "제2조 ①갑은 30일 이내에 신고하여야 한다.", "②제1항에 따른 신고", "제4조 소관 업무를 처리하는 자는 성실히 하여야 한다.",
       "", "제6조 삭제될 규정", "②·③ 옛 문구", "제7조(정의) 이 법에서 사용하는 용어"]
NEW = ["제1조(목적) 이 <P>법은</P>  시험 한다.", "제2조 ①갑은 60일 이내에 신고하여야 한다.", "③제1항에 따른 신고",
       "제4조 소관 업무를 처리하는 자는 성실하게 하여야 한다.", "제5조(신설) 새 규정", "제6조 <삭제>", "②·③ (현행과 같음)",
       "제8조(정의) 이 법에서 사용하는 용어"]


def pairs(old, new, tag, info):
    return {tag: {"신조문목록": {"조문": [{"content": t, "no": str(i)} for i, t in enumerate(new, 1)]},
                  "구조문목록": {"조문": [{"content": t, "no": str(i)} for i, t in enumerate(old, 1)]},
                  "구조문_기본정보": {**info, "법령일련번호": "5", "행정규칙일련번호": "5"},
                  "신조문_기본정보": {**info, "법령일련번호": "6", "행정규칙일련번호": "6", "시행일자": "20250101",
                              "제개정구분명": "일부개정"}}}


def test_classifier():
    from lawlean.official_net import amend_content as ac
    got = [ac.classify(ac.clean(o), ac.clean(n)) for o, n in zip(OLD, NEW)]
    assert got == ["wording_format", "substantive", "numbering_only", "wording", "added", "deleted", "unchanged",
                   "numbering_only"]


def test_amendment_content(world, isolated_config):
    cache = world / "cache"
    info = {"법령ID": "000001", "법령명": "시험법", "법종구분": "법률"}
    put(cache / "oldAndNew" / "6.json", pairs(OLD, NEW, "OldAndNewService", info))
    put(cache / "oldAndNew" / "7.json", {"OldAndNewService": {"신조문목록": None}})
    put(cache / "oldAndNewList" / "all.json", {"OldAndNewLawSearch": {"oldAndNew": [
        {"신구법일련번호": "6"}, {"신구법일련번호": "7"}, {"신구법일련번호": "8"}, {"신구법일련번호": "9"}]}})
    rows, summary, dest = analyse(world, "amendment_content", "--sample", "3")
    got = {(r["article"], r["class"]) for r in rows}
    assert ("제2조", "substantive") in got and ("제5조", "added") in got and ("제6조", "deleted") in got
    assert not any(r["class"] == "unchanged" for r in rows) and all(r["uid"] == "L000001" for r in rows)
    assert next(r for r in rows if r["class"] == "substantive")["sym_rerun"] is True
    assert next(r for r in rows if r["class"] == "wording")["sym_rerun"] is False
    c = summary["counts"]
    assert c["no_comparison"] == 1 and c["pair.unchanged"] == 1 and c["listed"] == 4 and c["coverage_pct"] == 50.0
    assert summary["partial"] is True and len(rows_of(dest / "sample.jsonl")) == 3
    assert rows_of(dest / "amend_laws.jsonl")[0]["sym_rerun_articles"] == 3


def test_rule_amendments(world, isolated_config):
    cache = world / "cache"
    info = {"행정규칙ID": "70184", "행정규칙명": "시험 고시", "행정규칙종류": "고시"}
    put(cache / "admrulOldAndNew" / "5.json", pairs(OLD[:3], NEW[:3], "AdmRulOldAndNewService", info))
    put(cache / "admrulOldAndNewList" / "all.json", {"OldAndNewLawSearch": {"oldAndNew": [
        {"신구법일련번호": "5"}, {"신구법일련번호": "6"}]}})
    rows, summary, _ = analyse(world, "rule_amendments")
    assert {r["uid"] for r in rows} == {"R70184"} and {r["class"] for r in rows} == {"wording_format", "substantive", "numbering_only"}
    assert summary["partial"] is True and summary["counts"]["coverage_pct"] == 50.0
    rows, _, _ = analyse(world, "rule_amendments", "--laws", "다른 고시")
    assert rows == []


def test_amendment_without_cache(world, isolated_config):
    for name in ("amendment_content", "rule_amendments"):
        assert script(f"official_{name}").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                                "--dest", str(world / "o"), "--plain"]) == 2


def test_pipeline_skips_without_data(tmp_path):
    class Cfg:
        data = tmp_path
    for sid in DONE:
        reason = registry.skip_reason(Cfg, "official_" + sid, {})
        assert reason and ("not collected" in reason or "no " in reason)
