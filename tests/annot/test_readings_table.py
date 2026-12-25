# SPDX-License-Identifier: Apache-2.0
import json

import pytest

from lawlean.annot import readings, record


def rec(codebook, value, source="hs2"):
    field = record.codebooks()[codebook]["label_field"]
    return {"codebook": codebook, "labels": {field: value}, "lineage": {"source": source}}


def test_shipped_table_covers_every_codebook_value_and_is_draft():
    table = readings.load(drafts=True)
    keys = {(c, v) for c, cb in record.codebooks().items() for v in cb["values"]}
    assert {(r["codebook"], r["label"]) for r in table.rows} == keys
    assert len(table.rows) == len(keys) and table.drafts == len(keys)


def test_drafts_need_opt_in():
    with pytest.raises(readings.DraftError):
        readings.load()


def test_no_forced_value_and_decisions():
    t = readings.load(drafts=True)
    for key in (("hs2-cannot", "mixed"), ("hs2-cannot", "other"), ("hs2c-other", "unreadable")):
        assert t.get(*key)["reading"] == "none" and t.get(*key)["reason"]
    row = t.get("hs2-cannot", "no_power")
    assert row["depends_on"] == "cannot_reading|new_forms" and row["today"] and row["proposed"]


def test_check_names_missing_repeated_and_lists_unused():
    rows = [r for r in readings.read_rows() if r["codebook"] == "hs2-cannot" and r["label"] != "no_right"]
    rows.append(dict(rows[0]))
    res = readings.check(rows, [rec("hs2-cannot", "no_right"), rec("hs2-cannot", "no_power")])
    assert not res["ok"]
    assert res["missing"] == ["hs2-cannot/no_right"]
    assert res["repeated"] == ["hs2-cannot/prohibition"]
    assert "hs2-cannot/mixed" in res["unused_rows"]


def test_command(tmp_path, monkeypatch, capsys):
    import importlib.util
    from pathlib import Path
    spec = importlib.util.spec_from_file_location("annot_readings", Path(__file__).parents[2] / "scripts" / "annot_readings.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(tmp_path))
    p = tmp_path / "records.jsonl"
    p.write_text(json.dumps(rec("hs2-cannot", "no_power")) + "\n", encoding="utf-8")
    assert mod.main(["--store", str(p), "--plain"]) == 0
    p.write_text(json.dumps({"codebook": "hs2-cannot", "labels": {"label": "new_one"}, "lineage": {"source": "hs2"}}) + "\n",
                 encoding="utf-8")
    assert mod.main(["--store", str(p), "--plain"]) == 1
    assert "hs2-cannot/new_one" in capsys.readouterr().out
