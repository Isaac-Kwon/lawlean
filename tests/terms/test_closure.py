# SPDX-License-Identifier: Apache-2.0
"""Closure: transitivity, inherited disjointness, rules, scope cut-off, time modes, provenance."""
from lawlean.terms import check
from lawlean.terms.closure import Closure
from lawlean.terms.model import Scopes

from .conftest import make_data, rel, term


def test_subset_is_transitive_with_provenance():
    cl = Closure(make_data())
    d = cl.derive("재외국민@L000001", "사람")
    assert d.type == "subset" and d.path.ids == ["TR-4", "TR-1"] and d.path.status == "statutory"
    assert cl.derive("사람", "재외국민@L000001").type == "superset"


def test_weakest_status_on_the_path_and_rule_steps_count():
    cl = Closure(make_data())
    d = cl.derive("재외국민@L000001", "누구든지")          # RULE-TOP is the last step: inferred
    assert d.type == "subset" and d.path.status == "inferred" and d.path.ids[-1] == "RULE-TOP"
    assert cl.derive("법인", "누구든지") is None             # 법인 is not a person-category term


def test_disjointness_is_inherited_by_subsets_of_both_sides():
    cl = Closure(make_data())
    d = cl.derive("재외국민@L000001", "외국인")
    assert d.type == "disjoint" and d.path.ids == ["TR-4", "TR-3"] and d.path.status == "inferred"
    assert cl.derive("외국인", "재외국민@L000001").type == "disjoint"


def test_equal_exists_only_when_both_directions_hold_and_takes_the_weaker_status():
    d = make_data(extra_rels=[rel("TR-5", "subset", "국민", "외국인", "statutory"), rel("TR-6", "subset", "외국인", "국민", "inferred")])
    e = Closure(d).derive("국민", "외국인")
    assert e.type == "equal" and e.path.status == "inferred" and e.path.ids == ["TR-5", "TR-6"]
    d = make_data(extra_rels=[rel("TR-5", "subset", "국민", "외국인", "statutory"), rel("TR-6", "subset", "외국인", "국민", "unknown")])
    assert Closure(d).derive("국민", "외국인").type == "subset"                    # an unknown converse gives no equality


def test_equal_is_closed_through_aliases():
    d = make_data(extra_terms=[term("모든 국민", kind="alias", base_term="국민")])
    cl = Closure(d)
    assert cl.is_equal("모든 국민", "국민") and cl.derive("모든 국민", "사람").type == "subset"
    assert cl.derive("모든 국민", "사람").path.ids[0] == "ALIAS:모든 국민"


def test_phrase_is_within_its_base_unless_an_explicit_relation_exists():
    d = make_data(extra_terms=[term("외국에 있는 국민@L000001.A2", kind="phrase", base_term="국민", scope_type="unit", scope="L000001.A2")])
    assert Closure(d).derive("외국에 있는 국민@L000001.A2", "국민").path.ids == ["PHRASE:외국에 있는 국민@L000001.A2"]
    d2 = make_data(extra_terms=[term("외국에 있는 국민@L000001.A2", kind="phrase", base_term="국민", scope_type="unit", scope="L000001.A2")],
                   extra_rels=[rel("TR-7", "subset", "외국에 있는 국민@L000001.A2", "국민", "inferred", scope={"type": "unit", "uid": "L000001.A2"})])
    assert Closure(d2).derive("외국에 있는 국민@L000001.A2", "국민").path.ids == ["TR-7"]


def test_a_path_never_crosses_incompatible_scopes():
    """TR-4 holds in L000001, TR-8 only in L000002: their composition holds nowhere and is not derived."""
    d = make_data(extra_terms=[term("우대국민@L000002", scope_type="law", scope="L000002")],
                  extra_rels=[rel("TR-8", "subset", "국민", "우대국민@L000002", "inferred", scope={"type": "law", "uid": "L000002"})])
    cl = Closure(d)
    assert cl.derive("재외국민@L000001", "우대국민@L000002") is None and cl.blocked >= 1
    assert cl.derive("국민", "우대국민@L000002").path.scope == ("law", "L000002")      # alone it holds, in its own scope


def test_derived_scope_is_the_meet_of_the_scopes_on_the_path():
    cl = Closure(make_data())
    assert cl.derive("재외국민@L000001", "사람").path.scope == ("law", "L000001")
    assert cl.derive("국민", "사람").path.scope == ("all", "*")


def test_scope_arithmetic_with_families():
    sc = Scopes({"L008494": "L001707"})
    fam, law, unit = {"type": "family", "uid": "L001707"}, {"type": "law", "uid": "L008494"}, {"type": "unit", "uid": "L001707.A7.P4"}
    assert sc.within("L008494.A1", fam) and not sc.within("L008494.A1", {"type": "law", "uid": "L001707"})
    assert sc.contains(fam, law) and not sc.contains(law, fam) and sc.contains(fam, unit)
    assert sc.meet(fam, unit) == unit and sc.meet(law, unit) is None
    assert sc.meet({"type": "unit", "uid": "L001707.A7"}, unit) == unit


def test_time_modes_do_not_conflict_but_the_same_mode_does():
    """disjoint/at_each_time and overlap/over_time can both be true (a suspect, then the accused); the same mode cannot."""
    base = [term("피의자", category="role", relative_to="case"), term("피고인", category="role", relative_to="case")]
    ok = make_data(extra_terms=base, extra_rels=[rel("TR-5", "disjoint", "피의자", "피고인", "inferred", mode="at_each_time"),
                                                  rel("TR-6", "overlap", "피의자", "피고인", "inferred", mode="over_time")])
    assert not [f for f in check.run_checks(ok).conflicts if f.check == "C3"]
    bad = make_data(extra_terms=base, extra_rels=[rel("TR-5", "disjoint", "피의자", "피고인", "inferred", mode="at_each_time"),
                                                   rel("TR-6", "overlap", "피의자", "피고인", "inferred", mode="at_each_time")])
    assert [f for f in check.run_checks(bad).conflicts if f.check == "C3"]


def test_pairs_export_has_one_row_per_pair_with_via_and_scope():
    pairs = Closure(make_data()).pairs()
    keys = [(p["a"], p["b"], p["type"]) for p in pairs]
    assert len(keys) == len(set(keys))
    p = next(p for p in pairs if (p["a"], p["b"]) == ("재외국민@L000001", "사람"))
    assert p["via"] == ["TR-4", "TR-1"] and p["scope"] == {"type": "law", "uid": "L000001"} and p["status"] == "statutory"
    assert not [p for p in pairs if p["type"] == "superset"]
