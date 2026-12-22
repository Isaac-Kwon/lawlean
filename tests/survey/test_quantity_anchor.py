# SPDX-License-Identifier: Apache-2.0
"""XK6 step 1 and XK9: numeric anchor check and translation status on a small fixture (no real data, no model)."""
import csv
import json
import runpy
import sys
from pathlib import Path

import pytest

from lawlean.survey.quantities import anchor

LAW = "L900001"
UNITS = [
    {"uid": f"{LAW}.A1", "text": "신청인은 처분이 있은 날부터 30일 이내에 신청하여야 한다."},
    {"uid": f"{LAW}.A2", "text": "임기는 3년으로 하고 재적위원 3분의 2 이상의 찬성으로 의결한다."},
    {"uid": f"{LAW}.A3", "text": "이 법에서 사용하는 용어의 뜻은 다음과 같다."},
    {"uid": f"{LAW}.A4", "text": "필요한 사항은 대통령령으로 정한다."},
    {"uid": f"{LAW}.A5", "text": "위원장은 7일 전까지 소집한다."},
    {"uid": f"{LAW}.A6", "text": "삭제", "deleted": True},
]
VOCAB = [{"name": "30일이내", "arity": 2, "kind": "timely"}, {"name": "임기3년", "arity": 1, "kind": "prim"},
         {"name": "신청", "arity": 1, "kind": "prim"}, {"name": "소집", "arity": 1, "kind": "prim"},
         {"name": "재량", "arity": 1, "kind": "ot", "phrase": "필요한"}]


def norm(art, **kw):
    return {"id": f"{art}.N1", "src": f"{LAW}.{art}", "kind": "obligation", "vars": ["x", "a"],
            "subject": "신청(x)", "cond": "신청(a)", "act": "신청(x)", **kw}


def ans(key, norms, skips=(), ok=True):
    part = {"vocab": [], "norms": norms, "sanctions": [], "deemings": []} if ok else None
    answer = {"norms": [{"slot": "N1", "skip": s} for s in skips] + [{"slot": "N2", "kind": "obligation"} for _ in norms]}
    return {"key": key, "law": LAW, "ok": ok, "answer": answer, "part": part}


ROWS = [
    ans(f"{LAW}.A1", [norm("A1", act="∃ e. 신청(e) ∧ 30일이내(x, e)")]),                  # number in both
    ans(f"{LAW}.A2", [norm("A2", subject="임기3년(x)", cond="신청(x)", act="신청(x)")]),    # 3년 in IR, 2/3 only in text
    ans(f"{LAW}.A3", [], ["definition"]),
    ans(f"{LAW}.A4", [], ["delegation"]),
    ans(f"{LAW}.A5", [norm("A5", act="∃ e. 소집(e)", cond="재량(x)")]),                    # 7일 전까지 only in text; ot symbol
    ans(f"{LAW}.A7", [], ok=False),                                                        # not accepted: unsplit
]
ROWS[0]["part"]["vocab"] = [VOCAB[0], VOCAB[2]]
ROWS[1]["part"]["vocab"] = [VOCAB[1]]
ROWS[4]["part"]["vocab"] = [VOCAB[3], VOCAB[4]]


@pytest.fixture
def fixture(tmp_path):
    g, s = tmp_path / "graph", tmp_path / "sym"
    g.mkdir(), s.mkdir()
    (g / "units.jsonl").write_text("\n".join(json.dumps({"kind": "article", **u}, ensure_ascii=False) for u in UNITS), encoding="utf-8")
    with (g / "law_nodes.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["id", "parent"])
        w.writerow([LAW, LAW])
    (s / "answers.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in ROWS), encoding="utf-8")
    return g, s


def test_audit_per_unit(fixture):
    g, s = fixture
    res = anchor.audit(s, g / "units.jsonl", g / "law_nodes.csv")
    assert not res["errors"]
    u = {r["unit"]: r for r in res["units"]}
    a1 = u[f"{LAW}.A1"]
    assert (a1["text_numbers"], a1["both"], a1["text_only"], a1["ir_only"], a1["status"]) == (1, 1, 0, 0, "typed")
    assert a1["coverage"] == "1.000"
    a2 = u[f"{LAW}.A2"]                              # 3년 never occurs in the text; the text has 3년 and 2/3 : both here
    assert a2["status"] == "typed" and a2["text_only"] == 1 and a2["both"] == 1 and "ratio" in a2["text_only_values"]
    assert u[f"{LAW}.A3"]["status"] == "skipped" and u[f"{LAW}.A3"]["skip_kind"] == "definition"
    assert u[f"{LAW}.A4"]["skip_kind"] == "delegation"
    a5 = u[f"{LAW}.A5"]
    assert a5["status"] == "opaque" and a5["text_only"] == 1 and a5["ir_numbers"] == 0
    assert u[f"{LAW}.A7"]["status"] == "unsplit"


def test_ir_only_number(fixture, tmp_path):
    g, s = fixture
    rows = [r for r in ROWS if r["key"] == f"{LAW}.A3"]
    rows[0] = {**rows[0], "part": {"vocab": [VOCAB[1]], "norms": [norm("A3", subject="임기3년(x)")], "sanctions": [],
                                   "deemings": []}, "answer": {"norms": [{"slot": "N1", "kind": "obligation"}]}}
    (s / "answers.jsonl").write_text(json.dumps(rows[0], ensure_ascii=False), encoding="utf-8")
    res = anchor.audit(s, g / "units.jsonl", g / "law_nodes.csv")
    (r,) = res["units"]
    assert r["ir_only"] == 1 and r["text_numbers"] == 0 and r["coverage"] == "" and r["status"] == "typed"


def test_law_and_status_tables(fixture):
    g, s = fixture
    units = anchor.audit(s, g / "units.jsonl", g / "law_nodes.csv")["units"]
    (law,) = anchor.law_rows(units)
    assert law["units"] == 6 and law["typed"] == 2 and law["opaque"] == 1 and law["skipped"] == 2 and law["unsplit"] == 1
    assert law["units_with_numbers"] == 3 and law["units_fully_anchored"] == 1
    st = {(r["status"], r["numeric_anchor"]): r["units"] for r in anchor.status_rows(units)}
    assert st[("typed", "full")] == 1 and st[("typed", "partial")] == 1 and st[("skipped(definition)", "no_numbers")] == 1
    assert st[("opaque", "none")] == 1


def test_a_value_is_matched_without_its_comparison_and_metadata():
    t = anchor.keys_of(anchor.text_values("처분이 있은 날부터 30일 이내"))
    i = anchor.keys_of(anchor.text_values("30일"))
    assert t.keys() == i.keys()
    assert anchor.keys_of(anchor.text_values("7일 전까지")).keys() == anchor.keys_of(anchor.text_values("7일")).keys()


@pytest.mark.parametrize("cmd", ["anchor", "status"])
def test_script_writes_tables_and_manifest(fixture, tmp_path, cmd, monkeypatch):
    from lawlean.quality import runio
    # no corpus checkout here (CI): the manifest's corpus pins are stubbed as in test_survey_view
    monkeypatch.setattr(runio, "pins", lambda data, names=(), lock=None:
                        {n: {"pin": "0" * 40, "head": "0" * 40, "head_matches_pin": True} for n in names})
    g, s = fixture
    spec = Path(__file__).resolve().parents[2] / "scripts" / "quantity_anchor.py"
    mod = runpy.run_path(str(spec))
    out = tmp_path / "out"
    assert mod["main"]([cmd, "--graph", str(g), "--sym", str(s), "--out", str(out)]) == 0
    assert (out / "units.tsv").exists() and (out / "laws.tsv").exists()
    assert (out / "status.tsv").exists() == (cmd == "status")
    man = json.loads((out / "survey_manifest.json").read_text(encoding="utf-8"))
    assert {i["file"] for i in man["inputs"]} == {"units.jsonl", "law_nodes.csv", "answers.jsonl"}
    assert all(len(i["sha256"]) == 64 for i in man["inputs"]) and man["params"]["command"].endswith(cmd)
    assert man["counts"]["units"] == 6 and man["counts"]["status_unsplit"] == 1
    rows = list(csv.DictReader((out / "units.tsv").open(encoding="utf-8"), delimiter="\t"))
    assert len(rows) == 6


def test_ir_side_uses_the_typed_emitter_and_reports_agree():
    doc = {"law": LAW, "name": "sym run",
           "vocab": [{"name": "7일전까지", "arity": 2, "kind": "prim"}, {"name": "통지", "arity": 1, "kind": "prim"},
                     {"name": "회의", "arity": 1, "kind": "prim"}],
           "norms": [{"id": "N1", "src": f"{LAW}.A5", "kind": "obligation", "vars": ["a", "e"], "subject": "회의(a)",
                      "cond": "회의(a)", "act": "∃ e. 통지(e) ∧ 7일전까지(a, e)"}], "sanctions": [], "deemings": []}
    with_text = anchor.ir_side(LAW, doc, {f"{LAW}.A5": "회의 개최 7일 전까지 통지하여야 한다."})
    assert with_text["agree"] == {f"{LAW}.A5": {"lead": 1}}
    assert anchor.ir_side(LAW, doc)["agree"] == {}                 # without the text there is nothing to compare
