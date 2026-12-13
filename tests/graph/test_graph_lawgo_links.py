# SPDX-License-Identifier: Apache-2.0
"""Stage 02 with law.go.kr's own links (a fake response cache), amending acts, the notice form of delegation and
rule-made records joined to edges; end to end through 01_enumerate and 02_build_graph on a tiny corpus."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

ACT = """##### 제1조 (위임)

**①** 세부 사항은 대통령령으로 정한다.

**②** 기준은 보건복지부장관이 정하여 고시한다.

**③** 수수료는 조례로 정한다.

**④** 「을법」 제2조를 준용한다.
"""
DECREE = "##### 제1조 (목적)\n\n이 영은 갑법에서 위임된 사항을 정한다.\n"
NEW_ACT = "##### 제1조 (위임)\n\n신청 절차는 대통령령으로 정한다.\n"
AMENDING = """##### 제1조 (「갑법 시행령」의 개정)

갑법 시행령 일부를 다음과 같이 개정한다. 제1조를 다음과 같이 한다. 제1조(목적) 이 영은

**②** 수수료는 총리령으로 정한다. 제9조에 따른다.
"""


def law(law_id, mst, title, kind, body):
    return (f"---\n제목: {title}\n법령ID: '{law_id}'\n법령MST: {mst}\n법령구분: {kind}\n상태: 시행\n"
            f"공포일자: 2020-01-01\n---\n# {title}\n\n{body}")


def run(*args):
    env = dict(os.environ, PYTHONUTF8="1")
    subprocess.run([sys.executable, *map(str, args)], check=True, env=env, capture_output=True)


def put(path: Path, doc) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("lawgo")
    kr = tmp / "repo" / "kr"
    for d, f, args in (("갑법", "법률.md", ("000001", 10, "갑법", "법률", ACT)),
                       ("갑법", "시행령.md", ("000002", 20, "갑법시행령", "대통령령", DECREE)),
                       ("신병법", "법률.md", ("000003", 30, "신병법", "법률", NEW_ACT)),
                       ("병법", "시행령.md", ("000004", 40, "병법 시행령", "대통령령", DECREE)),
                       ("개정규칙", "총리령.md", ("000005", 50, "갑법 시행령 개정령", "대통령령", AMENDING))):
        (kr / d).mkdir(parents=True, exist_ok=True)
        (kr / d / f).write_text(law(*args), encoding="utf-8")
    cache = tmp / "cache"
    put(cache / "lsDelegated" / "L000001-10.json", {"lsDelegated": {"법령": {"법령명": "갑법", "위임조문정보": [
        {"조정보": {"조문번호": "1"}, "위임정보": [
            {"위임행정규칙조문정보": {"위임행정규칙제목": "갑 기준 고시", "위임행정규칙일련번호": "2100000000001",
                                "조항호목": "제1조제2항", "링크텍스트": "정하여 고시한다"}, "위임구분": "위임행정규칙"},
            {"위임자치법규조문정보": {"위임자치법규제목": "서울특별시 갑 조례", "위임자치법규일련번호": "901",
                                "조항호목": "제1조제3항", "링크텍스트": "조례로"}, "위임구분": "위임자치법규"}]}]}}})
    put(cache / "lsDelegated" / "L000003-30.json", {"lsDelegated": {"법령": {"법령명": "신병법", "위임조문정보": [
        {"조정보": {"조문번호": "1"}, "위임정보": {
            "위임법령제목": "병법 시행령", "위임법령일련번호": "40", "위임구분": "시행령",
            "위임법령조문정보": {"위임법령조문번호": "1", "조항호목": "제1조", "링크텍스트": "대통령령"}}}]}}})
    put(cache / "admrul" / "00" / "2100000000001.json", {"AdmRulService": {"행정규칙기본정보": {
        "행정규칙ID": "77", "행정규칙일련번호": "2100000000001", "행정규칙명": "갑 기준 고시", "행정규칙종류": "고시"}}})
    put(cache / "ordin" / "00" / "901.json", {"LawService": {"자치법규기본정보": {
        "자치법규ID": "55", "자치법규일련번호": "901", "자치법규명": "서울특별시 갑 조례", "지자체기관명": "서울특별시"}}})
    rec = tmp / "extract"
    rec.mkdir()
    (rec / "delegations.jsonl").write_text(json.dumps(
        {"unit": "L000001.A1.P1", "instrument": "대통령령", "what": "세부 사항", "sentence": "세부 사항은 대통령령으로 정한다",
         "status": "decided", "why": None, "rule": "delegation_wording/1"}, ensure_ascii=False) + "\n", encoding="utf-8")
    (rec / "mutatis.jsonl").write_text(json.dumps(
        {"unit": "L000001.A1.P4", "sentence": "「을법」 제2조를 준용한다", "targets": [{"uid": "L000009.A2"}],
         "substitutions": [], "status": "decided", "why": None, "rule": "mutatis/1"}, ensure_ascii=False) + "\n",
        encoding="utf-8")
    run(ROOT / "scripts" / "01_enumerate.py", "--repo", tmp / "repo", "--out", tmp / "out")
    run(ROOT / "scripts" / "02_build_graph.py", "--out", tmp / "out", "--lawgo-cache", cache, "--settle", "0",
        "--rule-records", rec, "--no-tui")
    return tmp / "out"


def edges(out):
    return [json.loads(x) for x in (out / "edges.jsonl").read_text(encoding="utf-8").splitlines()]


def test_decree_titled_without_space_is_the_target(out):
    e = next(e for e in edges(out) if e["src"] == "L000001.A1.P1" and e["kind"] == "delegation")
    assert e["dst_law"] == "L000002" and "target_by" not in e
    assert e["what"] == "세부 사항" and e["record"]["rule"] == "delegation_wording/1"


def test_renamed_decree_linked_by_lawgo(out):
    e = next(e for e in edges(out) if e["src"] == "L000003.A1" and e["kind"] == "delegation")
    assert e["dst_law"] == "L000004"
    nodes = (out / "law_nodes.csv").read_text(encoding="utf-8")
    assert "L000004,병법 시행령,대통령령,시행,1,L000003,lawgo" in nodes


def test_notice_form_and_admin_rule_target(out):
    e = next(e for e in edges(out) if e["src"] == "L000001.A1.P2" and e["kind"] == "delegation")
    assert e["to"] == "고시" and e["issuer"] == "보건복지부장관" and e["via"] == "delegation_notice"
    assert e["dst_rules"] == ["R77"] and e["target_by"] == "lawgo" and e["target_level"] == "unit"
    rules = [json.loads(x) for x in (out / "edges_lawgo_admrule.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(r["src"], r["dst_law"], r["body"]) for r in rules] == [("L000001.A1.P2", "R77", "lawgo")]


def test_ordinance_rows(out):
    e = next(e for e in edges(out) if e["src"] == "L000001.A1.P3" and e["kind"] == "delegation")
    assert e["n_ordinances_api"] == 1
    rows = [json.loads(x) for x in (out / "edges_lawgo_ordinance.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(r["src"], r["dst"], r["status"]) for r in rows] == [("L000001.A1.P3", "O55", "decided")]


def test_mutatis_record_joined(out):
    e = next(e for e in edges(out) if e["kind"] == "mutatis")
    assert e["targets"] == ["L000009.A2"]


def test_amending_act_quotes_are_not_its_own(out):
    mine = [e for e in edges(out) if e["src"].startswith("L000005.")]
    assert [(e["kind"], e["dst_law"]) for e in mine] == [("amends", "L000002")]


def test_snapshot_lists_what_was_read(out):
    rows = [json.loads(x) for x in (out / "lawgo_snapshot.jsonl").read_text(encoding="utf-8").splitlines()]
    assert {r["path"] for r in rows} == {"lsDelegated/L000001-10.json", "lsDelegated/L000003-30.json",
                                         "admrul/00/2100000000001.json", "ordin/00/901.json"}
    assert all(len(r["sha256"]) == 64 for r in rows)


def test_snapshot_skips_files_being_written(tmp_path):
    from lawlean.graph import lawgo_links
    (tmp_path / "lsDelegated").mkdir()
    old, new, bad = (tmp_path / "lsDelegated" / n for n in ("L000001-1.json", "L000002-2.json", "L000003-3.json"))
    old.write_text("{}", encoding="utf-8")
    bad.write_text("{", encoding="utf-8")
    os.utime(old, (1, 1))
    os.utime(bad, (1, 1))
    new.write_text("{}", encoding="utf-8")
    rows, counts = lawgo_links.take_snapshot(tmp_path, targets=("lsDelegated",), settle=60)
    assert [r["path"] for r in rows] == ["lsDelegated/L000001-1.json"]
    assert counts == {"lsDelegated": 1, "lsDelegated:too_recent": 1, "lsDelegated:not_json": 1}


def test_git_heads_read_the_committed_front_matter(tmp_path):
    from lawlean.graph import lawgo_links
    d = tmp_path / "서울특별시" / "조례" / "갑 조례"
    d.mkdir(parents=True)
    (d / "본문.md").write_text("---\n자치법규ID: '55'\n자치법규일련번호: '901'\n자치법규명: '갑 조례'\n---\n# 갑\n", encoding="utf-8")
    (tmp_path / "README.md").write_text("x", encoding="utf-8")
    git = ["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.invalid"]
    subprocess.run(git[:3] + ["init", "-q"], check=True)
    subprocess.run(git + ["add", "."], check=True)
    subprocess.run(git + ["commit", "-qm", "x"], check=True)
    (d / "본문.md").write_text("---\n자치법규ID: '99'\n---\n", encoding="utf-8")   # not committed: not read
    commit, heads = lawgo_links.git_heads(tmp_path, lawgo_links.ORDINANCE_FIELDS)
    assert len(commit) == 40
    assert heads == [{"자치법규ID": "55", "자치법규일련번호": "901", "자치법규명": "갑 조례"}]
