# SPDX-License-Identifier: Apache-2.0
"""XK8: deterministic structure baseline against the IR on a small synthetic fixture (no real data, no model)."""
import csv
import json
import runpy
from pathlib import Path

import pytest

from lawlean.survey.structure import baseline

LAW = "L900002"
UNITS = [
    {"uid": f"{LAW}.A1", "kind": "article", "text": "신청인은 30일 이내에 신청하여야 한다."},
    {"uid": f"{LAW}.A2", "kind": "article", "text": "개인정보처리자는 동의를 받은 경우에는 개인정보를 수집할 수 있다. 다만, 제3자에게 제공하는 경우에는 그러하지 아니하다."},
    {"uid": f"{LAW}.A3", "kind": "article", "text": "누구든지 타인의 정보를 훼손하여서는 아니 된다."},
    {"uid": f"{LAW}.A4", "kind": "article", "text": "이 법에서 사용하는 용어의 뜻은 다음과 같다."},
    {"uid": f"{LAW}.A4.I1", "kind": "item", "text": "\"신청인\"이란 신청하는 자를 말한다."},
    {"uid": f"{LAW}.A5", "kind": "article", "text": "위원장은 회의를 소집하여야 한다."},
    {"uid": f"{LAW}.A5.P1", "kind": "paragraph", "text": "위원은 서류를 제출할 수 있다."},
    {"uid": f"{LAW}.A6", "kind": "article", "text": "삭제", "deleted": True},
    {"uid": f"{LAW}.A7", "kind": "article", "text": "영업자는 신고하여야 한다."},
    {"uid": f"{LAW}.A8", "kind": "article", "text": "법인은 성년으로 본다."},
]


def norm(src, kind, **kw):
    return {"id": f"{src}.N1", "src": src, "kind": kind, "vars": ["x"], "subject": "신청(x)", "cond": "신청(x)", "act": "신청(x)", **kw}


def ans(key, norms, skips=(), ok=True, deemings=()):
    part = {"vocab": [], "norms": norms, "sanctions": [], "deemings": list(deemings)} if ok else None
    answer = {"norms": [{"slot": "N1", "skip": s} for s in skips]}
    return {"key": key, "law": LAW, "ok": ok, "answer": answer, "part": part}


ROWS = [
    ans(f"{LAW}.A1", [norm(f"{LAW}.A1", "obligation")]),                                         # agree, nothing else
    ans(f"{LAW}.A2", [norm(f"{LAW}.A2", "permission", cond="개인정보(i) ∧ ∃ d. 동의(d)")]),        # proviso but no exempt: E1
    ans(f"{LAW}.A3", [norm(f"{LAW}.A3", "obligation")]),                                         # prohibition vs obligation: K1
    ans(f"{LAW}.A4", [], ["definition"]),
    ans(f"{LAW}.A5", [norm(f"{LAW}.A5.P1", "permission"), norm(f"{LAW}.A5", "obligation")]),     # P1 and article each own one
    ans(f"{LAW}.A7", []),                                                                        # deontic text, no norm, no skip: U1
    ans(f"{LAW}.A8", [], deemings=[{"id": "D1", "src": f"{LAW}.A8", "as": "성년"}]),              # deeming agrees through the deeming
]


@pytest.fixture
def fixture(tmp_path):
    g, s = tmp_path / "graph", tmp_path / "sym"
    g.mkdir(), s.mkdir()
    (g / "units.jsonl").write_text("\n".join(json.dumps({"law_uid": LAW, **u}, ensure_ascii=False) for u in UNITS), encoding="utf-8")
    (s / "answers.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in ROWS), encoding="utf-8")
    return g, s


def test_split_unit_finds_condition_proviso_and_ending():
    b = baseline.split_unit(UNITS[1]["text"])
    assert b["cond"] == 1 and b["exc"] == "proviso" and b["ending"] == "may"
    assert baseline.split_unit(UNITS[2]["text"])["ending"] == "prohibition"
    assert baseline.split_unit("미성년자를 제외하고 허가를 받은 자는 영업을 할 수 없다.")["exc"] == "excl"
    assert baseline.split_unit(UNITS[3]["text"])["enum"] is True and baseline.split_unit(UNITS[0]["text"])["enum"] is False


def test_rich_condition_ignores_sort_bindings():
    assert not baseline.rich("개인정보(i) ∧ 처리(x,i)")
    assert baseline.rich("개인정보(i) ∧ ∃ d. 동의(d)") and baseline.rich("A(x) ∨ B(x)")
    assert not baseline.rich("⊤") and not baseline.rich(None)


def test_nearest_unit_assigns_items_to_their_paragraph():
    us = {"L1.A5", "L1.A5.P1"}
    assert baseline.nearest_unit("L1.A5.P1.I2.S1", us) == "L1.A5.P1"
    assert baseline.nearest_unit("L1.A5.I2", us) == "L1.A5" and baseline.nearest_unit("L2.A1", us) is None


def test_audit_codes_per_unit(fixture):
    g, s = fixture
    rows = {r["unit"]: r for r in baseline.audit(s, g / "units.jsonl")["units"]}
    assert f"{LAW}.A6" not in rows and f"{LAW}.A4.I1" not in rows                    # deleted; an item is not a 본문/항
    assert rows[f"{LAW}.A1"]["kind"] == "agree" and rows[f"{LAW}.A1"]["codes"] == ""
    a2 = rows[f"{LAW}.A2"]
    assert a2["kind"] == "agree" and a2["exc"] == "text_only" and "E1" in a2["codes"].split() and a2["cond"] == "both"
    assert rows[f"{LAW}.A3"]["kind"] == "disagree" and "K1" in rows[f"{LAW}.A3"]["codes"].split()
    assert rows[f"{LAW}.A4"]["kind"] == "uninformative" and rows[f"{LAW}.A4"]["strong"] == 0
    assert rows[f"{LAW}.A5"]["ir_norms"] == 1 and rows[f"{LAW}.A5.P1"]["ir_norms"] == 1
    assert rows[f"{LAW}.A7"]["codes"] == "U1" and rows[f"{LAW}.A7"]["strong"] == 1
    assert rows[f"{LAW}.A8"]["kind"] == "agree"


def test_unanswered_article_is_counted_but_not_compared(fixture):
    g, s = fixture
    (s / "answers.jsonl").write_text(json.dumps(ROWS[0], ensure_ascii=False), encoding="utf-8")
    units = baseline.audit(s, g / "units.jsonl")["units"]
    assert [u["unit"] for u in units] == [f"{LAW}.A1"]                          # only answered articles are read


def test_summary_and_law_tables(fixture):
    g, s = fixture
    units = baseline.audit(s, g / "units.jsonl")["units"]
    summ = {(r["dimension"], r["value"]): r["n"] for r in baseline.summary_rows(units)}
    assert summ[("kind", "disagree")] == 1 and summ[("kind", "no_norm")] == 1 and summ[("rerun", "candidates")] == 3
    assert summ[("code", "K1 kind_conflict")] == 1 and summ[("code", "U1 no_norm")] == 1
    (law,) = baseline.law_rows(units)
    assert law["units"] == len(units) and law["rerun_candidates"] == 3


def test_script_writes_tables_and_manifest(fixture, tmp_path, monkeypatch):
    from lawlean.quality import runio
    monkeypatch.setattr(runio, "pins", lambda *a, **k: {"legalize-kr": {"pin": "a" * 40}})     # the corpus is not checked out in CI
    g, s = fixture
    spec = Path(__file__).resolve().parents[2] / "scripts" / "structure_baseline.py"
    mod = runpy.run_path(str(spec))
    out = tmp_path / "out"
    assert mod["main"](["--graph", str(g), "--sym", str(s), "--out", str(out), "--laws", LAW]) == 0
    for f in ("units.tsv", "disagreements.tsv", "laws.tsv", "summary.tsv", "rerun_candidates.txt"):
        assert (out / f).exists()
    man = json.loads((out / "survey_manifest.json").read_text(encoding="utf-8"))
    assert {i["file"] for i in man["inputs"]} == {"units.jsonl", "answers.jsonl"}
    assert all(len(i["sha256"]) == 64 for i in man["inputs"]) and man["params"]["laws"] == [LAW]
    assert man["counts"]["rerun_candidates"] == 3
    assert set((out / "rerun_candidates.txt").read_text(encoding="utf-8").split()) == {f"{LAW}.A2", f"{LAW}.A3", f"{LAW}.A7"}
    dis = list(csv.DictReader((out / "disagreements.tsv").open(encoding="utf-8"), delimiter="\t"))
    assert all(r["codes"] for r in dis)
