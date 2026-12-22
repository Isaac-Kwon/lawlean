# SPDX-License-Identifier: Apache-2.0
"""Seeded 10% sample of unit records, stratified by code and unit type (조 / 항 / 호)."""
from __future__ import annotations

import math
import random
import re
from collections import defaultdict

UNIT_TYPES = ("조", "항", "호", "목", "기타")


def unit_type(rec: dict) -> str:
    """`unit_type` field if present, else read off the last component of the unit id (…제5항 → 항)."""
    t = rec.get("unit_type")
    if t:
        return str(t)
    uid = str(rec.get("unit_id", ""))
    m = re.findall(r"(?:제\s*)?\d+(?:의\d+)?\s*(조|항|호|목)", uid)
    if m:
        return m[-1]
    m = re.search(r"(조|항|호|목)$", uid)
    return m.group(1) if m else "기타"


def unit_code(rec: dict) -> str:
    c = rec.get("code")
    if c:
        return str(c)
    uid = str(rec.get("unit_id", ""))
    return re.split(r"[:/#|]", uid, maxsplit=1)[0] or "unknown"


def unit_stratum(rec: dict) -> tuple[str, str]:
    return unit_code(rec), unit_type(rec)


def sample_units(records: list[dict], fraction: float = 0.10, seed: int = 20261222) -> tuple[list[dict], dict]:
    """Return (sampled records in input order, info). Per stratum: ceil(fraction * n), at least 1, so every stratum
    is judged. The seed and per-stratum counts are in `info` for the manifest."""
    strata: dict[tuple, list[int]] = defaultdict(list)
    for i, r in enumerate(records):
        strata[unit_stratum(r)].append(i)
    rng = random.Random(seed)
    chosen: set[int] = set()
    table = {}
    for key in sorted(strata):
        idx = strata[key]
        k = min(len(idx), max(1, math.ceil(fraction * len(idx))))
        pick = rng.sample(idx, k)
        chosen.update(pick)
        table["/".join(key)] = {"units": len(idx), "sampled": k}
    out = [records[i] for i in sorted(chosen)]
    info = {"seed": seed, "fraction": fraction, "total": len(records), "sampled": len(out),
            "rule": "per stratum ceil(fraction*n), min 1; random.Random(seed).sample over input order",
            "strata": table}
    return out, info
