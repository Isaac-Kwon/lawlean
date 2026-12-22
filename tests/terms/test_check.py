# SPDX-License-Identifier: Apache-2.0
"""Each consistency check with an injected fault (the clean fixture and the repository data have none)."""
from lawlean.terms import check, load
from lawlean.terms.closure import Closure

from .conftest import LAWS, UNITS, make_data, rel, term


def run(d, **kw):
    return check.run_checks(d, **kw)


def only(rep, c, severity="conflict"):
    return [f for f in rep.findings if f.check == c and f.severity == severity]


def test_clean_fixture_and_repository_seed_have_no_conflict():
    assert run(make_data(), units=UNITS, laws=LAWS).conflicts == []
    assert run(load.load_data()).conflicts == []


def test_c1_strict_subset_cycle():
    d = make_data(extra_rels=[rel("TR-X", "subset", "사람", "국민", "inferred")])        # 국민 < 사람 is strict (TR-1), and now 사람 <= 국민
    f = only(run(d), "C1")
    assert f and "TR-1" in f[0].message and "strict subset cycle" in f[0].message


def test_c2_disjoint_against_subset_direct_and_inherited():
    d = make_data(extra_rels=[rel("TR-X", "disjoint", "재외국민@L000001", "국민", "inferred")])
    assert only(run(d), "C2")
    d2 = make_data(extra_rels=[rel("TR-X", "disjoint", "국민", "사람", "inferred")])        # 국민 is within 사람
    assert only(run(d2), "C2")
    d3 = make_data(extra_terms=[term("겹침@L000001", scope_type="law", scope="L000001")],
                   extra_rels=[rel("TR-X", "subset", "겹침@L000001", "국민", "inferred", scope={"type": "law", "uid": "L000001"}),
                               rel("TR-Y", "subset", "겹침@L000001", "외국인", "inferred", scope={"type": "law", "uid": "L000001"})])
    f = only(run(d3), "C2")                                                                # below both sides of the disjoint pair 국민 | 외국인
    assert f and "inherited" in f[0].message


def test_c2_ignores_relations_whose_scopes_share_no_unit():
    d = make_data(extra_terms=[term("국민@L000002", scope_type="law", scope="L000002")],
                  extra_rels=[rel("TR-X", "equal", "국민@L000002", "외국인", "inferred", scope={"type": "law", "uid": "L000002"})])
    assert not only(run(d), "C2")          # 국민@L000002 = 외국인 only in L000002; the disjointness TR-3 holds everywhere but is about 국민, a distinct term


def test_c3_disjoint_against_overlap_in_the_same_mode():
    d = make_data(extra_rels=[rel("TR-X", "overlap", "재외국민@L000001", "외국인", "inferred")])
    assert only(run(d), "C3")


def test_c4_proper_overlap_against_subset_and_equal():
    d = make_data(extra_rels=[rel("TR-X", "overlap", "국민", "사람", "inferred")])
    assert only(run(d), "C4")
    d2 = make_data(extra_rels=[rel("TR-X", "overlap", "재외국민@L000001", "사람", "inferred")])       # through the chain
    assert only(run(d2), "C4")


def both(x, y, status="inferred", n=0):
    """equal is never recorded: one subset record per direction"""
    return [rel(f"TR-X{n}", "subset", x, y, status), rel(f"TR-Y{n}", "subset", y, x, status)]


def test_c5_equal_across_categories_and_between_senses_of_one_homonym():
    d = make_data(extra_rels=both("국민", "법인"))
    assert "across categories" in only(run(d), "C5")[0].message
    d2 = make_data(extra_terms=[term("사용자#employer", category="role", sense="employer"), term("사용자#user", category="role", sense="user")],
                   extra_rels=both("사용자#employer", "사용자#user"))
    assert "homonym" in only(run(d2), "C5")[0].message
    d3 = make_data(extra_rels=[rel("TR-X", "subset", "국민", "법인", "inferred")])        # one direction is not equality
    assert not only(run(d3), "C5")


def test_c0_refuses_an_equal_record():
    d = make_data(extra_rels=[rel("TR-X", "equal", "국민", "사람", "inferred")])
    assert any("one subset record per direction" in f.message for f in only(run(d), "C0"))


def test_c6_sources():
    d = make_data(extra_rels=[rel("TR-X", "subset", "외국인", "사람", "statutory", kind="reading", evidence="외국인은 사람이다.")])
    assert only(run(d, units=UNITS, laws=LAWS), "C6")
    d2 = make_data(extra_rels=[rel("TR-X", "subset", "외국인", "사람", "inferred", evidence="없는 문장")])
    assert any("quote not in" in f.message for f in only(run(d2, units=UNITS, laws=LAWS), "C6"))
    rep = run(make_data(), units=UNITS, laws=LAWS)
    assert rep.graph_checked and run(make_data()).graph_checked is False


def test_c7_relation_scope_that_excludes_its_source_unit_is_reported():
    d = make_data(extra_rels=[rel("TR-X", "subset", "외국인", "사람", "inferred", scope={"type": "law", "uid": "L000002"}, evidence="외국인은 사람이다.")])
    assert only(run(d), "C7", "finding") and not only(run(d), "C7")


def test_c7_derived_relation_wider_than_a_relation_it_uses_is_a_conflict(monkeypatch):
    d = make_data()
    cl = Closure(d)
    good = cl.pairs()
    assert not only(check.run_checks(d, closure=cl), "C7")
    bad = [dict(p, scope={"type": "all", "uid": "*"}) if p["via"][:1] == ["TR-4"] else p for p in good]
    monkeypatch.setattr(cl, "pairs", lambda: bad)
    assert only(check.run_checks(d, closure=cl), "C7")


def test_c8_a_reading_that_conflicts_is_a_finding_not_a_conflict():
    rd_ok = {"id": "ok", "type": "overlap", "mode": "at_each_time", "holder_effect": "x", "text": "t", "support": [], "reported": []}
    rd_bad = {"id": "bad", "type": "subset", "direction": "b_in_a", "mode": "at_each_time", "text": "t", "support": [], "reported": []}
    d = make_data(extra_terms=[term("피의자2", category="role")],
                  extra_rels=[rel("TR-X", "disjoint", "국민", "외국인", "disputed", readings=[rd_ok, rd_bad])])
    rep = run(d)
    assert rep.conflicts == []                                              # the disputed row itself is in no closure
    f = only(rep, "C8", "finding")
    assert f and all("TR-X/bad" in x.message or "TR-X/ok" in x.message for x in f)
    assert any("TR-X/bad" in x.message for x in f)                          # external 외국인 ⊆ 국민 contradicts disjoint with TR-3


def test_c8_on_the_repository_seed_never_fails_the_build():
    rep = run(load.load_data())
    assert not rep.conflicts and all(f.severity == "finding" for f in rep.findings if f.check == "C8")


def test_report_json_lists_every_check_and_the_conflict_flag():
    j = run(make_data(extra_rels=[rel("TR-X", "subset", "사람", "국민", "inferred")])).to_json()
    assert set(j["checks"]) == {f"C{i}" for i in range(9)} and j["ok"] is False and j["conflicts"] >= 1
