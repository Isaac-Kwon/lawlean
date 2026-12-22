# SPDX-License-Identifier: Apache-2.0
"""HS3: seeded stratified sampling of (modality, attached verb) groups, packets and the open-coding sample.

All functions are pure and deterministic for a given seed: a group's draw depends only on its own rows and the seed (a string key
per group), not on the other groups or on the order they are visited, so a rerun with a bigger corpus changes only what changed.
"""
from __future__ import annotations

import random
from collections import defaultdict

PACKET_TARGET = 250
OPENCODE_N = 300
OPENCODE_TOP_GROUPS = 10
OPENCODE_PER_TOP_GROUP = 15


def row_key(h: dict) -> tuple:
    return (h["law_uid"], h["uid"], h["offset"])


def sample_group(rows: list[dict], k: int, seed: int, key: str) -> list[dict]:
    """All rows when len(rows) <= k, else k rows: strata are (kind, law), visited round-robin in a seeded order, one seeded random
    row from a stratum per visit, so the sample is spread over laws and kinds instead of following the biggest law."""
    rows = sorted(rows, key=row_key)
    if len(rows) <= k:
        return rows
    rng = random.Random(f"{seed}:{key}")
    strata: dict[tuple, list[dict]] = defaultdict(list)
    for h in rows:
        strata[(h["kind"], h["law_uid"])].append(h)
    order = sorted(strata)
    rng.shuffle(order)
    for s in order:
        rng.shuffle(strata[s])
    out: list[dict] = []
    while len(out) < k:
        for s in order:
            if strata[s]:
                out.append(strata[s].pop())
                if len(out) == k:
                    break
    return sorted(out, key=row_key)


def total_at(sizes: list[int], k: int) -> int:
    return sum(min(n, k) for n in sizes)


def choose_k(sizes: list[int], target: int) -> int:
    """The largest cap K with sum(min(n, K)) <= target (at least 1); the whole population when it already fits."""
    if total_at(sizes, max(sizes, default=1)) <= target:
        return max(sizes, default=1)
    lo, hi = 1, max(sizes)
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if total_at(sizes, mid) <= target:
            lo = mid
        else:
            hi = mid - 1
    return lo


def build_packets(lines: list[dict], modality: str, target: int = PACKET_TARGET) -> list[tuple[str, list[dict]]]:
    """[(<modality>_NN, lines)]: balanced packets of about `target` lines, one modality each. Lines are ordered by group so a
    packet holds whole stretches of one attached verb, and a group is cut only where a packet boundary falls."""
    rows = sorted(lines, key=lambda h: (h["attached"], row_key(h)))
    if not rows:
        return []
    n = max(1, round(len(rows) / target))
    size = -(-len(rows) // n)
    return [(f"{modality}_{i + 1:02d}", rows[i * size:(i + 1) * size]) for i in range(n) if rows[i * size:(i + 1) * size]]


def opencode_sample(lines: list[dict], seed: int, modality: str, n: int = OPENCODE_N, top: int = OPENCODE_TOP_GROUPS,
                    per: int = OPENCODE_PER_TOP_GROUP) -> list[dict]:
    """`n` lines of one modality's sample for open coding: `per` lines (seeded) from each of the `top` biggest groups, the rest a
    random tail over the other lines. The whole sample when it has no more than `n` lines. Ordered by pid for a stable file."""
    if len(lines) <= n:
        return sorted(lines, key=lambda h: h["pid"])
    by: dict[str, list[dict]] = defaultdict(list)
    for h in lines:
        by[h["attached"]].append(h)
    big = sorted(by, key=lambda g: (-len(by[g]), g))[:top]
    rng = random.Random(f"{seed}:opencode:{modality}")
    pick: list[dict] = []
    for g in big:
        rows = sorted(by[g], key=lambda h: h["pid"])
        pick += rng.sample(rows, min(per, len(rows)))
    taken = {h["pid"] for h in pick}
    rest = sorted((h for h in lines if h["pid"] not in taken), key=lambda h: h["pid"])
    pick += rng.sample(rest, min(n - len(pick), len(rest)))
    return sorted(pick, key=lambda h: h["pid"])
