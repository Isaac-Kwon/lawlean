# SPDX-License-Identifier: Apache-2.0
"""The label gate over a small fixture law: the rerun list with reasons, the draft opt-in, and that it is off by default."""
import hashlib
import importlib.util
import json
from pathlib import Path

import pytest

from lawlean.annot import corpus, readings, store
from lawlean.lean import symgate, transdefects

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

**③** 미성년자는 계약을 체결할 수 없다.
"""


@pytest.fixture
def ws(tmp_path):
    d = tmp_path / "data" / "legalize-kr" / "kr" / "시험법"
    d.mkdir(parents=True)
    (d / "법률.md").write_text(LAW, encoding="utf-8")
    texts = corpus.unit_texts(tmp_path / "data" / "legalize-kr", None, pin_date="2026-01-01")

    def label(uid, phrase, codebook, value):
        text = texts[uid][0]
        a = text.index(phrase)
        field = {"hs2-cannot": "label"}.get(codebook, "sense")
        return {"id": f"x:{uid}:{value}", "uid": uid, "start": a, "end": a + len(phrase), "span_text": phrase,
                "text_sha256": corpus.text_sha256(text), "codebook": codebook, "labels": {field: value}, "tier": "silver",
                "facets": {"function": "rule", "bearer": {"type": "private_person_or_business", "span": None}},
                "lineage": {"source": "hs5", "copied_from": None}}

    records = tmp_path / "records.jsonl"
    records.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in [
        label("L000001.A1.P1", "신고하여야 한다", "hs5-obligation", "regulated_party_duty"),
        label("L000001.A1.P2", "훼손하여서는 아니 된다", "hs5-prohibition", "universal_conduct_ban"),
        label("L000001.A1.P3", "체결할 수 없다", "hs2-cannot", "no_power")]), encoding="utf-8")

    def norm(slot, kind, subject="사업자(x)", act="∃ e. 신고(e)"):
        return {"slot": slot, "kind": kind, "vars": ["x"], "subject": subject, "cond": "⊤", "act": act,
                "src": f"L000001.A1.P{slot[1]}", "id": f"A1.{slot}"}
    norms = [norm("N1", "obligation", act="∃ e. 신고(e) ∧ 30일이내(e, e)"),
             norm("N2", "prohibition", act="¬ ∃ e. 훼손(e)"), norm("N3", "prohibition", "미성년자(x)", "¬ ∃ e. 체결(e)")]
    sym = tmp_path / "sym"
    sym.mkdir()
    row = {"key": "L000001.A1", "law": "L000001", "ok": True, "answer": {"norms": norms}, "part": {"norms": norms}}
    (sym / "answers.jsonl").write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    return {"root": tmp_path, "repo": tmp_path / "data" / "legalize-kr", "records": records, "sym": sym, "norms": norms}


def test_rerun_list_has_a_reason_per_unit(ws, tmp_path):
    res, _ = symgate.score(ws["sym"], ws["records"], readings.load(drafts=True), ws["repo"])
    rerun = symgate.rerun_list(res["clauses"])
    assert [(r["uid"], r["codes"]) for r in rerun] == [("L000001.A1.P2", "P1"), ("L000001.A1.P3", "K1 P1")]
    assert all("N" in r["reason"] and r["tier"] == "silver" for r in rerun)
    assert symgate.rerun_list(res["clauses"], ("N1", "N2", "B1")) == []
    summary = symgate.write_gate(tmp_path, res, tuple(symgate.irscore.CODES))
    assert summary["units_to_rerun"] == 2 and "not errors" in summary["note"]
    assert (tmp_path / "gate_rerun.tsv").read_text(encoding="utf-8").count("\n") == 3


def test_readings_need_the_draft_opt_in(ws):
    """Without the opt-in only the decided row (hs2-cannot/no_power) gives a reading."""
    assert symgate.norm_readings(ws["sym"], ws["records"], repo=ws["repo"]) == {"L000001.A1.N3": "no_power"}
    got = symgate.norm_readings(ws["sym"], ws["records"], drafts=True, repo=ws["repo"])
    assert got == {"L000001.A1.N1": "duty", "L000001.A1.N2": "prohibition", "L000001.A1.N3": "no_power"}


def test_check_without_opt_in_compares_decided_rows_only(ws, tmp_path, monkeypatch):
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(ws["root"]))
    a = symgate.parser().parse_args(["check", "--sym", str(ws["sym"]), "--store", str(ws["records"]),
                                     "--dest", str(tmp_path / "gate"), "--plain", "--workers", "1"])
    assert a.fn(a) == 0
    s = json.loads((tmp_path / "gate" / "gate_summary.json").read_text(encoding="utf-8"))
    assert s["table_status"] == "decided" and s["compared"] == 1
    assert s["rows_not_compared"] == {"draft_row": 2, "needs_owner": 0}


def test_off_by_default(ws):
    """The sym run's validation and the translation-defect run give the same result with and without label files."""
    spec = importlib.util.spec_from_file_location("sym_trial_gate", ROOT / "scripts" / "sym_trial.py")
    trial = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(trial)
    slots = [{"slot": f"N{i}", "unit": f"L000001.A1.P{i}"} for i in (1, 2, 3)]
    accepted = {"norms": [], "sanctions": [], "deemings": []}
    _, errors = trial.check({"norms": ws["norms"]}, "L000001.A1", slots, [], "L000001", accepted, require_axes=False)
    assert errors == []                                                # the label conflicts are not validation errors
    before = hashlib.sha256((ws["sym"] / "answers.jsonl").read_bytes()).hexdigest()
    rows, _ = transdefects.status_rows({"L000001": {"law": "L000001", "vocab": [], "norms": ws["norms"]}})
    assert [r["classes"].get("TD6", 0) for r in sorted(rows, key=lambda r: r["norm"])] == [0, 1, 1]
    assert hashlib.sha256((ws["sym"] / "answers.jsonl").read_bytes()).hexdigest() == before


def test_store_path_is_a_run_or_a_file(ws):
    assert symgate._records_file(ws["records"]) == ws["records"]
    assert symgate._records_file(ws["root"]) == ws["root"] / store.RECORDS


@pytest.mark.parametrize("cmd", ["check", "account"])
def test_a_run_with_a_manifest(ws, cmd, monkeypatch):
    """Without --dest a run is made. The workspace here does not hold the checkout, so its tables go to the params."""
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(ws["root"]))
    monkeypatch.setattr(symgate.runio, "pins", lambda *a, **k: {"legalize-kr": {"pin": "0" * 40, "head_matches_pin": True}})
    extra = ["--store", str(ws["records"]), "--drafts"] if cmd == "check" else []
    a = symgate.parser().parse_args([cmd, "--sym", str(ws["sym"]), "--plain", "--workers", "1", *extra])
    assert a.fn(a) == 0
    run = next((ws["root"] / "out" / "runs").iterdir())
    man = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    assert man["status"] == "succeeded" and man["stage"]["id"] == {"check": "sym_gate", "account": "sym_account"}[cmd]
    assert all((run / o["path"]).is_file() for o in man["outputs"])
    assert "sym/answers.jsonl" in [i["file"] for i in man["inputs"]]
    if cmd == "check":
        assert {x["name"] for x in man["params"]["outside_inputs"]} == {"readings.tsv", "readings_review.tsv", "actors.tsv"}
