# SPDX-License-Identifier: Apache-2.0
import json

import pytest

from lawlean.annot import readings, record


def rec(codebook, value, source="hs2"):
    field = record.codebooks()[codebook]["label_field"]
    return {"codebook": codebook, "labels": {field: value}, "lineage": {"source": source}}


DECIDED = {("hs2-cannot", "prohibition"): "prohibition", ("hs2-cannot", "no_power"): "constitutive",
           ("hs2-cannot", "no_right"): "constitutive", ("hs2c-other", "numeric_ceiling"): "prohibition",
           ("hs2c-other", "not_other:prohibition"): "prohibition", ("hs2c-other", "not_other:no_power"): "constitutive",
           ("hs2c-other", "not_other:no_right"): "constitutive", ("hs5-negation", "no_legal_effect"): "constitutive",
           ("hs5-prohibition", "numeric_cap"): "prohibition"}


def test_shipped_table_covers_every_codebook_value():
    table = readings.load(drafts=True)
    keys = {(c, v) for c, cb in record.codebooks().items() for v in cb["values"]}
    assert {(r["codebook"], r["label"]) for r in table.rows} == keys
    assert len(table.rows) == len(keys) and table.drafts == len(keys) - len(DECIDED)


def test_exactly_the_decided_rows_are_usable_without_opt_in():
    t = readings.load()
    decided = {(r["codebook"], r["label"]): r["ir_kinds"] for r in t.rows if r["status"] == "decided"}
    assert decided == DECIDED
    assert all(t.get(*k)["decided"] == "2026-12-25" and not t.get(*k)["depends_on"] for k in DECIDED)
    assert t.get("hs2-cannot", "no_power")["reading"] == "no_power"                  # the finer reading stays
    assert t.usable([t.get("hs2-cannot", "no_power")])
    draft = t.get("hs5-obligation", "regulated_party_duty")
    assert not t.usable([draft]) and readings.load(drafts=True).usable([draft])


def test_a_table_without_decided_rows_needs_the_opt_in(tmp_path):
    rows = [dict(r, status="draft", decided="") for r in readings.read_rows()]
    p = tmp_path / "t.tsv"
    p.write_text("\n".join(["\t".join(readings.COLUMNS)] + ["\t".join(r[c] for c in readings.COLUMNS) for r in rows]),
                 encoding="utf-8")
    with pytest.raises(readings.DraftError):
        readings.load(p)


def test_decided_rows_need_a_date():
    row = dict(readings.load(drafts=True).get("hs2-cannot", "no_power"), decided="")
    assert readings.row_problems([row])


def test_no_forced_value_and_decisions():
    t = readings.load(drafts=True)
    for key in (("hs2-cannot", "mixed"), ("hs2-cannot", "other"), ("hs2c-other", "unreadable")):
        assert t.get(*key)["reading"] == "none" and t.get(*key)["reason"]
    row = t.get("hs2-cannot", "no_power")
    assert row["status"] == "decided" and row["ir_kinds"] == "constitutive" and row["violated_by"] == "no"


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
