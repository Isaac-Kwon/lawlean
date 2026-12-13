# SPDX-License-Identifier: Apache-2.0
from lawlean.lawmap import build


def law(uid, kind="법률", parent=None, ministry="법무부", **kw):
    return {"uid": uid, "law_id": uid[1:], "mst": 1, "title": uid, "kind": kind, "ministries": [ministry] if ministry else [],
            "parent_uid": parent, "n_articles": 3, "file": "kr\\x\\법률.md", **kw}


def test_fold_children_and_top():
    parent = {"L1": None, "L2": "L1", "L3": "L2", "L4": "L1", "L5": None}
    kids, top = build.fold(parent)
    assert kids == {"L1": ["L2", "L4"], "L2": ["L3"]}
    assert top == {"L1": "L1", "L2": "L1", "L3": "L1", "L4": "L1", "L5": "L5"}


def test_resolve_parents_drops_unknown_parent_and_cycles():
    laws = [law("L1", parent="L2"), law("L2", parent="L1"), law("L3", "대통령령", parent="L99"), law("L4", "대통령령", parent="L1")]
    res = build.resolve_parents(laws, {})
    assert res["L3"] == (None, "none")                       # parent not in the corpus
    assert res["L1"][0] is None or res["L2"][0] is None      # the cycle is broken
    kids, top = build.fold({u: p for u, (p, _) in res.items()})   # terminates, every law has a top
    assert set(top) == {"L1", "L2", "L3", "L4"}


def test_fallback_only_for_parentless_subordinates():
    laws = [law("L1"), law("L2", "대통령령"), law("L3", "대법원규칙")]
    res = build.resolve_parents(laws, {"L2": "L1", "L3": "L1"})
    assert res["L2"] == ("L1", "lsStmd")
    assert res["L3"] == (None, "none")                       # a court rule has no statute above it by kind


def test_is_subordinate():
    for k in ("대통령령", "총리령", "각령", "국토교통부령", "경제기획원령"):
        assert build.is_subordinate(k)
    for k in ("법률", "헌법", "대법원규칙", "감사원규칙", "군정법령", "대통령긴급명령"):
        assert not build.is_subordinate(k)


LSSTMD = {"법령체계도": {"상하위법": {"법률": {"기본정보": {"법령ID": "000001"},
          "시행령": {"기본정보": {"법령ID": "000002"}, "행정규칙": {"고시": {"기본정보": {"행정규칙ID": "9"}}},
                    "시행규칙": {"기본정보": {"법령ID": "000003"}}}}}}}


def test_lsstmd_parents():
    assert build.lsstmd_parents(LSSTMD) == {"000002": "000001", "000003": "000002"}


def test_edges_aggregate_cross_law_only_with_samples():
    recs = [{"src": "L1.A1", "kind": "ref", "dst": "L2.A5"}, {"src": "L1.A2", "kind": "ref", "dst": "L2.A5"},
            {"src": "L1.A3", "kind": "ref", "dst": "L2.A6"}, {"src": "L1.A4", "kind": "ref", "dst": "L2.A7"},
            {"src": "L1.A9", "kind": "ref", "dst": "L1.A1"}, {"src": "L1.A9", "kind": "ref", "dst": None},
            {"src": "L2.A1.P1", "kind": "delegation", "dst_law": "L3"}, {"src": "L2.A2", "kind": "delegation", "dst_law": None},
            {"src": "L2.A2", "kind": "mutatis", "targets": ["L5.A1"]}]
    agg, skipped = build.aggregate_edges(recs)
    assert agg[("L1", "L2", "ref")]["weight"] == 4
    assert len(agg[("L1", "L2", "ref")]["samples"]) == build.SAMPLES
    assert agg[("L2", "L3", "deleg")]["samples"] == [["L2.A1.P1", None]]
    assert set(agg) == {("L1", "L2", "ref"), ("L2", "L3", "deleg")}
    assert skipped["ref_same_law"] == 1 and skipped["ref_unresolved"] == 1 and skipped["deleg_no_law"] == 1
    assert skipped["mutatis_not_mapped"] == 1
    assert sum(a["weight"] for a in agg.values()) + sum(skipped.values()) == len(recs)


def test_findings_counts():
    c = build.count_findings([("L1", "a"), ("L1", "a"), ("L1", "b"), ("L2", "a")])
    assert c["L1"] == {"total": 3, "by": {"a": 2, "b": 1}}
