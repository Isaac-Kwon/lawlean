# SPDX-License-Identifier: Apache-2.0
"""Hand-built IR plus labels against a small fixture law: the expected join, codes and tables."""
import importlib.util
import json
from pathlib import Path

import pytest

from lawlean.annot import corpus, irscore, readings

ROOT = Path(__file__).resolve().parents[2]
LAW = """---
제목: 시험법
법령ID: '000001'
법령구분: 법률
---
# 시험법

##### 제1조 (의무)

**①** 사업자는 30일 이내에 신고하여야 한다.

**②** 누구든지 시설을 훼손하여서는 아니 된다.

**③** 미성년자는 계약을 체결할 수 없다. 다만, 동의가 있으면 그러하지 아니하다.

**④** 장관은 허가를 취소할 수 있다.

##### 제2조 (기타)

**①** 사업자는 자료를 보관하여야 한다.
"""


@pytest.fixture
def ws(tmp_path):
    d = tmp_path / "data" / "legalize-kr" / "kr" / "시험법"
    d.mkdir(parents=True)
    (d / "법률.md").write_text(LAW, encoding="utf-8")
    return tmp_path


def texts(ws):
    return corpus.unit_texts(ws / "data" / "legalize-kr", None, pin_date="2026-01-01")


def label(texts, uid, phrase, codebook, value, source="hs2", copied=None, function=None, bearer=None):
    text = texts[uid][0]
    a = text.index(phrase)
    field = {"hs2-cannot": "label", "hs2c-other": "kind"}.get(codebook, "sense")
    return {"id": f"{source}:{uid}:{a}:{value}", "uid": uid, "start": a, "end": a + len(phrase), "span_text": phrase,
            "text_sha256": corpus.text_sha256(text), "codebook": codebook, "labels": {field: value}, "tier": "silver",
            "facets": {"function": function, "bearer": {"type": bearer, "span": None} if bearer else None},
            "lineage": {"source": source, "copied_from": copied}}


def norm(slot, kind, src, subject="사업자(x)", act="∃ e. 신고(e)", cond="⊤"):
    return {"slot": slot, "kind": kind, "vars": ["x"], "subject": subject, "cond": cond, "act": act, "src": src, "id": f"A1.{slot}"}


def answers(norms_by_slot, skips=()):
    """One accepted row for article 1: slot -> norm, plus skipped slots."""
    slots = ["N1", "N2", "N3", "N4"]
    raw = [{"slot": s, "skip": dict(skips)[s]} if s in dict(skips) else dict(norms_by_slot[s]) for s in slots]
    return {"L000001.A1": {"key": "L000001.A1", "ok": True, "answer": {"norms": raw},
                           "part": {"norms": [norms_by_slot[s] for s in slots if s in norms_by_slot and s not in dict(skips)]}}}


NORMS = {
    "N1": norm("N1", "obligation", "L000001.A1.P1", act="∃ e. 신고(e) ∧ 14일이내(e, e)"),
    "N2": norm("N2", "prohibition", "L000001.A1.P2", subject="장관(x)", act="¬ ∃ e. 훼손(e)"),
    "N3": norm("N3", "prohibition", "L000001.A1.P3", subject="미성년자(x)", act="∃ e. 체결(e)"),
}


def records(t):
    return [
        label(t, "L000001.A1.P1", "신고하여야 한다", "hs5-obligation", "regulated_party_duty", "hs5", function="rule",
              bearer="private_person_or_business"),
        label(t, "L000001.A1.P2", "훼손하여서는 아니 된다", "hs5-prohibition", "universal_conduct_ban", "hs5", function="rule",
              bearer="private_person_or_business"),
        label(t, "L000001.A1.P3", "체결할 수 없다", "hs2-cannot", "no_power", copied="h1"),
        label(t, "L000001.A1.P4", "취소할 수 있다", "hs5-may", "supervisory_or_coercive_power", "hs5", function="rule"),
        label(t, "L000001.A2.P1", "보관하여야 한다", "hs5-obligation", "regulated_party_duty", "hs5", function="rule"),
    ]


def run_score(ws, ans, recs):
    arts, _ = irscore.read_articles(ws / "data" / "legalize-kr", set(ans))
    actors = irscore.load_actors(ROOT / "vocab" / "actors.tsv")
    return irscore.score(recs, readings.load(drafts=True), ans, arts, actors)


def test_slot_spans_are_positions_in_the_unit_text(ws):
    arts, _ = irscore.read_articles(ws / "data" / "legalize-kr", {"L000001.A1"})
    lid, art = arts["L000001.A1"][0]
    spans = irscore.slot_spans(lid, art)
    assert [s["uid"].split(".")[-1] for s in spans] == ["P1", "P2", "P3", "P4"]
    t = texts(ws)
    for s in spans:
        assert t[s["uid"]][0][s["start"]:s["end"]] == s["text"][s["start"]:s["end"]] and s["end"] > s["start"]
    assert spans[2]["text"][spans[2]["start"]:spans[2]["end"]].endswith("수 없다.")


def test_expected_table(ws):
    t = texts(ws)
    res = run_score(ws, answers(NORMS, skips=[("N4", "delegation")]), records(t))
    by = {r["uid"].split(".", 2)[1] + "." + r["uid"].rsplit(".", 1)[1]: r for r in res["clauses"]}
    assert by["A1.P1"]["join"] == "one" and by["A1.P1"]["codes"] == "N1 N2"          # 30일 in the text, 14일 in the IR
    assert by["A1.P1"]["bearer"] == "agree" and by["A1.P1"]["polarity"] == "agree"
    assert set(by["A1.P2"]["codes"].split()) == {"P1", "B1"} and by["A1.P2"]["td6"] == "confirmed"
    assert by["A1.P3"]["codes"] == "K1" and by["A1.P3"]["group"] == "copied" and by["A1.P3"]["table"] == "decided"
    assert by["A1.P4"]["codes"] == "U1" and by["A1.P4"]["join_reason"] == "skip:delegation"
    assert by["A2.P1"]["join_reason"] == "article_not_answered"
    s = irscore.summarise(res)
    assert s["independent"]["join"] == {"none": 2, "one": 2, "several": 0} and s["copied"]["join"]["one"] == 1
    assert s["td6"]["precision"] == 1.0 and s["table_status"] == "decided and draft"
    assert {(r["reading"], r["ir"], r["independent"], r["copied"]) for r in irscore.confusion(res["clauses"])} == {
        ("duty", "obligation", 1, 0), ("prohibition", "prohibition", 1, 0), ("no_power", "prohibition", 0, 1),
        ("power", "skip:delegation", 1, 0)}
    rerun = irscore.rerun(res["clauses"])
    assert [(r["uid"], r["codes"]) for r in rerun] == [("L000001.A1.P2", "P1"), ("L000001.A1.P3", "K1"), ("L000001.A1.P4", "U1")]
    assert all(r["reason"] for r in rerun)


def test_ambiguous_inner_and_changed_text(ws):
    t = texts(ws)
    ans = answers({**NORMS, "N4": norm("N4", "power", "L000001.A1.P4", subject="장관(x)")})
    inner = label(t, "L000001.A1.P1", "30일", "hs2c-other", "time_bound_inability", "hs2c")
    stale = dict(label(t, "L000001.A1.P4", "취소할 수 있다", "hs5-may", "rule_setting", "hs5"), text_sha256="0" * 64)
    res = run_score(ws, ans, [inner, stale])
    got = {r["uid"].rsplit(".", 1)[1]: (r["status"], r["join_reason"]) for r in res["clauses"]}
    assert got == {"P1": ("inner", ""), "P4": ("not_joined", "text_changed")}

    changed = answers(NORMS, skips=[("N4", "delegation")])
    changed["L000001.A1"]["answer"]["norms"].pop()
    res = run_score(ws, changed, records(t)[:1])
    assert res["clauses"][0]["join_reason"] == "slots_changed"


def test_several_candidates_are_not_scored(ws):
    t = texts(ws)
    text = t["L000001.A1.P3"][0]
    wide = label(t, "L000001.A1.P3", text, "hs2-cannot", "no_power")
    ans = answers({**NORMS, "N4": norm("N4", "power", "L000001.A1.P4")})
    arts, _ = irscore.read_articles(ws / "data" / "legalize-kr", set(ans))
    entries, usable = irscore.index_article(ans["L000001.A1"], arts["L000001.A1"])
    assert usable
    two = [dict(entries[2]), dict(entries[2], slot="N9")]
    orig = irscore.index_article
    irscore.index_article = lambda row, inst: (two, True)
    try:
        res = run_score(ws, ans, [wide])
    finally:
        irscore.index_article = orig
    assert res["clauses"][0]["join"] == "several" and res["clauses"][0]["status"] == "ambiguous"


def test_proviso_sentence_has_no_slot(ws):
    t = texts(ws)
    rec = label(t, "L000001.A1.P3", "그러하지 아니하다", "hs5-negation", "non_application", "hs5")
    rec["sentence_span"] = [t["L000001.A1.P3"][0].index("다만"), len(t["L000001.A1.P3"][0])]
    res = run_score(ws, answers({**NORMS, "N4": norm("N4", "power", "L000001.A1.P4")}), [rec])
    assert res["clauses"][0]["join_reason"] == "proviso" and res["clauses"][0]["join"] == "none"


def test_list_lead_in_has_its_norms_on_the_items(ws):
    law = ws / "data" / "legalize-kr" / "kr" / "시험법" / "법률.md"
    law.write_text(LAW + "\n##### 제3조 (금지)\n\n**①** 누구든지 다음 각 호의 행위를 하여서는 아니 된다.\n  1\\. 영업 행위\n  2\\. 설치 행위\n",
                   encoding="utf-8")
    t = texts(ws)
    rec = label(t, "L000001.A3.P1", "하여서는 아니 된다", "hs5-prohibition", "universal_conduct_ban", "hs5")
    arts, _ = irscore.read_articles(ws / "data" / "legalize-kr", {"L000001.A3"})
    spans = irscore.slot_spans(*arts["L000001.A3"][0])
    assert [s["uid"] for s in spans] == ["L000001.A3.P1.I1", "L000001.A3.P1.I2"]
    norms = [norm(s["slot"], "prohibition", s["uid"]) for s in spans]
    ans = {"L000001.A3": {"key": "L000001.A3", "ok": True, "answer": {"norms": norms}, "part": {"norms": norms}}}
    res = run_score(ws, ans, [rec])
    assert res["clauses"][0]["join_reason"] == "norms_in_list_items"


def test_wording_negation():
    assert irscore.text_negated("하지 아니하여야 한다") and irscore.text_negated("아니할 수 없다")
    assert not irscore.text_negated("하여서는 아니 된다") and not irscore.text_negated("할 수 없다")


def test_command_asks_for_drafts_and_writes_the_files(ws, tmp_path, monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location("annot_irscore", ROOT / "scripts" / "annot_irscore.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(ws))
    sym = tmp_path / "sym"
    sym.mkdir()
    ans = answers(NORMS, skips=[("N4", "delegation")])
    (sym / "answers.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in ans.values()), encoding="utf-8")
    store = tmp_path / "records.jsonl"
    store.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records(texts(ws))), encoding="utf-8")
    argv = ["--sym", str(sym), "--store", str(store), "--out-dir", str(tmp_path / "out1"), "--plain", "--workers", "1"]
    assert mod.main(argv) == 0                                           # decided rows only
    assert "--drafts" in capsys.readouterr().err
    part = json.loads((tmp_path / "out1" / "summary.json").read_text(encoding="utf-8"))
    assert part["rows_not_compared"]["draft_row"] == 3 and part["table_status"] == "decided"
    assert mod.main(argv + ["--drafts"]) == 0
    for name in mod.OUTPUTS:
        assert (tmp_path / "out1" / name).is_file()
    assert "review candidates" in (tmp_path / "out1" / "summary.md").read_text(encoding="utf-8")
