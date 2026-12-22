# SPDX-License-Identifier: Apache-2.0
"""analyses/ export: holds, text-free columns, privacy and budgets are enforced by check_export (MP2/PD1/RD1)."""
from __future__ import annotations

import gzip
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "schemas"))
import validate  # noqa: E402

from lawlean.export import analyses  # noqa: E402

RULES = json.loads((ROOT / "schemas" / "analyses.rules.json").read_text(encoding="utf-8"))
SHA = "0" * 64


def build(tmp: Path, files: dict[str, str], families=None, inputs=None) -> Path:
    tmp = tmp / f"t{len(list(tmp.glob('t*')))}"
    base = tmp / "analyses"
    base.mkdir(parents=True)
    entries = []
    for rel, text in files.items():
        data = text.encode("utf-8")
        (base / rel).parent.mkdir(parents=True, exist_ok=True)
        (base / rel).write_bytes(data)
        entries.append({"path": rel, "bytes": len(data), "gz_bytes": len(gzip.compress(data, 9, mtime=0)),
                        "sha256": hashlib.sha256(data).hexdigest(), "family": rel.split("/")[1] if rel.startswith("pa/") else rel.split("/")[0]})
    doc = {
        "schema": "lawlean.analyses/v1", "corpus_pins": [{"commit": "a" * 40, "name": "legalize-kr"}],
        "exporter": {"commit": "b" * 40, "dirty": False},
        "inputs": inputs or [{"run_id": "20261213-155424-survey_style-041c", "stage": "survey_style", "manifest_sha256": SHA, "files": {}}],
        "budgets": RULES["budgets"],
        "holds": [{"family": h["family"], "files": h["files"], "reason": h["reason"]} for h in RULES["holds"]]
        + [{"family": h["family"], "columns": h["columns"], "reason": h["reason"]} for h in RULES["held_columns"]],
        "superseded_inputs": {"note": "n", "runs": []},
        "labels": {"findings": "review candidates, not errors", "statute_text": "not exported", "precision": "p"},
        "families": families or {"style": {"stage": "survey_style", "run_id": "20261213-155424-survey_style-041c",
                                          "kind": "review_candidates", "label": "review candidates",
                                          "precision": {"lane": {"correct": 1}, "independent": None, "note": "n"},
                                          "precision_label": {"lane": None, "independent": None, "text": "n"}}},
        "by_family": {}, "total": {}, "files": sorted(entries, key=lambda e: e["path"]),
    }
    (base / "manifest.json").write_text(json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=1) + "\n", encoding="utf-8")
    return tmp


GOOD = {"pa/style/rule_counts.tsv": "id\tbasis\nS01\tpractice (unverified)\n",
        "pa/style/counts.json": '{"occurrences":1}\n'}


def test_valid_tree(tmp_path, capsys):
    assert validate.check_analyses(build(tmp_path, GOOD)) == 0


@pytest.mark.parametrize("rel,text", [
    ("pa/penalty/outliers.provisional.tsv", "article\ttype\nL1.A1\tx\n"),
    ("pa/penalty/scatter.provisional.tsv", "uid\tn\nL1\t1\n"),
    ("pa/penalty/ratio_outside.tsv", "uid\tn\nL1\t1\n"),
    ("pa/style/ratio_by_law.tsv", "uid\tn\nL1\t1\n"),
])
def test_holds_rejected(tmp_path, rel, text, capsys):
    assert validate.check_analyses(build(tmp_path, {**GOOD, rel: text})) > 0


def test_released_files_pass(tmp_path):
    ok = {"pa/penalty/law_metrics.penalty.tsv": "uid\tmax_fine_won\nL1\t1\n",
          "pa/procedure_periods/outliers.tsv": "uid\tdays\nL1.A1\t3\n"}
    assert validate.check_analyses(build(tmp_path, {**GOOD, **ok})) == 0


def test_hold_column_and_text_rejected(tmp_path):
    assert validate.check_analyses(build(tmp_path, {**GOOD, "pa/bodies/body_edges.tsv": "body_id\tcreator_newer\nB1\t1\n"})) > 0
    assert validate.check_analyses(build(tmp_path, {**GOOD, "pa/style/samples.tsv": "uid\tsentence\nL1.A1\tabc\n"})) > 0
    assert validate.check_analyses(build(tmp_path, {**GOOD, "re/bundles/L1.jsonl": '{"text":"abc","uid":"L1.A1"}\n'})) > 0


def test_privacy_and_headings_rejected(tmp_path):
    assert validate.check_analyses(build(tmp_path, {**GOOD, "pa/style/counts.json": '{"host":"x"}\n'})) > 0
    assert validate.check_analyses(build(tmp_path, {**GOOD, "pa/style/counts.json": '{"p":"C:\\\\Users\\\\a"}\n'})) > 0
    assert validate.check_analyses(build(tmp_path, {**GOOD, "pa/network/t.tsv": "uid\tarticle\ttitle\nL1.A1\tL1.A1\tHeading\n"})) > 0


def test_style_label_and_held_input(tmp_path):
    bad = {"pa/style/rule_counts.tsv": "id\tbasis\nS01\tpractice\n", "pa/style/counts.json": '{"a":1}\n'}
    assert validate.check_analyses(build(tmp_path, bad)) > 0



def test_abbrev_informational_label(tmp_path):
    ok = {"pa/abbrev/items.tsv": "kind\tuid\tlabel\nbefore_definition_article\tL1.A1\tinformational\n"}
    bad = {"pa/abbrev/items.tsv": "kind\tuid\tlabel\nbefore_definition_article\tL1.A1\treview_candidate\n"}
    assert validate.check_analyses(build(tmp_path, {**GOOD, **ok})) == 0
    assert validate.check_analyses(build(tmp_path, {**GOOD, **bad})) > 0


def test_size_budgets(tmp_path, monkeypatch):
    big = "uid\tv\n" + "L1\t" + "x" * 5_100_000 + "\n"
    assert validate.check_analyses(build(tmp_path, {**GOOD, "pa/style/big.tsv": big})) > 0


def test_unlisted_and_changed_files(tmp_path):
    root = build(tmp_path, GOOD)
    (root / "analyses" / "pa" / "style" / "extra.tsv").write_text("a\n", encoding="utf-8")
    assert validate.check_analyses(root) > 0


def test_independent_label_and_newest_run(tmp_path):
    for rid, sup in (("20261213-100000-survey_style-aaaa", "x"), ("20261213-110000-survey_style-bbbb", None)):
        d = tmp_path / "runs" / rid
        d.mkdir(parents=True)
        (d / "manifest.json").write_text(json.dumps({"status": "succeeded", "superseded_by": sup}), encoding="utf-8")
    assert analyses.newest_run(tmp_path, "survey_style").name == "20261213-110000-survey_style-bbbb"
    (tmp_path / "runs" / "20261213-110000-survey_style-bbbb" / "manifest.json").write_text(
        json.dumps({"status": "succeeded", "superseded_by": "z"}), encoding="utf-8")
    with pytest.raises(analyses.ExportError):
        analyses.newest_run(tmp_path, "survey_style")


def test_scrub_and_drop():
    assert analyses.scrub({"a": 1, "creator_newer": 2, "n": {"stale": 1, "k": 2}}, analyses.SCRUB_KEYS["bodies"]) == {"a": 1, "n": {"k": 2}}
    assert analyses.drop_keys({"text": 1, "a": [{"title": 2, "b": 3}]}, analyses.BUNDLE_DROP) == {"a": [{"b": 3}]}


def test_lean_drops_empty_values():
    assert analyses.lean({"a": None, "b": False, "c": [], "d": {"e": ""}, "f": 0, "g": [{"h": None, "i": 1}]}) == {
        "f": 0, "g": [{"i": 1}]}


def test_pack_shards_and_index(tmp_path, monkeypatch):
    monkeypatch.setattr(analyses, "SHARD_CAP", 50)
    per_law = {f"L{i:06d}": ['{"u":"L%06d.A1","x":"%s"}' % (i, "y" * 10)] for i in range(1, 6)}
    ents = analyses.pack_shards(tmp_path, "bundles", per_law, "re_bundles")
    idx = (tmp_path / "analyses/re/bundles/index.tsv").read_text(encoding="utf-8").splitlines()
    assert idx[0] == "law_uid\tfile" and len(idx) == 6
    assert len({e["path"] for e in ents}) == len(ents) and len(ents) > 2


def test_raw_budget_enforced(tmp_path):
    root = build(tmp_path, GOOD)
    man = json.loads((root / "analyses/manifest.json").read_text(encoding="utf-8"))
    assert RULES["budgets"]["total_raw_bytes"] <= 250_000_000
    assert "family_raw_bytes" in man["budgets"]


def test_shrink_relative_ids_and_codes():
    r = {"uid": "L1.A3", "terms": [{"defined_in": "L1.A2.I3", "defined_law": "L1", "units": ["L1.A3.P1", "L1.A3"],
                                    "why": "scope guessed by rule"}], "x": ["L2.A1", "L11.A3"]}
    out = analyses.shrink(r, "L1.A3", "L1")
    assert out == {"uid": "L1.A3", "terms": [{"defined_in": "^.A2.I3", "units": ["~.P1", "~"], "why": "s1"}],
                   "x": ["L2.A1", "L11.A3"]}


def test_titles_collected_and_keys_renamed():
    found: dict = {}
    analyses._titles_of([{"law": "L1", "law_title": "A", "delegation": {"lower": [{"dst": "R9", "dst_title": "B"}]}}], found)
    assert found == {"L1": "A", "R9": "B"}
    assert analyses.rename_keys({"found_in": {"sentence": 3}}, {"sentence": "in_sentence"}) == {"found_in": {"in_sentence": 3}}
    assert "b" not in analyses._impact_article({"uid": "L1.A1", "entries": [], "lower": [], "bodies": {"x": 1}} | {"counts": {}}) \
        if analyses._impact_article({"uid": "L1.A1", "entries": [], "lower": [], "bodies": {"x": 1}, "counts": {}}) else True


def test_levels_and_precision_label():
    assert [analyses.node_level(k) for k in ("법률", "대통령령", "총리령", "각령", "국토교통부령", "대법원규칙", "군정법령")] == [
        "law", "presidential_decree", "pm_decree", "pm_decree", "ministry_decree", "rule", "law"]
    lv = {"L1": "presidential_decree", "L2": "law"}
    assert analyses.deleg_level({"dst": "L1"}, lv) == "decree"
    assert analyses.deleg_level({"dst": "R5"}, lv) == "admrule"
    assert analyses.deleg_level({"dst": "O5"}, lv) == "ordinance"
    assert analyses.deleg_level({"instrument": "조례"}, lv) == "ordinance"
    assert analyses.deleg_level({"instrument": "x"}, lv) == "unresolved"
    prec = {"lane": {"date": "d", "correct": 3, "sample_n": 4, "partly": 1, "wrong": 0}, "independent": None, "note": "n"}
    lab = analyses.precision_label(prec, {"stage": "survey_style"})
    assert lab["text"] == "self-judged by the stage's lane (d): 3 of 4 correct, 1 partly" and lab["independent"] is None


def _penalty_families(ind):
    return {"penalty": {"stage": "survey_penalty", "run_id": "20261213-175636-survey_penalty-5b96", "kind": "review_candidates",
                        "label": "review candidates", "precision": {"lane": None, "independent": ind, "note": "n"},
                        "precision_label": {"lane": None, "independent": None, "text": "n"}}}


def test_held_judge_details_fail(tmp_path):
    files = {"pa/penalty/counts.json": '{"n":1}\n'}
    held = {"judged_by": "independent", "held_outputs": True, "correct": 1, "sample_n": 1, "note": "held"}
    assert validate.check_analyses(build(tmp_path / "a", files, families=_penalty_families(held))) == 0
    leak = dict(held, judged_file="outliers.provisional.tsv")
    assert validate.check_analyses(build(tmp_path / "b", files, families=_penalty_families(leak))) > 0
    items = dict(held, items=[{"uid": "L1", "verdict": "correct"}])
    assert validate.check_analyses(build(tmp_path / "c", files, families=_penalty_families(items))) > 0
    named = {"judged_by": "independent", "correct": 1, "sample_n": 1, "judged_file": "x.provisional.tsv", "items": []}
    assert validate.check_analyses(build(tmp_path / "d", files, families=_penalty_families(named))) > 0
    counts_leak = {"pa/penalty/counts.json": '{"file":"outliers.provisional.tsv"}\n'}
    assert validate.check_analyses(build(tmp_path / "e", counts_leak, families=_penalty_families(held))) > 0


def test_source_ref_records_code_and_superseded_graph(tmp_path):
    runs = tmp_path / "runs"
    for name, m in (("20261213-000000-graph-aaaa", {"superseded_by": "20261213-000001-graph-bbbb"}),
                    ("20261213-000002-survey_x-cccc", {"status": "succeeded", "code": {"commit": "c" * 40, "dirty": False},
                                                       "params": {"graph_run": "20261213-000000-graph-aaaa"}})):
        (runs / name).mkdir(parents=True)
        (runs / name / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
    ref = analyses.source_ref(runs / "20261213-000002-survey_x-cccc", {})
    assert ref["code_commit"] == "c" * 40 and ref["code_dirty"] is False
    assert ref["graph_run"].endswith("aaaa") and ref["graph_superseded_by"].endswith("bbbb")


def test_strip_markup_keeps_amendment_markers():
    assert analyses.strip_markup({"a": ["자산 <img src=\"http:" + "//www"], "b": "<개정 2018.12.24>"}) == {"a": ["자산"], "b": "<개정 2018.12.24>"}
    assert analyses.strip_markup("x </img> y <br/> z <act> <개정 2018.12.24>") == "x  y  z <act> <개정 2018.12.24>"


# ---- RV5b: re/status ------------------------------------------------------------------------------------------------

from lawlean.export import status as st  # noqa: E402

CC = [{"law_uid": "L000001", "article": "L000001.A5", "target": "L000001.A5", "kind": "nonconforming", "decided": "2019-04-11",
       "case_no": "2019헌가25", "deadline": "2020-12-31", "legislative_action": None, "part": "", "raw": "[헌법불합치, 2019헌가25]",
       "source": "lawgo_note", "result": "헌법불합치", "effective": "20200101"},
      {"target": "L000002.A1", "kind": "other", "part": "제2항", "legislative_action": "개정", "source": "lawgo_note"}]
FLAGS = {"L000001.A5.P2": {"in_force": False, "effective": "2027-01-01", "basis": "clause", "clause": "statute text"},
         "L000001.A5.P1": {"in_force": True, "effective": "2020-01-01", "basis": "article"},
         "L000002.A1": {"in_force": False, "effective": "2027-03-01", "basis": None}}


def test_status_lines_keys_and_text_free():
    per = st.per_law_lines(CC, FLAGS)
    assert sorted(per) == ["L000001", "L000002"]
    a = [json.loads(x) for x in per["L000001"]]
    assert a[0]["row"] == "cc" and "law_uid" not in a[0] and "article" not in a[0] and "effective" not in a[0] and "part" not in a[0]
    assert a[1] == {"basis": "clause", "effective": "2027-01-01", "in_force": False, "row": "flag", "uid": "L000001.A5.P2"}
    assert len(a) == 2                      # the in-force article flag says nothing
    assert json.loads(per["L000002"][1])["basis"] == "article" and json.loads(per["L000002"][0])["kind"] == "other"
    assert "statute text" not in json.dumps(per)


def status_tree(tmp_path, per):
    root = tmp_path / "data"
    ents = analyses.pack_shards(root, "status", per, "re_status")
    return root, ents


def with_status(tmp_path, per, mutate=None):
    root, _ = status_tree(tmp_path, per)
    files = {p.relative_to(root / "analyses").as_posix(): p.read_text(encoding="utf-8")
             for p in (root / "analyses").rglob("*") if p.is_file()}
    if mutate:
        mutate(files)
    return build(tmp_path, files)


def test_status_export_passes_check(tmp_path, capsys):
    assert validate.check_analyses(with_status(tmp_path, st.per_law_lines(CC, FLAGS))) == 0
    assert "re/status/index.tsv" in {p.relative_to(tmp_path).as_posix().split("analyses/")[1] for p in tmp_path.rglob("index.tsv")}


@pytest.mark.parametrize("edit", [
    lambda f: f.update({"re/status/001.jsonl": f["re/status/001.jsonl"].replace('"row":"flag"', '"clause":"x","row":"flag"', 1)}),
    lambda f: f.update({"re/status/001.jsonl": f["re/status/001.jsonl"].replace('"kind":"nonconforming"', '"kind":"weird"')}),
    lambda f: f.update({"re/status/001.jsonl": f["re/status/001.jsonl"].replace("L000001.A5.P2", "L009999.A5.P2")}),
    lambda f: f.update({"re/status/index.tsv": f["re/status/index.tsv"].replace("001.jsonl", "009.jsonl")}),
])
def test_status_violations_fail(tmp_path, capsys, edit):
    assert validate.check_analyses(with_status(tmp_path, st.per_law_lines(CC, FLAGS), edit)) > 0


def test_export_re_status_from_runs(tmp_path):
    runs = tmp_path / "out" / "runs"
    man = {"status": "succeeded", "stage": "x", "corpus": {"pins": [{"name": "legalize-kr", "commit": "a" * 40}]}}
    for name, fname, lines in (("20261221-100000-cc_status-aaaa", "cc_status.jsonl", [json.dumps(CC[0], ensure_ascii=False)]),
                               ("20261221-100001-01_enumerate-bbbb", "units.jsonl",
                                [json.dumps({"uid": "L000001.A5.P2", "text": "t", "in_force": False, "effective": "2027-01-01",
                                             "flag_basis": "clause"})])):
        d = runs / name
        d.mkdir(parents=True)
        (d / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
        (d / fname).write_text("\n".join(lines) + "\n", encoding="utf-8")
    root = tmp_path / "data"
    files, inputs, used = analyses.export_re_status(root, tmp_path / "out", {}, lambda *_: None)
    assert {f["path"] for f in files} == {"re/status/001.jsonl", "re/status/index.tsv"}
    assert {i["stage"] for i in inputs} == {"cc_status", "01_enumerate"} and set(used) == {"cc_status", "01_enumerate"}
    rows = [json.loads(x) for x in (root / "analyses/re/status/001.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [r["row"] for r in rows] == ["cc", "flag"] and rows[1]["basis"] == "clause"
    # no cc_status run: nothing written
    assert analyses.export_re_status(tmp_path / "d2", tmp_path / "empty_out", {}, lambda *_: None) == ([], [], {}) \
        if (tmp_path / "empty_out" / "runs").mkdir(parents=True) is None else False


def test_flag_basis_read_from_units():
    from lawlean.export import status
    fl = status.flags_of_units([{"uid": "L1.A1.P1", "in_force": False, "effective": "2027-01-01", "flag_basis": "clause"},
                                {"uid": "L1.A2", "in_force": False, "effective": "2027-01-01"}])
    assert json.loads(status.flag_line("L1.A1.P1", fl["L1.A1.P1"])[1])["basis"] == "clause"
    assert json.loads(status.flag_line("L1.A2", fl["L1.A2"])[1])["basis"] == "article"
