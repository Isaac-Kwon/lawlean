# SPDX-License-Identifier: Apache-2.0
import json

import annot_fake as fake
import pytest
from lawlean.annot import report, stats, study


def test_wilson_and_kish():
    lo, hi = stats.wilson(0.5, 100)
    assert lo == pytest.approx(0.4038, abs=1e-4) and hi == pytest.approx(0.5962, abs=1e-4)
    assert stats.wilson(1.0, 0) is None
    assert stats.kish([1, 1, 1, 1]) == 4
    assert stats.kish([9, 1]) == pytest.approx(100 / 82)


def test_kappa():
    k = stats.kappa([("a", "a"), ("a", "b"), ("b", "b"), ("b", "b")])
    assert (k["n"], k["agree"], k["observed"]) == (4, 3, 0.75)
    assert k["kappa"] == pytest.approx(0.5)
    assert stats.kappa([])["kappa"] is None


def test_weighted_shares_of_a_stratified_sample(tmp_path):
    st = study.Study.open(tmp_path, fake.stratified(tmp_path))
    rep = report.build(st)
    c = rep["classes"][0]
    assert c["frame"]["status"] == "stratified" and c["frame"]["population"] == 1000
    a = c["splits"]["all"]
    shares = {r["label"]: r for r in a["sense"]}
    x = shares["authority_bound_act"]
    assert x["sample_share"] == 0.5 and x["weighted_share"] == pytest.approx(0.9)
    assert a["kish_n"] == pytest.approx(1000 ** 2 / (2 * 450 ** 2 + 2 * 50 ** 2), abs=0.05)
    assert x["low"] < 0.9 < x["high"]
    assert c["splits"]["future"]["n"] == 1 and c["splits"]["buchik"]["n"] == 1 and c["splits"]["body"]["n"] == 3
    assert rep["owner_audited"] == 0 and rep["tiers"]["silver"]["records"] == 4
    assert "Owner-audited labels: n = 0" in report.markdown(rep)


def test_copies_are_not_labels_and_a_missing_frame_is_stated(tmp_path):
    run = fake.stratified(tmp_path)
    fake.jsonl(tmp_path / "out" / "runs" / fake.EXTRACTION / "hits.jsonl",
               [{"pid": p, "force": "in_force", "role": "assertion"} for p in ("h1", "h2", "h3")])
    recs = [json.loads(x) for x in (run / "records.jsonl").read_text(encoding="utf-8").splitlines()]
    recs += [fake.rec("hs2:p1:h1", "h1", "no_power", source="hs2", codebook="hs2-cannot", packet="p1"),
             fake.rec("hs2:p1:h2", "h2", "no_power", source="hs2", codebook="hs2-cannot", packet="p1", copied="h1"),
             fake.rec("hs2:p1:h3", "h3", "no_right", source="hs2", codebook="hs2-cannot", packet="p1")]
    st = study.Study(tmp_path, recs, [])
    rep = report.build(st)
    c = next(c for c in rep["classes"] if c["codebook"] == "hs2-cannot")
    # no pid_alias.tsv: no frame, and the report says so and gives no weighted figure
    assert c["frame"]["status"] == "none" and c["splits"]["all"]["sense"][0]["weighted_share"] is None
    assert c["n_labelled"] == 2 and c["copied_lines"] == 1 and c["splits"]["all"]["occurrences"] == 3
    (tmp_path / "out" / "runs" / fake.EXTRACTION / "pid_alias.tsv").write_text("pid\trepresentative\nh2\th1\n", encoding="utf-8")
    c = next(c for c in report.build(study.Study(tmp_path, recs, []))["classes"] if c["codebook"] == "hs2-cannot")
    assert c["frame"]["status"] == "census" and c["frame"]["population"] == 2
    assert {r["label"]: r["occurrence_share"] for r in c["splits"]["all"]["sense"]}["no_power"] == pytest.approx(2 / 3)


def test_script_writes_a_report(tmp_path, monkeypatch):
    import importlib.util
    from pathlib import Path
    run = fake.stratified(tmp_path)
    spec = importlib.util.spec_from_file_location("annot_report_cli", Path(__file__).resolve().parents[2] / "scripts" / "annot_report.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(tmp_path))
    assert mod.main(["--store", str(run), "--out-dir", str(tmp_path / "o"), "--plain"]) == 0
    assert (tmp_path / "o" / "shares.tsv").read_text(encoding="utf-8").startswith("codebook\tsplit")
