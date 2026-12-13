# SPDX-License-Identifier: Apache-2.0
import random

from lawlean.lawmap import build


def test_zero_has_its_own_bin_and_bounds_increase():
    vals = [0] * 50 + list(range(1, 101))
    b = build.bin_edges(vals, 5)
    assert b[0] == 0 and b == sorted(set(b))
    assert build.bin_of(0, b) == 0
    assert build.bin_of(1, b) >= 1


def test_bins_monotone_and_equal_values_share_a_bin():
    rnd = random.Random(1)
    vals = [int(rnd.paretovariate(1.2)) for _ in range(2000)]
    b = build.bin_edges(vals, 5)
    last = -1
    for v in range(0, max(vals) + 1):
        k = build.bin_of(v, b)
        assert k >= last and 0 <= k < len(b)
        last = k
    assert build.bin_of(max(vals), b) == len(b) - 1


def test_bins_roughly_equal_counts():
    vals = list(range(1, 1001))
    b = build.bin_edges(vals, 5)
    counts = [0] * len(b)
    for v in vals:
        counts[build.bin_of(v, b)] += 1
    assert len(b) == 5                                  # the zero bin plus four positive bins
    assert max(counts[1:]) - min(counts[1:]) <= 1


def test_ties_collapse_bins_instead_of_splitting():
    b = build.bin_edges([1] * 100, 5)
    assert b == [0, 1]
    assert build.bin_of(1, b) == 1


def test_all_zero_and_empty():
    assert build.bin_edges([0, 0], 5) == [0]
    assert build.bin_edges([], 5) == [0]
    assert build.bin_of(0, [0]) == 0


def test_in_degrees_distinct_citing_laws():
    agg = {("A", "C", "ref"): {"weight": 5}, ("B", "C", "ref"): {"weight": 2}, ("A", "C", "deleg"): {"weight": 9}}
    n, w = build.in_degrees(agg, "ref")
    assert n["C"] == 2 and w["C"] == 7
