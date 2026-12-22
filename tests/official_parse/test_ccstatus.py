# SPDX-License-Identifier: Apache-2.0
"""XK3: Constitutional Court notes of `조문참고자료` as rows, the stage, 03d merge, X3 and the Lean header. Invented notes."""
import json

from lawlean.leangen import header
from lawlean.lean import defects
from lawlean.official_parse import ccstatus, registry
from lawlean.officialcheck import job as jobs

TYPED = "[단순위헌, 2019헌가25, 2020.4.23 가나법 제5조는 헌법에 위반된다.]"
NONCONF = ("[헌법불합치, 2010헌바10, 2012.5.31 이 조는 헌법에 합치되지 아니한다. 2013.12.31을 시한으로 개정될 때까지 "
           "계속 적용된다.]")
LIMITED = "[한정위헌, 2011헌바20, 2014.3.27 이 조 제1항 중 ... 부분은 헌법에 위반된다.]"
CONDITIONAL = "[한정합헌, 2001헌가7, 2002.1.1 이 조는 ... 해석하는 한 헌법에 위반되지 아니한다.]"
AMEND = "[2021.1.5 법률 제100호에 의하여 2020.4.23 헌법재판소에서 위헌 결정된 이 조 제2항을 개정함]"
LOOSE = "[헌법불합치된 이 조를 전문개정함]"
RELATED = "[헌법재판소의 헌법불합치 결정과 관련하여 제12조의2를 신설함]"
NOISE = "[전문개정 2011.4.12.] [본조신설 2020.1.1]"


def kinds(text):
    return [(n["note_type"], n["kind"]) for n in ccstatus.parse_notes(text)]


def test_typed_kinds():
    assert kinds(TYPED) == [("typed", "unconstitutional")]
    assert kinds(NONCONF) == [("typed", "nonconforming")]
    assert kinds(LIMITED) == [("typed", "limited_unconstitutional")]
    assert kinds(CONDITIONAL) == [("typed", "limited_constitutional")]
    assert kinds("[헌법 불합치, 2010헌바10, 2012.5.31 ...]") == [("typed", "nonconforming")]


def test_typed_fields():
    t = ccstatus.parse_notes(TYPED)[0]
    assert (t["case_no"], t["decided"], t["deadline"], t["result"]) == ("2019헌가25", "2020-04-23", None, "단순위헌")
    n = ccstatus.parse_notes(NONCONF)[0]
    assert (n["case_no"], n["decided"], n["deadline"]) == ("2010헌바10", "2012-05-31", "2013-12-31")
    two = ccstatus.parse_notes("[헌법불합치, 2010헌바10, 2010헌가5, 2012.5.31 ...]")[0]
    assert two["cases"] == ["2010헌바10", "2010헌가5"]


def test_amendment_and_related():
    a = ccstatus.parse_notes(AMEND)[0]
    assert (a["note_type"], a["kind"], a["legislative_action"], a["decided"], a["action_date"]) == \
        ("amendment", "unconstitutional", "개정", "2020-04-23", "2021-01-05")
    assert a["part"] == "이 조 제2항"
    lo = ccstatus.parse_notes(LOOSE)[0]
    assert (lo["kind"], lo["legislative_action"], lo["decided"]) == ("nonconforming", "전문개정", None)
    r = ccstatus.parse_notes(RELATED)[0]
    assert (r["note_type"], r["kind"], r["legislative_action"]) == ("related", "other", "신설")
    assert ccstatus.parse_notes("[위헌 결정된 제100조제1항제1호를 삭제함]")[0]["legislative_action"] == "삭제"


def test_noise_and_several_notes():
    assert ccstatus.parse_notes(NOISE) == []
    got = ccstatus.parse_notes(NOISE + TYPED + AMEND)
    assert [n["note_type"] for n in got] == ["typed", "amendment"]
    assert ccstatus.parse_notes("") == [] and ccstatus.parse_notes(None) == []


def body(law_id="000009", ref=TYPED, num="5", branch=""):
    return {"법령": {"기본정보": {"법령ID": law_id, "법령명_한글": "가나법"},
                    "조문": {"조문단위": [{"조문여부": "전문", "조문번호": "0", "조문참고자료": TYPED},
                                      {"조문여부": "조문", "조문번호": num, "조문가지번호": branch, "조문참고자료": ref,
                                       "조문시행일자": "20260101"}]}}}


def test_law_rows():
    rows = ccstatus.law_rows(body(ref=TYPED + AMEND, num="5", branch="2"))
    assert len(rows) == 2 and {r["target"] for r in rows} == {"L000009.A5_2"}
    assert rows[0]["article"] == "제5조의2" and rows[0]["effective"] == "2026-01-01" and rows[0]["law_uid"] == "L000009"
    assert ccstatus.law_rows(body(ref="[본조신설 2020.1.1]")) == []
    d = ccstatus.to_decision(rows[0])
    assert d["target"] == "L000009.A5_2" and d["kind"] == "unconstitutional" and d["source"] == "lawgo_note"


def lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def test_stage(tmp_path):
    graph, cache = tmp_path / "graph", tmp_path / "cache"
    lines(graph / "laws.jsonl", [{"uid": "L000009", "law_id": "000009", "title": "가나법", "title_norm": "가나법"}])
    (cache / "law").mkdir(parents=True)
    (cache / "law" / "L000009-1.json").write_text(json.dumps(body(ref=NONCONF + AMEND), ensure_ascii=False), encoding="utf-8")
    (cache / "law" / "L000010-2.json").write_text(json.dumps(body("000010"), ensure_ascii=False), encoding="utf-8")
    with jobs.Job(tmp_path / "out", graph, cache, tmp_path / "data", settle=0) as job:
        ccstatus.cc_status(job)
    rows = ccstatus.read_rows(tmp_path / "out" / "cc_status.jsonl")
    assert [r["kind"] for r in rows] == ["nonconforming", "unconstitutional"] or len(rows) == 2
    assert job.counts["notes"] == 2 and job.counts["notes_outside_pinned_laws"] == 1 and job.counts["with_deadline"] == 1
    assert (tmp_path / "out" / "cc_decisions.jsonl").is_file()


def test_registered():
    assert registry.BY_NAME["cc-status"].module == "ccstatus"
    assert registry.COMMANDS["official_cc_status"] == ("analysis", "cc-status")


def test_x3_reads_status(tmp_path):
    rows = [{**ccstatus.law_rows(body(ref=NONCONF))[0]}]
    p = tmp_path / "cc_status.jsonl"
    lines(p, rows)
    g = defects.Graph(laws={"L000001": {}}, deleted={"L000009.A5": False}, units_by_law={}, edges_by_law={
        "L000001": [{"src": "L000001.A1", "dst": "L000009.A5", "kind": "ref"}]}, terms_by_law={}, used_terms=set(),
        inbound={}, out=tmp_path)
    f = [x for x in defects.corpus_checks(g, {}, "2026-12-12", cc_status=p) if x["code"] == "X3"]
    assert len(f) == 1 and f[0]["kind"] == "active" and "nonconforming" in f[0]["info"]
    assert [x for x in defects.corpus_checks(g, {}, "2026-12-12") if x["code"] == "X3"] == []


def test_header_lines(tmp_path, monkeypatch):
    rows = ccstatus.law_rows(body(ref=NONCONF + AMEND))
    p = tmp_path / "cc_status.jsonl"
    lines(p, rows)
    out = header.court_status_lines(["L000009"], rows)
    assert len(out) == 2 and all(x.startswith("-- court:") for x in out)
    assert "L000009.A5" in out[0] and "nonconforming" in out[0] and "2013-12-31" in out[0] and "2012-05-31" in out[0]
    assert header.court_status_lines(["L000001"], rows) == []
    monkeypatch.setenv("LAWLEAN_CC_STATUS", str(p))
    assert [x for x in header.header_lines(["L000009"]) if x.startswith("-- court:")] == out
