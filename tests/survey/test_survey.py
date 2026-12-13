# SPDX-License-Identifier: Apache-2.0
"""Regression tests of the parsing-only surveys (PA1, PA2, PA4, PA7) on tiny hand-made inputs."""
from __future__ import annotations

from lawlean.survey import abbrev, complexity, delegscope, network
from lawlean.survey import common

RING = ["a", "b", "c", "d"]
OUT = {"a": ["b"], "b": ["c"], "c": ["a", "d"], "d": []}


def test_pagerank_sums_to_one_and_ring_is_uniform():
    pr = network.pagerank(RING, OUT)
    assert abs(sum(pr.values()) - 1) < 1e-9
    ring = network.pagerank(["x", "y", "z"], {"x": ["y"], "y": ["z"], "z": ["x"]})
    assert max(ring.values()) - min(ring.values()) < 1e-9


def test_kcore_triangle_with_tail():
    und = {"a": {"b", "c"}, "b": {"a", "c"}, "c": {"a", "b", "d"}, "d": {"c"}}
    k = network.kcore(RING, und)
    assert (k["a"], k["b"], k["c"], k["d"]) == (2, 2, 2, 1)


def test_scc_finds_the_cycle():
    comps = sorted(sorted(c) for c in network.scc(RING, OUT))
    assert comps == [["a", "b", "c"], ["d"]]


def test_burden_counts_by_distance_and_weights_near_laws():
    res = network.burden(RING, OUT, {v: 1 for v in RING})
    laws, arts, depth, d1, d2, d3, weighted = res["a"]
    assert (laws, arts, depth, (d1, d2, d3)) == (3, 3, 3, (1, 1, 1))     # a -> b -> c -> d, and c -> a
    assert weighted == 1.75                                              # 1 + 0.5 + 0.25
    assert res["d"][0] == 0 and res["d"][6] == 0


def test_louvain_and_betweenness_are_seeded():
    w = {("a", "b"): 1.0, ("b", "a"): 1.0, ("b", "c"): 1.0, ("c", "b"): 1.0, ("a", "c"): 1.0, ("c", "a"): 1.0,
         ("d", "e"): 1.0, ("e", "d"): 1.0}
    nodes = ["a", "b", "c", "d", "e"]
    c1, c2 = network.louvain(nodes, w, 7), network.louvain(nodes, w, 7)
    assert c1 == c2
    assert c1["a"] == c1["b"] == c1["c"] != c1["d"]
    assert network.betweenness(RING, OUT, 4, 1) == network.betweenness(RING, OUT, 4, 1)


def test_paren_depth_and_unit_depth():
    assert complexity.paren_depth("가(나(다)라)마") == 2
    assert complexity.paren_depth("가나다") == 0
    assert complexity.unit_depth("L1.A3.P1.I2") == 3


def test_sentences_skips_boxed_text():
    assert len(complexity.sentences("가나다한다. 라마바한다.")) == 2


def test_abbrev_standalone_rules():
    t = "소유자등은 소유자등임을 밝히고 갑소유자등과 다르다"
    assert abbrev.standalone_at(t, "소유자등", 0)
    assert not abbrev.standalone_at(t, "소유자등", t.index("갑소유자등") + 1)
    assert abbrev.in_corner("「소유자등 법」", 3)
    assert abbrev.find_standalone("「가나 법」 가나는", "가나", 0, 12, names=True) == [7]


def test_delegscope_classes():
    rules = delegscope.load_rules()
    assert all(r["reason"] for r in rules), "every rule needs a reason"
    assert delegscope.classify("방법ㆍ절차 (대통령령으로 정하는 바)", "decided", rules)[0] == "procedure"
    assert delegscope.classify("이 법 시행에 필요한 사항", "decided", rules)[0] == "blanket"
    assert delegscope.classify("사항", "decided", rules)[0] == "blanket"
    assert delegscope.classify("기준", "decided", rules)[0] == "stated"
    assert delegscope.classify(None, "undecided", rules, "restates_parent_wording") == (
        "unclassified", "NONE", "restates_parent_wording")


def test_instrument_group():
    assert delegscope.instrument_group("행정안전부령") == "부령"
    assert delegscope.instrument_group("총리령") == "부령"
    assert delegscope.instrument_group("조례") == "조례"


def test_sample_rows_is_seeded_and_capped():
    rows = [{"k": str(i)} for i in range(100)]
    a, b = common.sample_rows(rows, "k", 5), common.sample_rows(list(reversed(rows)), "k", 5)
    assert a == b and len(a) == common.SAMPLE_N


def test_merge_judgements_keys_by_group():
    s = [{"key": "x|y"}]
    out = common.merge_judgements(s, {"rows": {"g|x|y": {"verdict": "correct", "reason": "r"}}}, "g")
    assert out[0]["verdict"] == "correct" and out[0]["group"] == "g"
    assert common.merge_judgements(s, None, "g")[0]["verdict"] == ""
