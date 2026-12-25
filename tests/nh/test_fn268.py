# SPDX-License-Identifier: Apache-2.0
"""FN2 post-pass, FN6 findings join, FN8 shared vocabulary, on small invented Lean/notes fixtures."""
import importlib.util
import json
from pathlib import Path

from lawlean.nh import join, notes_schema as ns, postpass, review, vocab

ROOT = Path(__file__).resolve().parents[2]

LEAN_A = '''
namespace T.Base
inductive Role where
  | citizen | soldier
  deriving DecidableEq
structure Polity where
  art12_1 : Prop
  art12_3 : Prop
  art16 : Prop
def Art12_3Strict (P : Polity) : Prop := True
namespace Reading
def Art16Literal (P : Polity) : Prop := True
def Art12_3Lax (P : Polity) : Prop := True
theorem art12_3_lax_implies_chosen (h : Art12_3Lax P) : P.art12_3 := sorry
end Reading
theorem art37_1_follows_from_art37_2 (h : 1 = 1) : 2 = 2 := rfl
/-- "국민" holds the right. -/
def Holder : Nat := 1
end T.Base
'''
LEAN_B = '''
import T.Base
namespace T.Gov
inductive Role where
  | citizen | president
structure Polity where
  art66_1 : Prop
theorem satisfiable : ∃ n : Nat, n = 0 ∧ True := ⟨0, rfl, trivial⟩
end T.Gov
'''
NOTES_A = '''# NOTES

Size: 200 lines. 9 theorems, 3 alternative readings. No sorry in this file.

## 2. Readings chosen, article by article

| Art. | Reading | Alternative |
|---|---|---|
| 12③ | Warrant on request. `Polity.art12_3` | Lax reading `Reading.Art12_3Lax`, proved by `Reading.art12_3_lax_implies_chosen` |
| 16 | Dwelling needs a warrant. `Polity.art16` | Literal reading `Reading.Art16Literal` |
| 75 | An article that this module does not contain. `ghost_theorem_75` | |
'''


def _mods(tmp_path):
    (tmp_path / "A.lean").write_text(LEAN_A, encoding="utf-8")
    (tmp_path / "B.lean").write_text(LEAN_B, encoding="utf-8")
    (tmp_path / "NOTES_A.md").write_text(NOTES_A, encoding="utf-8")
    return [tmp_path / "A.lean", tmp_path / "B.lean"]


def _postpass(tmp_path):
    files = _mods(tmp_path)
    idx = ns.LeanIndex(files, {str(f): f.name for f in files})
    return postpass.run_postpass(files, review.find_notes(tmp_path), tmp_path, idx)


def test_postpass_items(tmp_path):
    res = _postpass(tmp_path)
    items = {(r["module"], r["item"]) for r in res["rows"]}
    assert ("A.lean", "sorry") in items
    assert ("A.lean", "no_satisfiable") in items
    assert ("B.lean", "no_satisfiable") not in items
    assert ("A.lean", "reading_unrelated") in items                        # Art16Literal has no theorem
    assert not any(r["item"] == "reading_unrelated" and "Art12_3Lax" in r["detail"] for r in res["rows"])
    assert ("A.lean", "notes_claims_no_sorry") in items
    assert ("B.lean", "no_notes") in items
    cnt = [r for r in res["rows"] if r["item"] == "notes_count_differs"]
    assert {c["what"] for c in cnt} >= {"theorems", "lines"}


def test_postpass_stale_and_alternatives(tmp_path):
    rows = _postpass(tmp_path)["rows"]
    stale = [r for r in rows if r["item"] == "notes_article_not_in_module"]
    assert [r["key"] for r in stale] == ["A75"] and stale[0]["severity"] == "review"
    unres = [r for r in rows if r["item"] == "notes_name_unresolved"]
    assert [r["name"] for r in unres] == ["ghost_theorem_75"]
    unproved = [r for r in rows if r["item"] == "alternative_unproved"]
    assert len(unproved) == 1 and "Art16Literal" in unproved[0]["detail"]      # the Lax one has its theorem


def test_postpass_coverage_rows():
    out = postpass.coverage_rows([{"unit_id": "L001444.A12.P3", "status": "missing"}, {"unit_id": "L001444.A1", "status": "covered"}], [])
    assert len(out) == 1 and out[0]["key"] == "A12" and out[0]["item"] == "coverage_gap"


def test_postpass_render(tmp_path):
    res = _postpass(tmp_path)
    md = postpass.render(res, "T")
    assert "## A.lean" in md and "sorry" in md


# ---------------------------------------------------------------- FN6

IR = '''code 헌법
chunk t

article A12 Arrest
  unit: P3 | x
  candidate: gap | Nothing says who issues the warrant in 제12조제3항. | A16
  candidate: tension | Two readings of 제12조제2항. | A37
  question: Is 제12조제3항 binding?
article A20 Religion
  candidate: drafting | wording
'''


def _signals(tmp_path):
    ir = tmp_path / "t.codes"
    ir.write_text(IR, encoding="utf-8")
    rels = [{"kind": "follows_from", "theorem": "T.a12_3_follows", "from": "a", "to": "b", "statement": "s", "file": "A.lean", "line": 3,
             "from_units": ["A5"], "to_units": ["A12.P3"]},
            {"kind": "implies_chosen", "theorem": "T.r", "from": "R", "to": "art37", "statement": "s", "file": "A.lean", "line": 9,
             "from_units": ["A37"], "to_units": ["A37"]},
            {"kind": "satisfiable", "theorem": "T.s", "from": "", "to": "", "statement": "", "file": "A.lean", "line": 1}]
    recs = [{"key": "A44", "review_candidates": [{"text": "c", "paras": [1], "provenance": "best_effort"}], "open_questions": [{"text": "q"}]}]
    return join.free_signals(rels, recs, "free-run") + join.ir_signals(ir, "h-run")


def test_ir_signals_paragraphs(tmp_path):
    sigs = join.ir_signals(_write_ir(tmp_path), "h")
    cands = [s for s in sigs if s["kind"] == "candidate"]
    assert {(s["article"], s["para"], s["candidate_kind"]) for s in cands} == {("A12", 3, "gap"), ("A12", 2, "tension"), ("A20", None, "drafting")}
    assert [s["para"] for s in sigs if s["kind"] == "harness_question"] == [3]


def _write_ir(tmp_path):
    p = tmp_path / "t.codes"
    p.write_text(IR, encoding="utf-8")
    return p


def test_join_classes(tmp_path):
    rows = {r["key"]: r for r in join.join(_signals(tmp_path), "L001444")}
    assert rows["A12.P3"]["class"] == "conflict"            # free: redundant paragraph; harness: gap on the same paragraph
    assert rows["A12.P2"]["class"] == "agree_article"       # harness tension, free flags elsewhere in the article
    assert rows["A37"]["class"] == "free_only"
    assert rows["A20"]["class"] == "harness_only"
    assert rows["A44.P1"]["class"] == "free_only" and rows["A44.P1"]["unit"] == "L001444.A44.P1"


def test_join_agree_unit_and_findings(tmp_path):
    sigs = _signals(tmp_path) + join.free_signals([], [{"key": "A12", "review_candidates": [{"text": "x", "paras": [2]}], "open_questions": []}], "f")
    rows = {r["key"]: r for r in join.join(sigs, "L001444")}
    assert rows["A12.P2"]["class"] == "agree_unit"
    out = join.to_findings(list(rows.values()), sigs, "L001444")
    codes = {f["code"] for f in out}
    assert {"free_redundancy", "free_reading_relation", "free_candidate"} <= codes
    assert "join_agree_unit" in codes and "join_conflict" in codes
    assert all(f["unit"].startswith("L001444.") for f in out)


def test_findings_readable_by_e2(tmp_path):
    from lawlean.interp import findings as e2
    sigs = _signals(tmp_path)
    rows = join.join(sigs, "L001444")
    p = tmp_path / "findings.jsonl"
    p.write_text("".join(json.dumps(f, ensure_ascii=False) + "\n" for f in join.to_findings(rows, sigs, "L001444")), encoding="utf-8")
    items = e2.findings([str(p)], None)
    assert items and all(i["uids"] for i in items)
    assert {"join_conflict", "free_redundancy"} <= {i["code"] for i in items}


def test_judge_and_compare_signals(tmp_path):
    jd = tmp_path / "judge"
    (jd / "key").mkdir(parents=True)
    (jd / "verdicts").mkdir()
    (jd / "key" / "key.json").write_text(json.dumps({"J1": {"unit_id": "L001444.A6", "variant": "orig"}}), encoding="utf-8")
    (jd / "verdicts" / "a.jsonl").write_text(json.dumps({"packet_id": "J1", "judge": "A", "errors": [{"type": "missing", "item": "references", "note": "n"}],
                                                         "review_candidate": True, "comment": "c"}) + "\n", encoding="utf-8")
    s = join.judge_signals(jd, "j")
    assert [x["kind"] for x in s] == ["judge_error", "judge_candidate"] and s[0]["article"] == "A6"
    cd = tmp_path / "cmp"
    (cd / "key").mkdir(parents=True)
    (cd / "verdicts").mkdir()
    (cd / "key" / "key.json").write_text(json.dumps({"harness": "Y", "no_harness": "X"}), encoding="utf-8")
    (cd / "verdicts" / "pass2_a.jsonl").write_text(json.dumps({"article": 2, "issues": {"X": ["free"], "Y": ["harness issue"]}}) + "\n", encoding="utf-8")
    c = join.compare_signals(cd, "c")
    assert [(x["article"], x["text"]) for x in c] == [("A2", "harness issue")]


def test_judge_signals_skip_altered_records(tmp_path):
    (tmp_path / "key").mkdir()
    (tmp_path / "verdicts").mkdir()
    key = {"J1": {"unit_id": "L001444.A6", "variant": "orig"}, "J2": {"unit_id": "L001444.A7", "variant": "mut:polarity"},
           "J3": {"unit_id": "L001444.A8"}}                      # J3: a key file written before `variant`
    (tmp_path / "key" / "key.json").write_text(json.dumps(key), encoding="utf-8")
    rows = [{"packet_id": p, "errors": [{"type": "polarity", "item": "modality", "note": "n"}], "review_candidate": True, "comment": "c"}
            for p in key]
    (tmp_path / "verdicts" / "a.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    assert {x["article"] for x in join.judge_signals(tmp_path, "j")} == {"A6", "A8"}


# ---------------------------------------------------------------- FN8

def test_vocab_candidates(tmp_path):
    files = _mods(tmp_path)
    mods = vocab.extract(files, tmp_path)
    terms_tsv = tmp_path / "terms.tsv"
    terms_tsv.write_text("term_id\tsurface\tlemma\nT1\t국민|national\t국민\n", encoding="utf-8")
    rows = vocab.candidates(mods, vocab.load_terms(terms_tsv))
    role = [r for r in rows if r["name"] == "Role"][0]
    assert role["kind"] == "holder" and role["status"] == "divergent" and role["count"] == 2
    assert role["constructors"] == ["citizen", "president", "soldier"]
    assert [r for r in rows if r["name"] == "Polity"] == []                  # core structures are not candidates
    t = [r for r in rows if r["kind"] == "term"][0]
    assert t["name"] == "국민" and t["term_ids"] == ["T1"] and t["status"] == "single"
    again = vocab.new_names(rows, rows[:1])
    assert len(again) == len(rows) - 1
    assert "id\tkind" in vocab.tsv(rows)


def test_vocab_does_not_touch_seeds():
    seeds = ROOT / "vocab" / "terms" / "terms.tsv"
    before = seeds.read_bytes()
    vocab.load_terms(seeds)
    assert seeds.read_bytes() == before


def test_cli_subcommands_registered():
    spec = importlib.util.spec_from_file_location("codes_free", ROOT / "scripts" / "codes_free.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    p = mod.build_parser()
    for cmd, extra in (("postpass", []), ("join", ["--harness-run", "x"]), ("vocab", [])):
        a = p.parse_args([cmd, "--run", "r", *extra])
        assert a.cmd == cmd
