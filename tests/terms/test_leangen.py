# SPDX-License-Identifier: Apache-2.0
"""Lean generation: structure of the modules (bundles by status, readings outside every bundle, no axioms), reproducibility
of the committed files, and a compile of a small fixture and of Lawlean.Terms with lake."""
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from lawlean.terms import leangen, load
from lawlean.terms.closure import Closure

from .conftest import make_data, rel, term

LEAN = Path(__file__).resolve().parents[2] / "lean"
LAKE = shutil.which("lake")


def gen(d):
    g = leangen.Gen(d, Closure(d))
    return g, g.generate()


def fields(text: str, struct: str) -> list[str]:
    body = text.split(f"structure {struct} : Prop where\n", 1)[1].split("\n\n", 1)[0]
    return re.findall(r"^  (\S+) :", body, re.M)


def test_relations_are_fields_of_bundles_by_status_and_never_axioms(data):
    g, f = gen(data)
    b = f["Gen/Bundles.lean"]
    assert fields(b, "Statutory") == ["TR_1", "TR_4"] and fields(b, "Inferred")[:2] == ["TR_2", "TR_3"]
    assert "Doctrinal" not in b                                  # no doctrinal row yet: no bundle
    for text in f.values():
        assert not re.search(r"^\s*axiom\b|\bsorry\b|\bnative_decide\b", text, re.M)
    assert "StrictSub «국민» «사람»" in b                          # strict subset keeps its strictness


def test_open_rows_generate_only_a_comment_and_disputed_readings_are_outside_every_bundle():
    rd = [{"id": "w", "type": "overlap", "mode": "over_time", "text": "t", "holder_effect": "h", "support": [{"uid": "L000001.A1"}], "reported": ["x (unverified)"]},
          {"id": "v", "type": "subset", "direction": "b_in_a", "text": "t", "support": [], "reported": []}]
    d = make_data(extra_terms=[term("피의자", category="role", relative_to="case"), term("피고인", category="role", relative_to="case")],
                  extra_rels=[rel("TR-5", "disjoint", "피의자", "피고인", "disputed", readings=rd), rel("TR-6", None, "국민", "외국인", "unknown"),
                              rel("TR-7", "extended_by_treaty", "국민", "사람", "unknown", kind="treaty")])
    g, f = gen(d)
    b = f["Gen/Bundles.lean"]
    assert not {"TR_5", "TR_6", "TR_7"} & set(fields(b, "Statutory") + fields(b, "Inferred"))
    assert "TR-5: disputed" in b and "TR-6: unknown" in b and "TR-7: extended_by_treaty" in b
    r = f["Reading.lean"]
    assert "def «TR_5_w» : Prop := OverlapOverTime «피의자» «피고인»" in r
    assert "def «TR_5_v» : Prop := Sub «피고인» «피의자»" in r                      # direction b_in_a
    assert "unverified" in r


def test_case_relative_roles_get_per_case_statements():
    d = make_data(extra_terms=[term("피의자", category="role", relative_to="case"), term("피고인", category="role", relative_to="case")],
                  extra_rels=[rel("TR-5", "disjoint", "피의자", "피고인", "inferred", mode="at_each_time"),
                              rel("TR-6", "overlap", "피의자", "피고인", "inferred", mode="over_time")])
    g, f = gen(d)
    assert "DisjointPer «피의자_rel» «피고인_rel»" in f["Gen/Bundles.lean"] and "OverlapOverTime «피의자» «피고인»" in f["Gen/Bundles.lean"]
    assert "def «피의자» : Pred := inSome «피의자_rel»" in f["Gen/Predicates.lean"]


def test_alias_and_phrase_hold_by_construction_and_derived_theorems_name_their_bundles():
    d = make_data(extra_terms=[term("모든 국민", kind="alias", base_term="국민"),
                               term("외국에 있는 국민@L000001.A2", kind="phrase", base_term="국민", scope_type="unit", scope="L000001.A2", restrictor="외국에 있는")])
    g, f = gen(d)
    p = f["Gen/Predicates.lean"]
    assert "theorem «alias_eq_모든 국민» : Equal «모든 국민» «국민» := fun _ _ => Iff.rfl" in p
    assert "theorem «phrase_sub_외국에 있는 국민@L000001.A2» : Sub" in p
    der = f["Gen/Derived.lean"]
    assert re.search(r"theorem «derived_0001» \(.*\) : (Sub|Disjoint)", der) and g.n_derived > 0
    assert "(s : Statutory)" in der and "(i : Inferred)" in der
    thm = next(t for t in der.split("theorem ")[1:] if "Sub «재외국민@L000001» «사람»" in t)
    assert "(s : Statutory)" in thm and "(i : Inferred)" not in thm        # a statutory chain does not mention the inferred bundle


def test_derived_none_policy_writes_no_theorem(data):
    d = make_data(policy={"derived_lean": "none"})
    assert "theorem" not in gen(d)[1]["Gen/Derived.lean"]


def test_generation_is_deterministic(data):
    assert gen(make_data())[1] == gen(make_data())[1]


def test_committed_modules_equal_the_generation_from_the_repository_data():
    d = load.load_data()
    files = leangen.Gen(d, Closure(d)).generate()
    for rel_, text in files.items():
        assert (LEAN / "Lawlean" / "Terms" / rel_).read_text(encoding="utf-8") == text, f"{rel_} is stale: run `lawlean-cli terms lean --install`"


def test_disputed_readings_of_the_repository_data_are_outside_the_bundles():
    d = load.load_data()
    f = leangen.Gen(d, Closure(d)).generate()
    b, r = f["Gen/Bundles.lean"], f["Reading.lean"]
    assert "TR_0059" not in b.split("/-! ## Recorded, not asserted")[0] and "TR_0060" not in b.split("/-! ## Recorded, not asserted")[0]
    assert "def «TR_0059_as_written»" in r and "def «TR_0059_over_time»" in r and "def «TR_0060_wide_sense»" in r
    assert not [x for x in re.findall(r"TR_01(?:36|37|38|39|40)", b.split("/-! ## Recorded, not asserted")[0])]     # treaty placeholders are unknown


def lake(*args, cwd=LEAN):
    return subprocess.run([LAKE, *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=900)


@pytest.mark.skipif(not LAKE, reason="lake is not installed")
def test_lawlean_terms_builds_with_lake():
    r = lake("build", "Lawlean.Terms")
    assert r.returncode == 0, (r.stdout + r.stderr)[-2000:]


@pytest.mark.skipif(not LAKE, reason="lake is not installed")
def test_generated_module_of_a_small_fixture_compiles(tmp_path):
    rd = [{"id": "w", "type": "overlap", "mode": "over_time", "text": "t", "support": [], "reported": []},
          {"id": "v", "type": "disjoint", "mode": "at_each_time", "text": "t", "support": [], "reported": []}]
    d = make_data(extra_terms=[term("모든 국민", kind="alias", base_term="국민"), term("피의자", category="role", relative_to="case", base_symbol="Lawlean.Base.«피의자»"),
                               term("피고인", category="role", relative_to="case", base_symbol="Lawlean.Base.«피고인»"),
                               term("체포된 사람@L000001.A2", kind="phrase", base_term="사람", category="role", relative_to="case", scope_type="unit", scope="L000001.A2"),
                               term("외국에 있는 국민@L000001.A2", kind="phrase", base_term="국민", scope_type="unit", scope="L000001.A2", restrictor="외국에 있는")],
                  extra_rels=[rel("TR-5", "disjoint", "피의자", "피고인", "inferred", mode="at_each_time"),
                              rel("TR-6", "overlap", "피의자", "피고인", "inferred", mode="over_time"),
                              rel("TR-7", "subset", "외국에 있는 국민@L000001.A2", "국민", "statutory"), rel("TR-9", "subset", "국민", "외국에 있는 국민@L000001.A2", "statutory"),
                              rel("TR-8", "disjoint", "국민", "법인", "disputed", readings=rd)])
    g, f = gen(d)
    imports, bodies = [], []
    for name in ("Gen/Predicates.lean", "Gen/Bundles.lean", "Gen/Derived.lean", "Reading.lean"):
        for line in f[name].splitlines():
            if line.startswith("import Lawlean.Base") or line.startswith("import Lawlean.Terms.Rel"):
                imports.append(line)
        bodies.append("\n".join(l for l in f[name].splitlines() if not l.startswith("import ")))
    src = "\n".join(sorted(set(imports))) + "\n\n" + "\n\n".join(bodies) + "\n"
    assert lake("build", "Lawlean.Terms.Rel", "Lawlean.Base").returncode == 0
    p = tmp_path / "Fixture.lean"
    p.write_text(src, encoding="utf-8")
    r = lake("env", "lean", str(p))
    assert r.returncode == 0, (r.stdout + r.stderr)[-3000:]
