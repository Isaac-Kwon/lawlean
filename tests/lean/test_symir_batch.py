# SPDX-License-Identifier: Apache-2.0
"""Shapes found when compiling a whole batch run: each must give Lean that compiles."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from lawlean.leangen import mutants as M
from lawlean.lean.symir import MODALITIES, SymError, to_lean

ROOT = Path(__file__).resolve().parents[2]
LAW = "L999999"


def voc(name, arity, kind="prim", **kw):
    return {"name": name, "arity": arity, "kind": kind, "src": f"{LAW}.A1", **kw}


def norm(i, variables, act, kind="obligation", **kw):
    return {"id": i, "src": f"{LAW}.A1", "kind": kind, "vars": variables, "subject": "⊤", "cond": "⊤", "act": act, **kw}


def doc(vocab=(), norms=(), sanctions=(), deemings=()):
    return {"law": LAW, "name": "t", "vocab": list(vocab), "norms": list(norms), "sanctions": list(sanctions),
            "deemings": list(deemings)}


def sanction(i, **kw):
    return {"id": i, "src": f"{LAW}.A1", "sort": "형벌", "imposer": "법원", "mandatory": True, "subject": "자(x)",
            "trigger": "자(x)", "cap": [{"when": "⊤", "won": 1}], **kw}


def lean(d):
    return to_lean(d, allow_dangling=True, autofix=True)


def test_variable_w_and_hangul_variables():
    text, _ = lean(doc([voc("업무", 2)], [norm("A1.N1", ["x", "w"], "∃ 사실 fun. 업무(w, 사실) ∧ 업무(x, fun)")]))
    assert "fun w (x, w') =>" in text and "(∃ «사실'» «fun» : Entity" in text and "«업무» w w' «사실'»" in text


def test_norm_without_variables():
    text, _ = lean(doc(norms=[norm("A1.N1", [], "⊤")]))
    assert "NormB (Unit)" in text and "fun w () => True" in text


def test_kind_that_is_not_a_modality_is_skipped():
    d = doc(norms=[norm("A1.N1", ["x"], "⊤", kind="may")])
    text, st = lean(d)
    assert "-- skipped" in text and ".may" not in text and st["autofix"]["bad_kind"] == 1
    with pytest.raises(SymError):
        to_lean(d)


def test_timely_with_another_arity_is_an_opaque_variant():
    text, _ = lean(doc([voc("지체없이", 1, "timely", phrase="지체 없이")],
                       [norm("A1.N1", ["x", "y", "z"], "지체없이(x) ∨ 지체없이(x, y, z) ∨ 지체없이(x, y)")]))
    assert "«지체없이/1» w x" in text and "«지체없이/3» w x y z" in text and 'Sym.timely "지체 없이"' in text


def test_self_referential_and_short_param_definitions_become_primitives():
    text, st = lean(doc([voc("계획", 1, "def", params=["x"], **{"def": "계획(x) ∨ 안(x)"}),
                         voc("정관", 2, "def", params=["x"], **{"def": "안(x)"}), voc("안", 1)],
                        [norm("A1.N1", ["x", "y"], "계획(x) ∧ 정관(x, y)")]))
    assert "opaque «계획»" in text and "opaque «정관»" in text and st["autofix"]["def_degraded"] == 2


def test_repeated_ids_and_non_ascii_ids():
    d = doc([voc("자", 1)], [norm("A1.N1", ["x"], "⊤"), norm("A1.P2.단서", ["x"], "⊤")],
            [sanction("A1.N1"), sanction("A1.P2-s", trigger="@trigger[A1.N1](x)")])
    text, st = lean(d)
    assert "def A1.N1_2 : SanctionB" in text and "def A1.P2.«단서» : NormB" in text
    assert "def A1.«P2-s» : SanctionB" in text and "(A1.N1_2.trigger w x)" in text
    assert st["autofix"]["duplicate_id"] == 1


def test_measure_cap_arity_and_run_of_quantifiers():
    text, _ = lean(doc([voc("자", 1), voc("벌금액", 2, "measure")],
                       [norm("A1.N1", ["x"], "∃ f ∃ z . 자(f) ∧ 자(z)")],
                       [sanction("A1.S", cap=[{"when": "⊤", "ratio": [2, 1], "of": "벌금액"}])]))
    assert "(∃ f : Entity, (∃ z : Entity," in text and "«벌금액/1» : World → Entity → Nat" in text


def test_modalities_are_those_of_the_lean_type():
    core = (ROOT / "lean" / "Lawlean" / "Core.lean").read_text(encoding="utf-8")
    block = core.split("inductive Modality where")[1].split("deriving")[0]
    assert set(re.findall(r"^\s*\| (\w+)", block, re.M)) == MODALITIES


def test_predicate_named_like_an_item_and_self_reference_through_a_constant():
    text, st = lean(doc([voc("N1", 1), voc("계획", 1, "def", params=["x"], **{"def": "종류(x, 계획)"}), voc("종류", 2)],
                        [norm("A1.N1", ["x"], "¬ N1(x)"), norm("A1.N2", ["x"], "@breach[A9.N1](x) ∧ 계획(x)"),
                         norm("A1.N3", ["x", "y"], "@breach[A9.N1](x, y)")]))
    assert "(«x'» w x)" in lean(doc([voc("x", 1)], [norm("A1.N1", ["x"], "x(x)")]))[0]
    assert "(«자산» w «자산'»)" in lean(doc([voc("자산", 1)], [norm("A1.N1", ["자산"], "자산(자산)")]))[0]
    assert "(«N1'» w x)" in text and "opaque «N1'»" in text and "opaque «계획»" in text and st["autofix"]["def_degraded"] == 1
    assert "«미형식화.breach.A9_N1»" in text and "«미형식화.breach.A9_N1/2»" in text


SHAPES = doc([voc("자", 1), voc("벌금액", 2, "measure"), voc("지체없이", 1, "timely", phrase="지체 없이"),
              voc("계획", 1, "def", params=["x"], **{"def": "계획(x)"}), voc("N2", 1),
              voc("방침", 1, "def", params=["x"], **{"def": "종류(x, 방침)"}), voc("종류", 2)],
             [norm("A1.N1", ["x", "w"], "∃ 사실. 자(사실) ∧ 계획(w) ∧ 지체없이(x, w, 사실)"), norm("A1.N2", [], "⊤"), norm("A1.N5", ["x", "방침"], "방침(방침) ∧ 자(방침)"),
              norm("A1.N4", ["x", "y"], "¬ N2(x) ∧ 방침(x) ∧ @breach[A9.N1](x) ∧ @breach[A9.N1](x, y)", kind="declaration"),
              norm("A1.N3", ["x"], "⊤", kind="may"), norm("A1.P2.단서", ["x"], "⊤", kind="permission")],
             [sanction("A1.N1", cap=[{"when": "⊤", "ratio": [2, 1], "of": "벌금액"}], trigger="@breach[A1.N3](x)")])


@pytest.mark.skipif(not shutil.which("lake"), reason="needs lake")
def test_the_shapes_compile_with_their_claims(tmp_path):
    subprocess.run(["lake", "build", "Lawlean.Sym"], cwd=ROOT / "lean", check=True, capture_output=True)
    text, _ = M.assemble(SHAPES, M.claims(SHAPES, True), [], True)
    p = tmp_path / "Shapes.lean"
    p.write_bytes(text.encode("utf-8"))
    assert M.error_lines(p, 600) == [], text
