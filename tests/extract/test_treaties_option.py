# SPDX-License-Identifier: Apache-2.0
"""LG8d: the --treaties option reaches Ctx.treaties from the unit extractor, the interp graph and the graph stage."""
import json
import subprocess
import sys
from pathlib import Path

from lawlean.extract.units import Article, Laws, load_treaties

ROOT = Path(__file__).resolve().parents[2]
LAWS_ROWS = [{"uid": "L000001", "law_id": "000001", "title": "갑법", "title_norm": "갑법", "status": "시행"},
             {"uid": "L011357", "law_id": "011357", "title": "개인정보 보호법", "title_norm": "개인정보보호법", "status": "시행"}]
RECORD = {"serial": "7", "title": "대한민국과 칠레공화국 간의 자유무역협정", "number": "1"}
TEXT = "「대한민국과 칠레공화국 간의 자유무역협정」 제2.11조에 따라 「개인정보 보호법」 제15조"


def _refs(treaties):
    art = Article(Laws(LAWS_ROWS, treaties), "L000001",
                  {"kind": "article", "num": 3, "branch": 0, "text": TEXT, "children": []})
    _, got = art.refs(TEXT, art.units[0])
    return [(s, e, r.via, r.law_id, r.parts, r.extra) for s, e, r in got]


def test_off_is_identical_to_no_option():
    assert _refs(None) == _refs(load_treaties(None)[0])
    assert all(v != "treaty" for _, _, v, _, _, _ in _refs(None))


def test_on_resolves_treaty_and_keeps_the_rest(tmp_path):
    f = tmp_path / "records.jsonl"
    f.write_text(json.dumps(RECORD, ensure_ascii=False) + "\n", encoding="utf-8")
    idx, row = load_treaties(f)
    on, off = _refs(idx), _refs(None)
    assert any(v == "treaty" and e["treaty"]["serials"] == ["7"] for _, _, v, _, _, e in on)
    assert [x for x in on if x[2] != "treaty"] == off[1:] and len(on) == len(off)    # the law reference is untouched
    assert row["sha256"] and row["records"] == 1 and row["type"] == "treaties"


def test_records_file_forms_and_cache_dir(tmp_path):
    a = tmp_path / "a.json"
    a.write_text(json.dumps({"7": {"title": RECORD["title"], "number": "1"}}, ensure_ascii=False), encoding="utf-8")
    assert load_treaties(a)[1]["records"] == 1
    (tmp_path / "c" / "trtyList").mkdir(parents=True)
    (tmp_path / "c" / "trtyList" / "1.json").write_text(json.dumps(
        {"TrtySearch": {"Trty": [{"조약일련번호": 7, "조약명": RECORD["title"], "조약번호": 1}]}}, ensure_ascii=False), encoding="utf-8")
    idx, row = load_treaties(tmp_path / "c")
    assert row["records"] == 1 and idx.resolve(RECORD["title"])[0] == "resolved"


def test_interp_graph_cites_option():
    from lawlean.interp.graph import Graph
    g = Graph.__new__(Graph)
    g.index, g.old, g.unresolved, g.treaties = {}, {}, __import__("collections").Counter(), None
    off = g.cites(TEXT)
    g.treaties = load_treaties_from_record()
    assert g.cites(TEXT) == off          # cites keeps only statute citations, so treaty tags never enter it


def load_treaties_from_record():
    from lawlean.graph.refs import treaty_index
    return treaty_index({"7": RECORD})


def test_graph_stage_has_the_option_in_both_languages():
    out = subprocess.run([sys.executable, str(ROOT / "scripts" / "02_build_graph.py"), "--help"], capture_output=True,
                         text=True, encoding="utf-8", cwd=ROOT, env={**__import__("os").environ, "PYTHONUTF8": "1"}).stdout
    assert "--treaties" in out and "조약" in out
