# SPDX-License-Identifier: Apache-2.0
"""Proportions, intervals and agreement used by the annotation reports. Pure functions."""
from __future__ import annotations

import math
from collections import Counter, defaultdict
from statistics import NormalDist

Z95 = 1.959963984540054


def wilson(p: float, n: float, z: float = Z95) -> tuple[float, float] | None:
    """Wilson score interval of a proportion p seen in n (n may be a Kish effective size); None when n is 0."""
    if n <= 0:
        return None
    z2 = z * z
    mid = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = z * math.sqrt(max(p * (1 - p), 0.0) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return max(0.0, mid - half), min(1.0, mid + half)


def z_bonferroni(m: int, alpha: float = 0.05) -> float:
    """z of a two-sided interval that holds for m intervals together at level alpha."""
    return NormalDist().inv_cdf(1 - alpha / (2 * max(m, 1)))


def kish(weights) -> float:
    """Kish effective sample size (sum w)^2 / sum w^2."""
    s = s2 = 0.0
    for w in weights:
        s, s2 = s + w, s2 + w * w
    return s * s / s2 if s2 else 0.0


def shares(rows: list[tuple[str | None, float]]) -> list[dict]:
    """rows: (label, weight), one per line. Per label: n, sample share, weighted share, and the Wilson interval of the
    weighted share at the Kish effective n of all rows. A None label counts in the denominator but gets no row."""
    if not rows:
        return []
    total = sum(w for _, w in rows)
    neff = kish(w for _, w in rows)
    n, ws = Counter(), defaultdict(float)
    for label, w in rows:
        if label is not None:
            n[label] += 1
            ws[label] += w
    out = []
    for label in sorted(n, key=lambda k: (-ws[k], k)):
        p = ws[label] / total
        lo, hi = wilson(p, neff)
        out.append({"label": label, "n": n[label], "sample_share": n[label] / len(rows), "weighted_share": p, "low": lo, "high": hi})
    return out


def kappa(pairs: list[tuple[str, str]]) -> dict:
    """Cohen's kappa of paired labels: {n, agree, observed, kappa}. kappa is None when it is undefined (no pairs, or both
    labellers gave one and the same single label)."""
    n = len(pairs)
    if not n:
        return {"n": 0, "agree": 0, "observed": None, "kappa": None}
    agree = sum(a == b for a, b in pairs)
    a, b = Counter(x for x, _ in pairs), Counter(y for _, y in pairs)
    po = agree / n
    pe = sum(a[k] * b[k] for k in a) / (n * n)
    return {"n": n, "agree": agree, "observed": po, "kappa": None if pe >= 1 else (po - pe) / (1 - pe)}
