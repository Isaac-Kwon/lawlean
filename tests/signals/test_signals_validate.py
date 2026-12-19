# SPDX-License-Identifier: Apache-2.0
import json
from types import SimpleNamespace

import pytest
import signals_world as sw

from lawlean.platform import view
from lawlean.signals import validate
from lawlean.signals.job import IJob


def go(w, tmp_path, **kw):
    dest = tmp_path / "dest"
    args = dict(runs=w["runs"], reps=40, seed=7, years=5, scope=None, sample=None, complexity="run-cx", delegation_scope="run-ds",
                boilerplate="run-bp", verify="run-vr", term_conflicts="run-tc", interp_index="run-ix",
                amendment_content="run-ev", hist_n1=None, hist_n7=None)
    args.update({k: kw.pop(k) for k in list(kw) if k in args})
    for k in ("complexity", "delegation_scope", "boilerplate", "verify", "term_conflicts", "interp_index", "amendment_content"):
        if args[k]:
            args[k] = str(w["runs"] / args[k])
    with IJob(dest, w["graph"], w["cache"], tmp_path / "data", settle=0, **kw) as job:
        job.args = SimpleNamespace(**args)
        validate.run(job)
    return job, dest


def rows(dest, name="rows.jsonl"):
    return [json.loads(x) for x in (dest / name).read_text(encoding="utf-8").splitlines() if x]


@pytest.fixture
def w(tmp_path):
    return sw.world(tmp_path / "w")


def pick(rs, level, signal, outcome):
    return next(r for r in rs if (r["level"], r["signal"], r["outcome"]) == (level, signal, outcome))


def test_complexity_is_associated_with_interpretations(w, tmp_path):
    job, dest = go(w, tmp_path)
    rs = rows(dest)
    r = pick(rs, "article", "complexity", "interp_count")
    assert r["n"] == (sw.N_LAWS - 1) * sw.N_ART                      # the law not yet in force and the deleted article are out
    assert r["rho"] > 0.5 and r["rho_lo"] > 0.4 and r["class"] == "associated" and r["lift_mean"] > 1.5
    assert pick(rs, "article", "blanket", "interp_count")["class"] in ("no_association", "inverse", "associated")
    assert abs(pick(rs, "article", "blanket", "interp_count")["rho"]) < 0.3
    law = pick(rs, "law", "complexity", "interp_count")
    assert law["n"] == sw.N_LAWS - 1 and law["class"] == "too_few" and law["rho_within_size"] is None  # under 100 pairs
    assert {"complexity", "blanket", "boilerplate", "broken_refs"} == {r["signal"] for r in rs if r["level"] == "article"}
    assert "term_conflicts" in {r["signal"] for r in rs if r["level"] == "law"}
    assert pick(rs, "law", "term_conflicts", "own_amendments")["n"] == sw.N_LAWS - 1


def test_only_broken_targets_count_and_laws_in_scope(w, tmp_path):
    job, dest = go(w, tmp_path)
    assert job.counts["laws"] == sw.N_LAWS - 1 and job.counts["articles"] == (sw.N_LAWS - 1) * sw.N_ART
    job, dest = go(w, tmp_path / "all", scope="all")
    assert job.counts["laws"] == sw.N_LAWS


def test_changed_latest_only_for_compared_laws(w, tmp_path):
    job, dest = go(w, tmp_path)
    r = pick(rows(dest), "article", "complexity", "changed_latest")
    assert r["n"] == 2 * sw.N_ART                                       # laws 1 and 2 have an old/new table


def test_missing_inputs_are_skipped_with_a_message(w, tmp_path, capsys):
    job, dest = go(w, tmp_path, complexity=None, boilerplate=None, amendment_content=None)
    out = capsys.readouterr().out
    assert "skipped complexity" in out and "skipped hist_n1" in out and "skipped hist_n7" in out
    rs = rows(dest)
    assert "complexity" not in {r["signal"] for r in rs}
    summary = json.loads((dest / "summary.json").read_text(encoding="utf-8"))
    assert {s["input"] for s in summary["skipped"]} >= {"complexity", "boilerplate", "hist_n1", "hist_n7"}
    assert "Inputs left out" in (dest / "README.md").read_text(encoding="utf-8")


def test_lane_nh_tables_when_present(w, tmp_path):
    hist = w["runs"] / "run-n1" / "tool"
    sw.fx.lines(hist / "rows.jsonl", [{"law_uid": "L000003", "case_no": "2020헌가1"}, {"law_uid": "L000003", "case_no": "2020헌가2"},
                                      {"uid": "L000004.A2", "count": 2}])
    job, dest = go(w, tmp_path, hist_n1=str(hist.parent))
    rs = rows(dest)
    assert pick(rs, "law", "complexity", "hist_n1")["n"] == sw.N_LAWS - 1
    assert pick(rs, "article", "complexity", "hist_n1")["n"] == (sw.N_LAWS - 1) * sw.N_ART


def test_same_seed_same_rows_and_other_seed_differs(w, tmp_path):
    _, a = go(w, tmp_path / "a")
    _, b = go(w, tmp_path / "b")
    _, c = go(w, tmp_path / "c", seed=8)
    assert rows(a) == rows(b) and rows(a) != rows(c)
    assert (a / "sample.jsonl").read_text(encoding="utf-8") == (b / "sample.jsonl").read_text(encoding="utf-8")


def test_sample_has_at_most_thirty_per_signal_and_class(w, tmp_path):
    _, dest = go(w, tmp_path)
    s = rows(dest, "sample.jsonl")
    from collections import Counter
    c = Counter((r["signal"], r["class"]) for r in s)
    assert c and max(c.values()) <= 30 and {r["class"] for r in s} <= {"top_hit", "top_miss", "blind_spot"}
    _, none = go(w, tmp_path / "n", sample=0)
    assert not (none / "sample.jsonl").exists()
    _, five = go(w, tmp_path / "f", sample=5)
    assert max(Counter((r["signal"], r["class"]) for r in rows(five, "sample.jsonl")).values()) <= 5


def test_view_readme_and_summary(w, tmp_path):
    job, dest = go(w, tmp_path)
    doc = view.load(dest)
    assert doc and not view.validate(doc) and doc["title_ko"]
    text = (dest / "README.md").read_text(encoding="utf-8")
    assert "association, not precision" in text
    summary = json.loads((dest / "summary.json").read_text(encoding="utf-8"))
    assert summary["counts"]["pairs"] == len(rows(dest)) and summary["inputs"]["complexity"] == "run-cx"
    for name in ("rows.jsonl", "summary.json", "README.md", "view.json", "lawgo_snapshot.jsonl"):
        assert (dest / name).is_file(), name


def test_laws_restriction(w, tmp_path):
    job, dest = go(w, tmp_path, laws=["시험법1", "시험법2"])
    assert job.counts["laws"] == 2 and job.counts["articles"] == 2 * sw.N_ART


def test_hist_counts_reads_lane_nh_rows(tmp_path):
    """N1 rows carry a law uid in `uid` (later_note rows are no citation); N7 rows a law uid and an article key."""
    from lawlean.signals import inputs
    f = tmp_path / "rows.jsonl"
    rows = [{"uid": "L000001", "class": "nonconforming"}, {"uid": "L000001", "class": "later_note"},
            {"uid": "L000002", "class": "penalty_raised", "article": "5_2"},
            {"uid": "L000002", "class": "penalty_raised", "article": "5_2"}]
    f.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    art, law = inputs.hist_counts(f)
    assert law == {"L000001": 1, "L000002": 2}
    assert art == {"L000002.A5_2": 2}
    assert inputs.CURRENT["hist_n1"] == "official_constitutional" and inputs.CURRENT["hist_n7"] == "official_history_stats"
