# SPDX-License-Identifier: Apache-2.0
"""Rank correlation, lift at the top decile and seeded bootstrap intervals (standard library; numpy is used for the
resampling when it is installed, which only makes large inputs faster).

Everything here describes association between a signal and an outcome over the same rows. It is not a precision or a
recall of the signal, and it says nothing about whether a flagged provision is defective."""
from __future__ import annotations

import math
import random
from typing import Sequence

try:                                    # optional: not a declared dependency of the package
    import numpy as _np
except ImportError:                     # pragma: no cover - depends on the environment
    _np = None

SEED = 20261219
REPS = 200
TOP = 0.10
CAP_STDLIB = 20_000                     # rows resampled per replicate without numpy (a seeded subsample of larger inputs)
CAP_NUMPY = 1_000_000


def ranks(values: Sequence[float]) -> list[float]:
    """Average ranks (1-based; ties share the mean of their ranks)."""
    order = sorted(range(len(values)), key=values.__getitem__)
    out = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        mean = (i + j) / 2 + 1
        for k in range(i, j + 1):
            out[order[k]] = mean
        i = j + 1
    return out


def pearson(a: Sequence[float], b: Sequence[float]) -> float | None:
    n = len(a)
    if n < 2:
        return None
    ma, mb = sum(a) / n, sum(b) / n
    sa = sum((x - ma) ** 2 for x in a)
    sb = sum((y - mb) ** 2 for y in b)
    if sa <= 0 or sb <= 0:
        return None
    return sum((x - ma) * (y - mb) for x, y in zip(a, b)) / math.sqrt(sa * sb)


def spearman(x: Sequence[float], y: Sequence[float]) -> float | None:
    """Spearman rank correlation; None when either side is constant or there are fewer than two pairs."""
    if len(x) != len(y):
        raise ValueError("x and y differ in length")
    return pearson(ranks(x), ranks(y))


def top_group(x: Sequence[float], share: float = TOP) -> tuple[list[bool], str]:
    """Membership of the top `share` of x. With ties at the cut the group is every row at or above the cut value; when the cut
    value is not above zero (most rows are zero) the group is the rows with x > 0 and the rule is "positive"."""
    n = len(x)
    if n == 0:
        return [], "empty"
    k = max(1, math.ceil(n * share))
    cut = sorted(x, reverse=True)[k - 1]
    if cut <= 0:
        return [v > 0 for v in x], "positive"
    return [v >= cut for v in x], "decile"


def lift(x: Sequence[float], y: Sequence[float], share: float = TOP) -> dict:
    """Lift of the outcome in the top group of the signal. `lift` compares the share of rows with outcome > 0; `lift_mean`
    compares the mean outcome. None when the top group is empty or the outcome is zero everywhere."""
    member, rule = top_group(x, share)
    n = len(x)
    top = sum(member)
    out = {"top_rule": rule, "top_n": top, "n": n, "base_rate": None, "top_rate": None, "lift": None,
           "base_mean": None, "top_mean": None, "lift_mean": None}
    if not n or not top:
        return out
    pos = sum(1 for v in y if v > 0)
    top_pos = sum(1 for v, m in zip(y, member) if m and v > 0)
    mean = sum(y) / n
    top_mean = sum(v for v, m in zip(y, member) if m) / top
    out.update(base_rate=pos / n, top_rate=top_pos / top, base_mean=mean, top_mean=top_mean)
    if pos:
        out["lift"] = (top_pos / top) / (pos / n)
    if mean > 0:
        out["lift_mean"] = top_mean / mean
    return out


def _np_ranks(a):
    order = _np.argsort(a, kind="stable")
    s = a[order]
    new = _np.empty(len(a), dtype=bool)
    new[0] = True
    new[1:] = s[1:] != s[:-1]
    start = _np.flatnonzero(new)
    end = _np.append(start[1:], len(a))
    avg = (start + end - 1) / 2 + 1
    r = _np.empty(len(a))
    r[order] = _np.repeat(avg, end - start)
    return r


def _np_spearman(x, y):
    rx, ry = _np_ranks(x), _np_ranks(y)
    sx, sy = rx - rx.mean(), ry - ry.mean()
    d = math.sqrt(float((sx * sx).sum()) * float((sy * sy).sum()))
    return float((sx * sy).sum()) / d if d > 0 else None


def _np_lift(x, y):
    n = len(x)
    k = max(1, math.ceil(n * TOP))
    cut = _np.partition(x, n - k)[n - k]
    member = (x > 0) if cut <= 0 else (x >= cut)
    top = int(member.sum())
    pos = int((y > 0).sum())
    mean = float(y.mean())
    if not top:
        return None, None
    top_pos = int(((y > 0) & member).sum())
    top_mean = float(y[member].sum()) / top
    return ((top_pos / top) / (pos / n) if pos else None), (top_mean / mean if mean > 0 else None)


def _pct(vals: list[float], p: float) -> float:
    vals = sorted(vals)
    i = p * (len(vals) - 1)
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return vals[lo] + (vals[hi] - vals[lo]) * (i - lo)


def interval(vals: list[float | None]) -> tuple[float | None, float | None]:
    ok = [v for v in vals if v is not None]
    if len(ok) < 20:                       # too few usable replicates to say anything
        return None, None
    return _pct(ok, 0.025), _pct(ok, 0.975)


def bootstrap(x: Sequence[float], y: Sequence[float], reps: int = REPS, seed: int = SEED) -> dict:
    """95% percentile intervals of rho, lift and lift_mean from `reps` seeded resamples of the pairs. The same seed gives the
    same intervals. Inputs longer than the cap are first cut to a seeded subsample of that size (`ci_n` says how many rows)."""
    n = len(x)
    out = {"ci_reps": reps, "ci_n": n, "rho_lo": None, "rho_hi": None, "lift_lo": None, "lift_hi": None,
           "lift_mean_lo": None, "lift_mean_hi": None}
    if n < 10 or reps < 1:
        return out
    rho, lf, lm = [], [], []
    if _np is not None:
        cap = CAP_NUMPY
        rng = _np.random.default_rng(seed)
        xa, ya = _np.asarray(x, dtype=float), _np.asarray(y, dtype=float)
        if n > cap:
            keep = rng.choice(n, cap, replace=False)
            xa, ya = xa[keep], ya[keep]
        m = len(xa)
        out["ci_n"] = m
        for _ in range(reps):
            idx = rng.integers(0, m, m)
            xs, ys = xa[idx], ya[idx]
            rho.append(_np_spearman(xs, ys))
            a, b = _np_lift(xs, ys)
            lf.append(a)
            lm.append(b)
    else:
        rnd = random.Random(seed)
        xs0, ys0 = list(x), list(y)
        if n > CAP_STDLIB:
            keep = rnd.sample(range(n), CAP_STDLIB)
            xs0, ys0 = [xs0[i] for i in keep], [ys0[i] for i in keep]
        m = len(xs0)
        out["ci_n"] = m
        for _ in range(reps):
            idx = [rnd.randrange(m) for _ in range(m)]
            xs, ys = [xs0[i] for i in idx], [ys0[i] for i in idx]
            rho.append(spearman(xs, ys))
            d = lift(xs, ys)
            lf.append(d["lift"])
            lm.append(d["lift_mean"])
    out["rho_lo"], out["rho_hi"] = interval(rho)
    out["lift_lo"], out["lift_hi"] = interval(lf)
    out["lift_mean_lo"], out["lift_mean_hi"] = interval(lm)
    return out


def terciles(sizes: Sequence[float]) -> list[int]:
    """Stratum 0, 1 or 2 of each row by the rank of its size (ties by position in the sorted order, so strata are equal in
    size up to one row)."""
    n = len(sizes)
    order = sorted(range(n), key=lambda i: (sizes[i], i))
    out = [0] * n
    for pos, i in enumerate(order):
        out[i] = min(2, pos * 3 // n) if n else 0
    return out


def within_strata(x: Sequence[float], y: Sequence[float], strata: Sequence[int]) -> float | None:
    """Mean of the Spearman correlations inside each stratum, weighted by stratum size: the association left once a size
    measure is held roughly fixed. None when no stratum has a defined correlation."""
    num = den = 0.0
    for s in sorted(set(strata)):
        idx = [i for i, t in enumerate(strata) if t == s]
        r = spearman([x[i] for i in idx], [y[i] for i in idx])
        if r is not None:
            num += r * len(idx)
            den += len(idx)
    return num / den if den else None


def verdict(rho: float | None, lo: float | None, hi: float | None, n: int, minimum: int = 100) -> str:
    """Class of a signal x outcome pair: associated, inverse, no_association (the interval holds 0) or too_few."""
    if n < minimum or rho is None or lo is None or hi is None:
        return "too_few"
    if lo > 0:
        return "associated"
    if hi < 0:
        return "inverse"
    return "no_association"
