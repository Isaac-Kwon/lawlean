# SPDX-License-Identifier: Apache-2.0
"""Seeded mutants of interpretation records (calibration of the judge).

Same idea as lawlean.leangen.mutants (swap modality, drop a proviso, swap the actor, drop an operand), applied to the
record's reading text instead of a sym document: the altered copy keeps the unit id, the judge sees it as one more
packet, and the report says what share of the altered copies the judge flagged. Operators are rule based; each one
names the error type a good judge should give.
"""
from __future__ import annotations

import copy
import random
import re

from .packets import dedupe_records, make_packet, packet_id, require_text, statute_text, unique_ids

MODALITY = [("하여서는 아니 된다", "하여야 한다"), ("하여야 한다", "하여서는 아니 된다"), ("할 수 있다", "하여야 한다"),
            ("해서는 안 된다", "해야 한다"), ("해야 한다", "해서는 안 된다"), ("may not", "shall"), ("must not", "must"),
            ("shall not", "shall"), ("shall", "may"), ("may", "shall")]
ACTORS = [("대통령", "국무총리"), ("국무총리", "대통령"), ("국가", "지방자치단체"), ("지방자치단체", "국가"),
          ("법원", "검사"), ("검사", "법원"), ("채권자", "채무자"), ("채무자", "채권자"), ("매도인", "매수인"),
          ("매수인", "매도인"), ("임대인", "임차인"), ("임차인", "임대인")]
SCOPE = [("모든", "일부"), ("각 호", "어느 하나"), ("및", "또는"), ("all", "some"), ("every", "any")]
EXTRA = ["이를 위반한 자는 형사처벌을 받는다.", "다만 천재지변의 경우에는 그러하지 아니하다.", "This duty also binds foreign bodies."]
OPERATORS = ("polarity", "exception", "numbers", "references", "actors", "scope", "over-claim", "missing")
EXPECTED = {"polarity": "polarity", "exception": "missing", "numbers": "sense", "references": "binding",
            "actors": "binding", "scope": "scope", "over-claim": "over-claim", "missing": "missing"}


def _sub_first(s: str, pairs, rng) -> tuple[str, str] | None:
    hits = [(a, b) for a, b in pairs if a in s]
    if not hits:
        return None
    a, b = rng.choice(hits)
    return s.replace(a, b, 1), f"{a} → {b}"


def _apply(op: str, reading: list[str], rng: random.Random):
    """(new reading list, description) or None when the operator does not apply."""
    if not reading:
        return None
    order = list(range(len(reading)))
    rng.shuffle(order)
    if op == "over-claim":
        extra = rng.choice(EXTRA)
        return reading + [extra], f"add: {extra}"
    if op == "missing":
        if len(reading) < 2:
            return None
        j = rng.choice(order)
        return reading[:j] + reading[j + 1:], f"drop reading item {j}: {reading[j][:40]}"
    for j in order:
        s = reading[j]
        new = None
        if op == "polarity":
            r = _sub_first(s, MODALITY, rng)
            new = r
        elif op == "actors":
            new = _sub_first(s, ACTORS, rng)
        elif op == "scope":
            new = _sub_first(s, SCOPE, rng)
        elif op == "numbers":
            ms = list(re.finditer(r"\d+", s))
            if ms:
                m = rng.choice(ms)
                v = int(m.group())
                nv = v * 2 if v > 1 else v + 1
                new = (s[:m.start()] + str(nv) + s[m.end():], f"{v} → {nv}")
        elif op == "references":
            ms = list(re.finditer(r"제(\d+)조", s))
            if ms:
                m = rng.choice(ms)
                v = int(m.group(1))
                new = (s[:m.start()] + f"제{v + 1}조" + s[m.end():], f"제{v}조 → 제{v + 1}조")
        elif op == "exception":
            m = re.search(r"(다만|단서|except|unless|provided that)[^.。]*[.。]?", s, re.I)
            if m:
                new = (s[:m.start()] + s[m.end():], f"drop proviso: {m.group()[:40]}")
        if new:
            return reading[:j] + [new[0].strip()] + reading[j + 1:], f"item {j}: {new[1]}"
    return None


def make_mutants(records: list[dict], seed: int, texts: dict | None = None, n: int | None = None) -> tuple[list[dict], dict]:
    """One mutant per record at most, operators tried in seeded random order. Returns (packets, key entries)."""
    rng = random.Random(seed ^ 0x5EED)
    recs, _ = dedupe_records(records)
    rng.shuffle(recs)
    packets, key, skipped = [], {}, 0
    for r in recs:
        if n is not None and len(packets) >= n:
            break
        text = statute_text(r, texts)
        if text is None:
            skipped += 1
            continue
        require_text(r["unit_id"], text)
        ops = list(OPERATORS)
        rng.shuffle(ops)
        reading = [x if isinstance(x, str) else str(x.get("text", x)) for x in r.get("reading") or []]
        for op in ops:
            res = _apply(op, reading, rng)
            if res:
                m = copy.deepcopy(r)
                m["reading"] = res[0]
                variant = f"mut:{op}"
                p = make_packet(m, text, seed, variant)
                packets.append(p)
                key[p["packet_id"]] = {"unit_id": r["unit_id"], "variant": variant, "operator": op,
                                       "expected_error": EXPECTED[op], "description": res[1]}
                break
        else:
            skipped += 1
    unique_ids(packets, key)
    return packets, key


def flagged(v: dict) -> bool:
    """A verdict finds a problem when it sets review_candidate, lists an error, or scores any item 0."""
    return bool(v.get("review_candidate") or v.get("errors") or any(s == 0 for s in (v.get("scores") or {}).values()))


def mutant_report(verdicts: list[dict], key: dict) -> dict:
    """Found rate of mutants (per operator, and error-type match), and the flag rate on unaltered packets."""
    by = {}
    for v in verdicts:
        by.setdefault(v["packet_id"], []).append(v)
    ops: dict[str, dict] = {}
    ctrl_n = ctrl_f = 0
    for pid, k in key.items():
        vs = by.get(pid)
        if not vs:
            continue
        if k["variant"] == "orig":
            ctrl_n += 1
            ctrl_f += any(flagged(v) for v in vs)
            continue
        d = ops.setdefault(k["operator"], {"n": 0, "found": 0, "type_match": 0})
        d["n"] += 1
        hit = any(flagged(v) for v in vs)
        d["found"] += hit
        d["type_match"] += any(e.get("type") == k["expected_error"] for v in vs for e in v.get("errors") or [])
    n = sum(d["n"] for d in ops.values())
    f = sum(d["found"] for d in ops.values())
    return {"mutants_judged": n, "found": f, "found_rate": round(f / n, 3) if n else None,
            "per_operator": ops, "controls_judged": ctrl_n, "controls_flagged": ctrl_f,
            "control_flag_rate": round(ctrl_f / ctrl_n, 3) if ctrl_n else None}
