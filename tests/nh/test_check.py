# SPDX-License-Identifier: Apache-2.0
import shutil

import pytest

from lawlean.nh import check, leanrun, leanscan

LEAN = '''
namespace T
structure Q where
  art12_3 : Prop
  art16 : Prop
def Art12_3Strict (Q : Type) : Prop := True
/-- strict reading -/
theorem art12_3_strict_implies_chosen (h : Art12_3Strict Unit) : True := trivial
theorem art37_1_follows_from_art37_2 (h : 1 = 1) : 2 = 2 := rfl
theorem naive_art29_collapses (h1 : Art12_3Strict Unit) : False := sorry
theorem a_iff_b : True ↔ True := Iff.rfl
theorem arts (h : Q.art12_3) : Q.art16 := sorry
theorem satisfiable : ∃ n : Nat, n = n ∧ True := ⟨0, rfl, trivial⟩
end T
'''


def rel(text):
    sc = leanscan.scan(text, "f.lean")
    return sc, {r["theorem"]: r for r in check.relations(sc)}


def test_relation_kinds_from_names_and_statements():
    sc, r = rel(LEAN)
    assert r["T.art12_3_strict_implies_chosen"]["kind"] == "implies_chosen"
    assert r["T.art12_3_strict_implies_chosen"]["from"] == "Art12_3Strict"
    assert r["T.art12_3_strict_implies_chosen"]["to_units"] == ["A12.P3"]
    f = r["T.art37_1_follows_from_art37_2"]
    assert (f["kind"], f["from"], f["to"], f["line"]) == ("follows_from", "art37_2", "art37_1", 9)
    assert r["T.naive_art29_collapses"]["kind"] == "naive_collapses"
    assert r["T.a_iff_b"]["kind"] == "equivalent"
    assert r["T.arts"]["kind"] == "field_implication" and r["T.arts"]["to"] == "art16"
    assert r["T.satisfiable"]["kind"] == "satisfiable"


def test_signature_split():
    b, c = check.split_signature("(h : A → B) {x y : Nat} [Foo x] : ∀ z, P z := ")
    assert b == [("h", "A → B"), ("x y", "Nat"), ("", "Foo x")] and c.startswith("∀ z, P z")


def test_flag_fires_without_satisfiable():
    sc = leanscan.scan("theorem a : 1 = 1 := rfl\ntheorem b : True := sorry\naxiom ax : False\n", "g.lean")
    fl = {x["flag"] for x in check.flags(sc, "g.lean")}
    assert fl == {"no_satisfiable", "sorry", "axiom"}
    ok = leanscan.scan("theorem satisfiable : ∃ n : Nat, n = 0 ∧ True := ⟨0, rfl, trivial⟩\n")
    assert check.flags(leanscan.scan("import Foo.Bar\n", "Root.lean")) == []          # import-only root module
    assert check.flags(ok) == [] and check.counts(ok)["satisfiable_theorems"] == ["satisfiable"]
    assert check.is_satisfiable_like(next(d for d in ok.decls if d.kind == "theorem"))


@pytest.mark.skipif(shutil.which("lake") is None, reason="lake not installed")
def test_compile_and_flag_end_to_end(tmp_path):
    good = tmp_path / "Good.lean"
    good.write_text("theorem satisfiable : ∃ n : Nat, n = 0 ∧ True := ⟨0, rfl, trivial⟩\n", encoding="utf-8")
    bad = tmp_path / "Bad.lean"
    bad.write_text("theorem t : 1 = 2 := rfl\n", encoding="utf-8")
    none = tmp_path / "None.lean"
    none.write_text("theorem t : 1 = 1 := rfl\n", encoding="utf-8")
    out = check.finish(check.check_files([good, bad, none], leanrun.default_lake_dir(), tmp_path))
    ok = {e["file"]: e["compile"]["ok"] for e in out["files"]}
    assert ok == {"Good.lean": True, "Bad.lean": False, "None.lean": True}
    assert [f["file"] for f in out["flags"]] == ["Bad.lean", "None.lean"]
    assert out["summary"]["relations_by_kind"] == {"satisfiable": 1}
