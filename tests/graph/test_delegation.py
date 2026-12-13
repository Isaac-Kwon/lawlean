# SPDX-License-Identifier: Apache-2.0
"""Delegation targets and article order, end to end through 01_enumerate and 02_build_graph on a tiny corpus."""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

ACT = """##### 제1조 (목적)

**①** 신고 방법은 보건복지부령으로 정한다. 세부 사항은 대통령령으로 정한다.

**②** 수수료는 조례로 정한다. 기준은 고시로 정하고, 절차는 정관으로 정한다.

**③** 제2조 및 제9조에 따른다.

##### 제2조

삭제 <2020.1.1>
"""
DECREE = """##### 제1조 (목적)

**①** 서식은 보건복지부령으로 정한다.
"""
RULE = """##### 제1조 (목적)

**①** 이 규칙은 서식을 정한다.
"""


def law(law_id, title, kind, body):
    return f"---\n제목: {title}\n법령ID: '{law_id}'\n법령구분: {kind}\n상태: 시행\n공포일자: 2020-01-01\n---\n# {title}\n\n{body}"


def run(*args):
    env = dict(os.environ, PYTHONUTF8="1")
    subprocess.run([sys.executable, *map(str, args)], check=True, env=env, capture_output=True)


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("deleg")
    d = tmp / "repo" / "kr" / "갑법"
    d.mkdir(parents=True)
    (d / "법률.md").write_text(law("000001", "갑법", "법률", ACT), encoding="utf-8")
    (d / "시행령.md").write_text(law("000002", "갑법 시행령", "대통령령", DECREE), encoding="utf-8")
    (d / "시행규칙.md").write_text(law("000003", "갑법 시행규칙", "보건복지부령", RULE), encoding="utf-8")
    run(ROOT / "scripts" / "01_enumerate.py", "--repo", tmp / "repo", "--out", tmp / "out")
    run(ROOT / "scripts" / "02_build_graph.py", "--out", tmp / "out")
    return tmp / "out"


def targets(out, src_law):
    edges = map(json.loads, (out / "edges.jsonl").open(encoding="utf-8"))
    return {e["to"]: e["dst_law"] for e in edges if e["kind"] == "delegation" and e["src"].startswith(src_law + ".")}


def test_delegation_targets(out):
    assert targets(out, "L000001") == {"보건복지부령": "L000003", "대통령령": "L000002",
                                       "조례": None, "고시": None, "정관": None}
    assert targets(out, "L000002") == {"보건복지부령": "L000003"}


def test_article_order_lists_live_articles_only(out):
    order = json.loads((out / "article_order" / "L000001.json").read_text(encoding="utf-8"))["order"]
    assert [a for group in order for a in group] == ["L000001.A1"]


def test_ref_edges_carry_their_start(out):
    units = {u["uid"]: u["text"] for u in map(json.loads, (out / "units.jsonl").open(encoding="utf-8"))}
    refs = [e for e in map(json.loads, (out / "edges.jsonl").open(encoding="utf-8")) if e["kind"] == "ref"]
    assert refs and all(units[e["src"]].startswith(e["surface"], e["start"]) for e in refs)
