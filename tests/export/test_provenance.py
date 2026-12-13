# SPDX-License-Identifier: Apache-2.0
"""Provenance, lineage and rule-made records of the export (export.md §8)."""
from __future__ import annotations

import json

import pytest

from lawlean.export import provenance
from lawlean.export.build import export
from lawlean.export.serial import ExportError
from lawlean.export.sources import assign, open_run
from test_export import A, COMMIT, TEXT, data, jsonl  # noqa: F401  (data is a fixture)

RID = "20261212-000000-{}-0001"


def _rows(dest, rel):
    return [json.loads(x) for x in (dest / rel).read_text(encoding="utf-8").splitlines()]


def _sym_run(data):
    """Turn the fixture's answers into the form of a recovered batch run: the model on the answered row, the
    accepted row written by the recheck without it."""
    first, = [r for r in _rows(data, "answers.jsonl") if r["ok"]]
    llm = dict(first, ok=False, model="model-x", bcid="0:r0_1", out_tok=7, recovered="confirmed", part=None)
    again = {k: first[k] for k in ("key", "law", "answer", "part")} | {"ok": True, "final": True, "try": "recheck"}
    jsonl(data / "answers.jsonl", [llm, again])
    (data / "batches").mkdir()
    jsonl(data / "batches" / "msgbatch_1.jsonl", [{"custom_id": "r0_1", "result": {"message": {
        "id": "msg_1", "stop_reason": "end_turn", "usage": {"input_tokens": 3, "output_tokens": 7}}}}])


def _check(tmp_path, name, files):
    d = tmp_path / name
    d.mkdir()
    for f, rows in files.items():
        if f.endswith(".jsonl"):
            jsonl(d / f, rows)
        else:
            (d / f).write_text(json.dumps(rows, ensure_ascii=False), encoding="utf-8")
    return d


def _export(data, dest, *extra):
    specs = [f"{data}@{RID.format('legacy')}"] + [f"{d}@{RID.format(d.name)}" for d in extra]
    export(dest, assign([open_run(s, data.parent) for s in specs]), None, COMMIT, publish=True)


def test_model_is_taken_from_the_answer_and_lineage_is_written(data, tmp_path):
    _sym_run(data)
    gate = _check(tmp_path, "gate", {
        "gate_precision.json": {},
        "answers.jsonl": [{"key": f"{A}.A2", "bcid": "0:r0_1", "out_tok": 7, "gate": "fail", "checks": {"slots": "fail"}}],
        "articles.jsonl": [{"key": f"{A}.A2", "n_answers": 1}]})
    rules = _check(tmp_path, "rules", {
        "sanctions.jsonl": [{"type": "sanction", "rule": "sanction/1", "unit": f"{A}.A2", "status": "decided",
                             "head_sentence": TEXT, "condition": "동의를 받아야",
                             "breach": {"status": "decided", "refs": [{"uid": f"{A}.A2", "surface": "제2조"}]}}],
        "sanction_differences.jsonl": []})
    dest = tmp_path / "out"
    _export(data, dest, gate, rules)
    rec, = _rows(dest, f"laws/{A}/sym.jsonl")
    assert rec["model"] == "model-x" and rec["method"] == "model"
    line, = _rows(dest, f"laws/{A}/lineage.jsonl")
    assert line["accepted_by"] == "recheck" and line["batch"] == "msgbatch_1" and line["in_tok"] == 3
    assert line["gate"]["checks"] == {"slots": "fail"} and line["vocab_dropped"] == []
    rule, = _rows(dest, f"laws/{A}/rules.jsonl")
    assert rule["condition_span"] == [5, 12] and rule["span"] == [0, len(TEXT)]
    assert rule["breach"] == {"status": "decided", "refs": [f"{A}.A2"]}
    assert TEXT not in (dest / f"laws/{A}/rules.jsonl").read_text(encoding="utf-8")
    prov = json.loads((dest / "provenance.json").read_text(encoding="utf-8"))
    model = prov["activities"]["sym_model"]
    assert model["model"] == ["model-x"] and model["prompt_hash"] is None and model["code_commit"] is None
    assert "gate" in prov["chains"]["sym"] and "rules" in prov["chains"]["rule"]
    assert "review" not in json.dumps(prov)


def test_unrecorded_model_stays_empty_and_a_foreign_gate_is_refused(data, tmp_path):
    dest = tmp_path / "out"
    jsonl(data / "answers.jsonl", [dict(_rows(data, "answers.jsonl")[0], model=None)])
    _export(data, dest)
    assert _rows(dest, f"laws/{A}/sym.jsonl")[0]["model"] == ""
    gate = _check(tmp_path, "gate", {"gate_precision.json": {}, "answers.jsonl": [], "articles.jsonl": []})
    with pytest.raises(ExportError):
        _export(data, tmp_path / "other", gate)


def test_authored_reads_only_model_trailers(tmp_path):
    import subprocess

    def git(*args):
        subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args], cwd=tmp_path,
                       check=True, capture_output=True)

    git("init", "-q")
    (tmp_path / "words.json").write_text("{}", encoding="utf-8")
    git("add", "words.json")
    git("commit", "-q", "-m", "add", "-m", "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>\nCo-Authored-By: Some One <s@example.invalid>")
    who = provenance.authored(tmp_path, "words.json")
    assert who["model"] == ["Claude Opus 5.5"] and len(who["commits"]) == 1
    assert provenance.authored(tmp_path, "absent.json")["model"] is None
