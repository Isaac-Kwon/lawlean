# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import json

from lawlean_ml import gate_run, runs


def test_pin_excluded_and_suspects(tmp_path):
    batch, pin, run = tmp_path / "a.jsonl", tmp_path / "b.jsonl", tmp_path / "run"
    runs.write_jsonl(batch, [{"uid": "L1", "mst": 1}, {"uid": "L2", "mst": 2}, {"uid": "L3", "mst": 3}])
    runs.write_jsonl(pin, [{"uid": "L1", "mst": 1}, {"uid": "L2", "mst": 9}])
    assert gate_run.pin_excluded(batch, pin) == {"L2", "L3"}
    run.mkdir()
    head = "batch\tcustom_id\trun\tused\thow\tmismatch\n"
    (run / "mismatches.tsv").write_text(head + "b\tr0_1\tx\tL1.A1\tindex\todd\nb\tr0_2\tx\t\tunmapped\t\n", encoding="utf-8")
    assert gate_run.mapping_suspects(run) == {("b", "r0_1")}


def test_attribute():
    users = {"기호": {"L1.A2"}}
    known = {"L1.A1", "L1.A2", "L1.A3"}
    assert gate_run.attribute({"at": "L1.A1.N1"}, "L1", users, {}, known) == {"L1.A1"}
    assert gate_run.attribute({"at": "기호"}, "L1", users, {}, known) == {"L1.A2"}
    assert gate_run.attribute({"at": "위임"}, "L1", users, {"위임": "L1.A3.P1"}, known) == {"L1.A3"}


def test_manifest_has_no_paths(tmp_path):
    run = runs.new_run(tmp_path, "x")
    (run / "a.txt").write_text("a", encoding="utf-8")
    runs.write_manifest(run, "x", [runs.input_ref(run / "a.txt", "a")], {})
    text = (run / "manifest.json").read_text(encoding="utf-8")
    assert str(tmp_path) not in text and tmp_path.name not in text
    assert json.loads(text)["outputs"][0]["path"] == "a.txt"
