# SPDX-License-Identifier: Apache-2.0
"""The statute's own ceiling for a cited provision, from the sanction records of the extract_rules stage (X1.1).

A record (`sanctions.jsonl`) has the unit that names the penalty, its `category` (과태료, 과징금, 형벌), `amounts` (won with
the bound word "이하") and `breach.refs` (the provisions whose breach it sanctions). An annex row cites either the penalty
provision ("법 제108조제1항제1호", the usual form) or the violated duty; both are looked up."""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from . import amounts as _amounts

CAP_BOUNDS = (None, "이하", "미만", "이내")


def article_of(uid: str) -> str:
    parts = uid.split(".")
    return ".".join(parts[:2])


def related(a: str, b: str) -> bool:
    return a == b or a.startswith(b + ".") or b.startswith(a + ".")


class Caps:
    def __init__(self) -> None:
        self.by_unit: dict[str, list[dict]] = defaultdict(list)
        self.by_ref: dict[str, list[dict]] = defaultdict(list)
        self.records = 0

    def add(self, r: dict) -> None:
        if r.get("type") != "sanction" or r.get("category") not in ("과태료", "과징금"):
            return
        # The amounts of the record come from lawlean/extract/money.py, which reads "1천500만원" as 500만원; the head sentence
        # is read again with the annex amount reader. A record whose sentence has no sum (the sum is in the item) keeps its own.
        again = [a.won for a in _amounts.parse_won(r.get("head_sentence") or "") if a.bound in CAP_BOUNDS]
        caps = again or [a["won"] for a in r.get("amounts") or [] if a.get("kind") == "won" and a.get("bound") in CAP_BOUNDS]
        if not caps or not r.get("unit"):
            return
        rec = {"unit": r["unit"], "category": r["category"], "cap": max(caps), "sentence": (r.get("head_sentence") or "")[:200]}
        self.by_unit[article_of(r["unit"])].append(rec)
        for ref in ((r.get("breach") or {}).get("refs") or []):
            if ref.get("uid"):
                self.by_ref[article_of(ref["uid"])].append({**rec, "ref": ref["uid"]})
        self.records += 1

    @classmethod
    def load(cls, path: Path) -> "Caps":
        c = cls()
        with Path(path).open(encoding="utf-8") as fh:
            for line in fh:
                if '"type": "sanction"' in line:
                    c.add(json.loads(line))
        return c

    def lookup(self, uid: str, category: str | None) -> dict | None:
        """The highest ceiling for the provision `uid` and a category: {cap, unit, sentence, match} or None.
        Records at the cited unit, above it (a head sentence) or below it (its items and provisos) count together: a sentence
        of a paragraph can carry the limit another sentence of it (a proviso) lowers. Without such a record, one that sanctions
        the cited duty counts."""
        art = article_of(uid)
        pool = [r for r in self.by_unit.get(art, []) if category is None or r["category"] == category]
        direct = [r for r in pool if related(r["unit"], uid)]
        if direct:
            best = max(direct, key=lambda r: r["cap"])
            at = best["unit"] == uid or uid.startswith(best["unit"] + ".")
            return {"cap": best["cap"], "unit": best["unit"], "sentence": best["sentence"],
                    "match": "penalty_unit" if at else "penalty_below"}
        duty = [r for r in self.by_ref.get(art, []) if (category is None or r["category"] == category) and related(uid, r["ref"])]
        if duty:
            best = max(duty, key=lambda r: r["cap"])
            return {"cap": best["cap"], "unit": best["unit"], "sentence": best["sentence"], "match": "duty_ref"}
        return None
