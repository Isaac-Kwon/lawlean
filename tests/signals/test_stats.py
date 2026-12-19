# SPDX-License-Identifier: Apache-2.0
import random

import pytest

from lawlean.signals import stats


def test_ranks_share_the_mean_of_ties():
    assert stats.ranks([10, 20, 20, 30]) == [1.0, 2.5, 2.5, 4.0]


def test_spearman_known_values():
    assert stats.spearman([1, 2, 3, 4, 5], [2, 4, 6, 8, 10]) == pytest.approx(1.0)
    assert stats.spearman([1, 2, 3, 4, 5], [5, 4, 3, 2, 1]) == pytest.approx(-1.0)
    assert stats.spearman([1, 2, 3, 4], [1, 3, 2, 4]) == pytest.approx(0.8)
    assert stats.spearman([1, 1, 1], [1, 2, 3]) is None and stats.spearman([1], [1]) is None


def test_top_group_and_lift():
    x = list(range(100))
    y = [1 if v >= 95 else 0 for v in x] + []
    member, rule = stats.top_group(x)
    assert rule == "decile" and sum(member) == 10
    d = stats.lift(x, y)
    assert d["top_rate"] == pytest.approx(0.5) and d["base_rate"] == pytest.approx(0.05) and d["lift"] == pytest.approx(10.0)


def test_top_group_of_mostly_zero_signal_is_the_positive_rows():
    x = [0] * 95 + [1, 2, 3, 4, 5]
    member, rule = stats.top_group(x)
    assert rule == "positive" and sum(member) == 5
    y = [0] * 95 + [1, 1, 0, 0, 0]
    assert stats.lift(x, y)["lift"] == pytest.approx((2 / 5) / (2 / 100))


def test_lift_without_outcome_is_none():
    assert stats.lift([1, 2, 3], [0, 0, 0])["lift"] is None and stats.lift([], [])["top_n"] == 0


def make(n=400, noise=1.0, seed=3):
    r = random.Random(seed)
    x = [r.random() for _ in range(n)]
    return x, [v * 5 + r.gauss(0, noise) for v in x]


def test_bootstrap_is_seeded_and_brackets_the_estimate():
    x, y = make()
    a, b = stats.bootstrap(x, y, 60, 7), stats.bootstrap(x, y, 60, 7)
    assert a == b
    assert stats.bootstrap(x, y, 60, 8) != a
    rho = stats.spearman(x, y)
    assert a["rho_lo"] < rho < a["rho_hi"] and a["rho_lo"] > 0.5 and a["ci_n"] == 400


def test_bootstrap_of_noise_holds_zero():
    r = random.Random(5)
    x, y = [r.random() for _ in range(300)], [r.random() for _ in range(300)]
    ci = stats.bootstrap(x, y, 80, 1)
    assert ci["rho_lo"] < 0 < ci["rho_hi"]
    assert stats.verdict(stats.spearman(x, y), ci["rho_lo"], ci["rho_hi"], 300) == "no_association"


def test_bootstrap_without_numpy_matches_in_spirit(monkeypatch):
    x, y = make(300)
    monkeypatch.setattr(stats, "_np", None)
    a = stats.bootstrap(x, y, 60, 7)
    assert a == stats.bootstrap(x, y, 60, 7) and a["rho_lo"] > 0.5


def test_stdlib_cap(monkeypatch):
    monkeypatch.setattr(stats, "_np", None)
    monkeypatch.setattr(stats, "CAP_STDLIB", 150)
    x, y = make(400)
    assert stats.bootstrap(x, y, 30, 1)["ci_n"] == 150


def test_verdict_classes():
    assert stats.verdict(0.4, 0.3, 0.5, 500) == "associated"
    assert stats.verdict(-0.4, -0.5, -0.3, 500) == "inverse"
    assert stats.verdict(0.0, -0.1, 0.1, 500) == "no_association"
    assert stats.verdict(0.9, 0.8, 1.0, 20) == "too_few" and stats.verdict(None, None, None, 500) == "too_few"


def test_within_strata_removes_a_size_effect():
    r = random.Random(2)
    size = [i for i in range(300)]
    x = [(s // 100) * 100 + r.gauss(0, 5) for s in size]          # both follow the size stratum and nothing else
    y = [(s // 100) * 100 + r.gauss(0, 5) for s in size]
    assert stats.spearman(x, y) > 0.8
    assert abs(stats.within_strata(x, y, stats.terciles(size))) < 0.3
