# SPDX-License-Identifier: Apache-2.0
"""Per-concept distribution of values across laws, split by in-force status (never mixed).

Key = (concept, value type [with the count word or amount unit], comparison, base, anchor). Every occurrence is added with
the force of its unit (`not_yet_in_force` values are a table of their own: a staged article such as 법원조직법 제4조
with its new justice count never moves the in-force figures). Per (key, force): n, laws, distinct values, min / median /
max (ordered on the middle of the quantity, equality stays on the canonical value), the mode and the top values.
Outliers: for a (key, force) with at least MIN_N occurrences in at least MIN_LAWS laws, a value outside the log-scale
1.5 x IQR fence. They are review candidates: a different number may be what the law means.
"""
from __future__ import annotations

import math
from collections import Counter, defaultdict

from lawlean.survey import common
from lawlean.survey.common import IN_FORCE, LATER

from . import values as V

MIN_N = 20
MIN_LAWS = 3
EXAMPLES = 3


def label(o: dict) -> str:
    u = V.unit_key(o["v"])
    return o["vtype"] + (":" + u if u else "")


def key_of(concept: str, o: dict) -> tuple:
    return (concept, label(o), o["cmp"], o["base"], o["anchor"])


class Dist:
    def __init__(self) -> None:
        self.g: dict[tuple, dict] = {}
        self.unnamed = Counter()
        self.staged: list[dict] = []

    def add(self, concept: str, o: dict, force: str, uid: str, law: str, flag: dict) -> None:
        if not concept:
            self.unnamed[force] += 1
            return
        if force == LATER:
            self.staged.append({"concept": concept, "vtype": label(o), "cmp": o["cmp"], "value": o["show"], "uid": uid,
                                "article": common.article_of(uid), "law_uid": law, "effective": flag.get("effective", ""),
                                "basis": flag.get("basis", ""), "surface": o["surface"]})
        grp = self.g.setdefault(key_of(concept, o), {IN_FORCE: {"v": {}, "laws": set()}, LATER: {"v": {}, "laws": set()}})
        f = grp[force]
        f["laws"].add(law)
        rec = f["v"].get(V.vkey(o))
        if rec is None:
            rec = f["v"][V.vkey(o)] = {"n": 0, "show": o["show"], "x": V.scalar(o), "uids": []}
        rec["n"] += 1
        if len(rec["uids"]) < EXAMPLES:
            rec["uids"].append(uid)

    def rows(self) -> list[dict]:
        out = []
        for k, grp in sorted(self.g.items()):
            for force in (IN_FORCE, LATER):
                f = grp[force]
                if not f["v"]:
                    continue
                recs = sorted(f["v"].values(), key=lambda r: (r["x"], r["show"]))
                n = sum(r["n"] for r in recs)
                half, acc, med = (n + 1) / 2, 0, recs[-1]
                for r in recs:
                    acc += r["n"]
                    if acc >= half:
                        med = r
                        break
                top = sorted(recs, key=lambda r: (-r["n"], r["x"]))
                out.append({"concept": k[0], "vtype": k[1], "cmp": k[2], "base": k[3], "anchor": k[4], "force": force, "n": n,
                            "laws": len(f["laws"]), "distinct": len(recs), "min": recs[0]["show"], "median": med["show"],
                            "max": recs[-1]["show"], "mode": top[0]["show"], "mode_share": round(top[0]["n"] / n, 4),
                            "top_values": " | ".join(f"{r['show']}:{r['n']}" for r in top[:6])})
        return out

    def outliers(self) -> list[dict]:
        out = []
        for k, grp in sorted(self.g.items()):
            for force in (IN_FORCE, LATER):
                f = grp[force]
                n = sum(r["n"] for r in f["v"].values())
                if n < MIN_N or len(f["laws"]) < MIN_LAWS:
                    continue
                pos = [(math.log(r["x"]), r) for r in f["v"].values() if r["x"] > 0]
                xs = sorted(x for x, r in pos for _ in range(r["n"]))
                if len(xs) < MIN_N:
                    continue
                q = lambda p: xs[min(len(xs) - 1, int(p * (len(xs) - 1) + 0.5))]
                q1, q3 = q(0.25), q(0.75)
                lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
                for x, r in sorted(pos, key=lambda t: t[0]):
                    if x < lo - 1e-9 or x > hi + 1e-9:
                        out.append({"concept": k[0], "vtype": k[1], "cmp": k[2], "base": k[3], "anchor": k[4], "force": force,
                                    "value": r["show"], "n_value": r["n"], "n_group": n, "laws_group": len(f["laws"]),
                                    "side": "low" if x < lo else "high", "fence_low": round(math.exp(lo), 4),
                                    "fence_high": round(math.exp(hi), 4), "examples": " ".join(r["uids"])})
        return out
