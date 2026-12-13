# SPDX-License-Identifier: Apache-2.0
"""Stage 02 delegation edges: quoted wording is no delegation, and which subordinate law is the target."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def law(n, title, kind, parent=None):
    return {"uid": f"L00000{n}", "law_id": f"00000{n}", "mst": n, "title": title, "title_norm": title.replace(" ", ""),
            "kind": kind, "status": "시행", "n_articles": 1, "promulgated": "2020-01-01", "parent_uid": parent,
            "law_uid_root": parent}


def article(n, text):
    return {"kind": "article", "num": n, "branch": 0, "title": "t", "text": text, "deleted": False, "children": []}


def build(tmp_path, laws, texts):
    (tmp_path / "parsed").mkdir()
    (tmp_path / "laws.jsonl").write_text("".join(json.dumps(x) + "\n" for x in laws), encoding="utf-8")
    units = []
    for uid, arts in texts.items():
        (tmp_path / "parsed" / f"{uid}.json").write_text(
            json.dumps({"articles": [article(i, t) for i, t in enumerate(arts, 1)]}), encoding="utf-8")
        units += [{"uid": f"{uid}.A{i}", "text": t} for i, t in enumerate(arts, 1)]
    (tmp_path / "units.jsonl").write_text("".join(json.dumps(x) + "\n" for x in units), encoding="utf-8")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "02_build_graph.py"), "--out", str(tmp_path), "-q"],
                   check=True, capture_output=True)
    lines = (tmp_path / "edges.jsonl").read_text(encoding="utf-8").splitlines()
    return [e for e in map(json.loads, lines) if e["kind"] == "delegation"]


def test_quoted_wording_is_no_delegation(tmp_path):
    laws = [law(1, "시험법", "법률"), law(2, "시험법 시행령", "대통령령", "L000001")]
    edges = build(tmp_path, laws, {
        "L000001": ["필요한 사항은 대통령령으로 정한다."],
        "L000002": ['법 제1조에서 "대통령령으로 정하는 사항"이란 다음을 말한다.', "그 밖의 사항은 대통령령으로 정한다."]})
    assert [(e["src"], e["dst_law"]) for e in edges] == [("L000001.A1", "L000002"), ("L000002.A2", None)]
    assert "L000002.A1" in (tmp_path / "delegation_fills.jsonl").read_text(encoding="utf-8")


def test_court_rule_is_found_by_its_purpose_article_and_two_ministries_stay_open(tmp_path):
    laws = [law(1, "시험법", "법률"), law(2, "시험 규칙", "대법원규칙"),
            law(3, "시험법 시행규칙", "환경부령", "L000001")]
    edges = build(tmp_path, laws, {
        "L000001": ["사항은 대법원규칙으로 정한다.", "사항은 환경부령으로 정한다.", "사항은 국방부령으로 정한다."],
        "L000002": ["이 규칙은 「시험법」에서 위임된 사항을 정한다."],
        "L000003": ["목적"]})
    got = {e["src"]: (e["dst_law"], e["candidates"]) for e in edges}
    assert got["L000001.A1"] == ("L000002", None)
    assert got["L000001.A2"] == ("L000003", None)
    assert got["L000001.A3"] == (None, ["L000003"])


def test_rule_of_another_ministry_quoting_the_law_and_mentioned_delegations(tmp_path):
    laws = [law(1, "시험법", "법률"), law(2, "시험법 시행규칙", "환경부령", "L000001"),
            law(3, "시험 징계규칙", "교육부령")]
    edges = build(tmp_path, laws, {
        "L000001": ["대통령령으로 정하도록 한 사항은 조례로 정한다.", "서식은 교육부령으로 정한다."],
        "L000002": ['법 제1조에서 "국방부령으로 정하는 시설"이란 다음을 말한다.'],
        "L000003": ["이 규칙은 「시험법」에서 위임된 징계를 정한다."]})
    got = {(e["src"], e["to"]): (e["dst_law"], e["candidates"]) for e in edges}
    assert got == {("L000001.A1", "조례"): (None, None), ("L000001.A2", "교육부령"): (None, ["L000003"])}
