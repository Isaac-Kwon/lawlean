# SPDX-License-Identifier: Apache-2.0
"""Data files, policy and graph validation (check C6 and the structural check C0)."""
from lawlean.terms import check, load
from lawlean.terms.closure import Closure

from .conftest import LAWS, UNITS, make_data, rel, treaty_rel


def codes(rep, c):
    return [f for f in rep.findings if f.check == c]


def test_repository_data_loads_and_is_clean_without_a_graph():
    d = load.load_data()
    assert len(d.terms) == 101 and len(d.rels) == 154
    rep = check.run_checks(d)
    assert rep.conflicts == [], [f.message for f in rep.conflicts]
    treaty = [r for r in d.rels if r.type == "extended_by_treaty"]
    assert len(treaty) == 5 and all(r.status == "inferred" and r.raw["treaty"]["units"] for r in treaty)     # inferred, pointing at treaty units
    assert all(u in d.treaty_units and d.treaty_units[u]["domestic_effect"] == "unknown" for r in treaty for u in r.raw["treaty"]["units"])
    assert d.rel("TR-0035") is None                                                          # dropped on the owner's answer; the id is not reused


def test_policy_forces_the_treaty_status_and_records_the_seeded_one():
    d = make_data(extra_rels=[treaty_rel("TR-9", status="statutory")])
    r = d.rel("TR-9")
    assert r.status == "inferred" and r.status_seeded == "statutory" and d.policy_notes == ["TR-9: statutory -> inferred"]
    assert r.to_json()["status_seeded"] == "statutory"


def test_treaty_extension_must_point_at_known_treaty_units_and_not_exceed_the_policy():
    d = make_data(extra_rels=[treaty_rel("TR-9", units=("T9.A9",)), treaty_rel("TR-10", units=())])
    msgs = " | ".join(f.message for f in check.check_structure(d))
    assert "unknown treaty unit T9.A9" in msgs and "must point at treaty units" in msgs
    d = make_data(extra_rels=[treaty_rel("TR-9")], policy={"status_overrides": {"TR-9": "statutory"}})
    assert "cannot be stronger than inferred" in " ".join(f.message for f in check.check_structure(d))
    assert not check.check_structure(make_data(extra_rels=[treaty_rel("TR-9")]))


def test_no_relation_is_recorded_as_equal_in_the_repository_data_and_a_fixture_one_is_refused():
    d = load.load_data()
    assert not [r.id for r in d.rels if r.type == "equal" or r.implies == "equal"]
    bad = make_data(extra_rels=[rel("TR-9", "equal", "외국인", "사람", "inferred", evidence="외국인은 사람이다."),
                                rel("TR-10", "defined_as", "외국인", "사람", "statutory", kind="definition", implies="equal", evidence="외국인은 사람이다.")])
    msgs = [f.message for f in check.check_structure(bad) if "equal" in f.message]
    assert len(msgs) == 2 and "one subset record per direction" in msgs[0]


def test_status_override_is_a_policy_not_a_code_path():
    d = make_data(policy={"status_overrides": {"TR-2": "unknown"}})
    assert d.rel("TR-2").status == "unknown" and d.rel("TR-2").status_seeded == "inferred"


def test_loader_rejects_statutory_with_source_kind_reading():
    d = make_data(extra_rels=[rel("TR-9", "subset", "외국인", "사람", "statutory", kind="reading", evidence="외국인은 사람이다.")])
    rep = check.run_checks(d, UNITS, LAWS)
    assert any("TR-9" in f.message and "reading" in f.message for f in codes(rep, "C6"))
    assert rep.conflicts


def test_evidence_must_be_a_substring_of_the_pinned_unit():
    d = make_data(extra_rels=[rel("TR-9", "subset", "외국인", "사람", "inferred", evidence="외국인은 사람이 아니다.")])
    rep = check.run_checks(d, UNITS, LAWS)
    assert [f.message for f in codes(rep, "C6") if "quote not in" in f.message and "TR-9" in f.message]
    assert not [f for f in codes(rep, "C6") if "TR-1" in f.message]


def test_whitespace_in_the_quote_is_normalised():
    d = make_data(extra_rels=[rel("TR-9", "subset", "외국인", "사람", "inferred", evidence="외국인은   사람이다.")])
    assert not codes(check.run_checks(d, UNITS, LAWS), "C6")


def test_unit_not_in_the_graph_is_a_conflict():
    d = make_data(extra_rels=[rel("TR-9", "subset", "외국인", "사람", "inferred", source_uid="L000001.A9", evidence="x")])
    assert any("not in the pinned graph" in f.message for f in codes(check.run_checks(d, UNITS, LAWS), "C6"))


def test_structure_errors_are_conflicts():
    d = make_data(extra_rels=[rel("TR-9", "subset", "외국인", "없는말", "inferred"), rel("TR-9", "subset", "외국인", "사람", "wrong"),
                              rel("TR-10", None, "외국인", "사람", "inferred"), rel("TR-11", "subset", "국민", "법인", "doctrinal"),
                              rel("TR-12", "disjoint", "국민", "법인", "disputed", readings=[{"id": "x", "type": "disjoint"}])])
    msgs = " | ".join(f.message for f in check.check_structure(d))
    for needle in ("unknown term 없는말", "duplicate relation id TR-9", "unknown status", "without a type must have status unknown", "needs a checkable citation",
                   "two or more readings"):
        assert needle in msgs, needle


def test_recalled_decisions_must_be_marked_unverified():
    rd = {"id": "a", "type": "disjoint", "reported": ["헌법재판소 2008. 9. 25. 2007헌마1126"]}
    d = make_data(extra_rels=[rel("TR-9", "disjoint", "국민", "법인", "disputed", readings=[rd, {"id": "b", "type": "overlap"}])])
    assert any("unverified" in f.message for f in check.check_structure(d))
    rd["reported"] = ["헌법재판소 2008. 9. 25. 2007헌마1126 (reported from memory, unverified)"]
    d = make_data(extra_rels=[rel("TR-9", "disjoint", "국민", "법인", "disputed", readings=[rd, {"id": "b", "type": "overlap"}])])
    assert not any("unverified" in f.message for f in check.check_structure(d))


def test_read_units_and_source_stamp(graph_dir):
    d = make_data()
    laws = load.read_laws(graph_dir)
    units = load.read_units(graph_dir, {"L000001.A1", "L000002.A1"})
    assert set(units) == {"L000001.A1", "L000002.A1"}
    load.stamp_sources(d, laws, "2026-12-09")
    assert d.rel("TR-1").source["law"] == "시험법" and d.rel("TR-1").source["force_at_pin"] == "in_force"
    assert load.force_of("L000002.A1", laws, "2026-12-09") == "not_yet_in_force"


def test_closure_of_the_clean_fixture_has_no_conflict():
    d = make_data()
    assert check.run_checks(d, UNITS, LAWS, Closure(d)).conflicts == []
