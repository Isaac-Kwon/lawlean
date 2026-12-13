# SPDX-License-Identifier: Apache-2.0
"""A tiny graph run (three laws) laid out like a real one, inside a workspace with data/legalize-kr."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lawlean.quality import runio  # noqa: E402

WORKSPACE = runio.workspace()                                       # the adopted runs live in out/runs
GRAPH = WORKSPACE / "out" / "runs" / "20261213-124225-graph-g74a"
EXTRACT = WORKSPACE / "out" / "runs" / "20261213-125555-extract_rules-db03"
ANALYSES = WORKSPACE / "out" / "runs" / "20261213-124936-analyses-g74b"
real = pytest.mark.skipif(not (GRAPH / "units.jsonl").exists() or not (EXTRACT / "mutatis.jsonl").exists(),
                          reason="adopted runs are not in out/runs")


def wr(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")


def unit(uid, kind, text, law, title="", label=None, deleted=False, tags=()):
    return {"uid": uid, "parent": uid.rsplit(".", 1)[0] if "." in uid else None, "law_uid": law, "kind": kind,
            "label_ko": label or uid, "title": title, "text": text, "deleted": deleted, "tags": list(tags), "path": None,
            "n_children": 0}


def law(uid, title, kind, effective, parent=None):
    return {"uid": uid, "law_id": uid[1:], "mst": 1, "title": title, "kind": kind, "promulgated": "2019-01-01",
            "effective": effective, "status": "시행", "file": f"kr/{title}/{kind}.md", "parent_uid": parent}


def ref(src, dst, via="internal", surface="", amb=False):
    return {"src": src, "kind": "ref", "via": via, "surface": surface, "start": 0, "dst": dst, "law_name": None,
            "ambiguous": amb, "range_end": False}


@pytest.fixture(scope="session")
def tiny(tmp_path_factory):
    ws = tmp_path_factory.mktemp("ws")
    run = ws / "out" / "runs" / "20260101-000000-graph-tiny"
    A, B, C = "L000001", "L000002", "L000003"
    laws = [law(A, "갑법", "법률", "2020-01-01"), law(B, "갑법 시행령", "대통령령", "2020-01-01", A),
            law(C, "을법", "법률", "2030-01-01")]
    u = [
        unit(f"{A}.A1", "article", "이 법은 갑에 관하여 정한다.", A, "목적", "갑법 제1조"),
        unit(f"{A}.A2", "article", "이 법에서 사용하는 용어의 뜻은 다음과 같다.", A, "정의", "갑법 제2조"),
        unit(f"{A}.A2.I1", "item", "\"갑\"이란 사람을 말한다.", A, label="갑법 제2조제1호"),
        unit(f"{A}.A3", "article", "갑은 신고하여야 한다.", A, "신고", "갑법 제3조"),
        unit(f"{A}.A3.P1", "paragraph", "갑은 대통령령으로 정하는 바에 따라 신고하여야 한다.", A, label="갑법 제3조제1항"),
        unit(f"{A}.A3.P2", "paragraph", "신고 방법은 고시로 정한다.", A, label="갑법 제3조제2항"),
        unit(f"{A}.A4", "article", "제3조를 준용한다. 이 경우 \"갑\"은 \"을\"로 본다.", A, "준용", "갑법 제4조"),
        unit(f"{A}.A5", "article", "삭제", A, "", "갑법 제5조", deleted=True),
        unit(f"{B}.A1", "article", "법 제3조에 따른 신고는 서면으로 한다.", B, "신고", "갑법 시행령 제1조"),
        unit(f"{B}.A2", "article", "제1조에 따른 서면은 별지 서식을 쓴다.", B, "서식", "갑법 시행령 제2조"),
        unit(f"{C}.A1", "article", "「갑법」 제3조에 따른 신고는 이 법에도 적용한다.", C, "적용", "을법 제1조"),
    ]
    wr(run / "units.jsonl", u)
    wr(run / "laws.jsonl", laws)
    pe = {"rule": "mutatis/1", "run": "x", "status": "decided", "why": None}
    wr(run / "edges.jsonl", [
        ref(f"{A}.A4", f"{A}.A3", surface="제3조"),
        {"src": f"{A}.A4", "kind": "mutatis", "via": "mutatis", "surface": "준용한다", "start": 8, "negated": False,
         "targets": [f"{A}.A3"], "record": pe},
        ref(f"{B}.A1", f"{A}.A3.P1", "parent", "법 제3조"),
        ref(f"{B}.A2", f"{B}.A1", surface="제1조"),
        ref(f"{C}.A1", f"{A}.A3", "ext", "「갑법」 제3조"),
        ref(f"{A}.A3.P2", f"{A}.A3.P1", surface="제1항"),                  # same article: not a dependent
        ref(f"{C}.A1", A, "ext", "「갑법」"),                              # law level
        {"src": f"{A}.A1", "kind": "ref", "via": "internal", "surface": "제9조", "start": 0, "dst": None, "ambiguous": False},
        {"src": f"{A}.A3.P1", "kind": "delegation", "via": "delegation", "surface": "대통령령으로 정하", "to": "대통령령",
         "start": 4, "dst_law": B, "candidates": None, "what": "신고", "record": pe},
    ])
    wr(run / "edges_lawgo_admrule.jsonl", [
        {"type": "admrule_delegation", "kind": "delegation", "via": "lawgo_lsDelegated", "src": f"{A}.A3.P2", "src_level": "unit",
         "title": "신고 방법 고시", "link": "고시로 정한다", "dst_law": "R100", "target_kind": "고시", "status": "decided"}])
    wr(run / "edges_lawgo_ordinance.jsonl", [
        {"type": "ordinance_delegation", "kind": "delegation", "via": "lawgo_lsDelegated", "src": f"{A}.A3", "src_level": "article",
         "title": f"갑 지방 조례 {i}", "link": "조례로", "dst": f"O{i}", "status": "decided"} for i in range(30)])
    wr(run / "terms.jsonl", [
        {"id": f"{A}#갑", "term": "갑", "law_uid": A, "defined_in": f"{A}.A2.I1", "article": f"{A}.A2", "form": "main", "scope": "law",
         "scope_guessed": False, "borrows": False, "definition_text": "\"갑\"이란 사람을 말한다."},
        {"id": f"{A}#을", "term": "을", "law_uid": A, "defined_in": f"{A}.A3.P1", "article": f"{A}.A3", "form": "abbr",
         "scope": "law_after", "scope_guessed": True, "borrows": False, "definition_text": ""}])
    wr(run / "term_uses.jsonl", [{"src": f"{A}.A3.P1", "term_id": f"{A}#갑"}, {"src": f"{A}.A4", "term_id": f"{A}#갑"},
                                 {"src": f"{A}.A3.P2", "term_id": f"{A}#을"}])
    for lw in laws:
        d = {"meta": {"제목": lw["title"]}, "articles": [], "buchik": [], "uid": lw["uid"]}
        if lw["uid"] == C:
            d["buchik"] = [{"promulgation": "제1호,2029.1.1", "articles": [
                {"label": "제1조", "title": "시행일", "text": "이 법은 2030년 1월 1일부터 시행한다."},
                {"label": "제2조", "title": "경과조치", "text": "제1조에 따른 신고는 이 법 시행 전에 한 신고에 대하여도 종전의 규정에 따른다."}]}]
        if lw["uid"] == A:
            d["buchik"] = [{"promulgation": "제2호,2019.1.1", "articles": [
                {"label": "제1조", "title": "시행일", "text": "이 법은 공포한 날부터 시행한다."},
                {"label": "제2조", "title": "신고에 관한 경과조치", "text": "제3조의 개정규정은 이 법 시행 전에 신고한 자에게도 적용한다."},
                {"label": "제3조", "title": "다른 법령의 개정", "text": "제3조를 다음과 같이 한다."},
                {"label": "제4조", "title": "준용", "text": "「을법」 제3조에 따른다."}]}]
        (run / "parsed").mkdir(exist_ok=True)
        (run / "parsed" / f"{lw['uid']}.json").write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    md = ws / "data" / "legalize-kr" / "kr" / "갑법"
    md.mkdir(parents=True)
    (md / "법률.md").write_text("# 갑법\n\n## 제1장\n\n### 제3조(신고)\n\n갑은 신고하여야 한다. "
                               "[2012.1.17 법률 제11203호에 의하여 2011.6.30 헌법재판소에서 위헌결정된 이 조를 삭제함.]\n\n"
                               "### 제4조(준용)\n\n제3조를 준용한다.\n", encoding="utf-8")
    (ws / "data" / "legalize-kr" / "kr" / "갑법" / "시행령.md").write_text("# x\n", encoding="utf-8")
    er = ws / "out" / "runs" / "20260101-000001-extract_rules-tiny"
    wr(er / "mutatis.jsonl", [{"type": "mutatis", "law": A, "article": f"{A}.A4", "unit": f"{A}.A4", "sentence": "제3조를 준용한다. 이 경우 \"갑\"은 \"을\"로 본다.",
                              "scope": "", "targets": [{"uid": f"{A}.A3", "law": "self", "surface": "제3조"}],
                              "substitutions": [["갑", "을"]], "partial": False, "status": "decided", "why": None}])
    laws[1]["file"] = "kr/갑법/시행령.md"
    laws[0]["file"] = "kr/갑법/법률.md"
    wr(run / "laws.jsonl", laws)
    return {"ws": ws, "graph": run, "extract": er, "A": A, "B": B, "C": C}
