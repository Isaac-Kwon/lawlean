"""Coverage gate: does a sym answer account for what the article text contains?

A rule-based omission check, not a correctness check. A failed article is a review candidate.

  slots      norms do not line up one-to-one with the article's norm slots
  proviso    a slot with a "다만" sentence has no exempt / alt / negation
  items      a 호 or 목 leaves no trace in the answer (no unit id, little shared wording)
  sanctions  a penalty / fine sentence without a matching sanctions entry
  mutatis    a 준용 sentence that the answer does not even mark
  formula    a formula that the sym parser rejects

Each check is "ok", "fail", "deferred" (marked by the answer, but the IR cannot yet express the content) or
"n/a". The gate is "fail" if any check fails, else "deferred" if any is deferred, else "pass".
"""
from __future__ import annotations

import json
import re

from .bridge import Parser, SymError, article_slots, make_uid

CHECKS = ("slots", "proviso", "items", "sanctions", "mutatis", "formula")
ITEM_OVERLAP = 0.25    # share of an item's character bigrams that must occur in the answer
_SANCTION = re.compile(r"(처한다|과태료를 부과한다|과료에 처|몰수한다|추징한다)")
_MUTATIS = re.compile(r"준용(한다|하며|하고|된다|되며)")
_HANGUL = re.compile(r"[가-힣]+")
_NEG = ("¬", "≠", "⊥")


def units(law_id: str, article: dict) -> list[dict]:
    """[{uid, kind, text}] for the article and everything below it."""
    out = []

    def walk(node, parts):
        parts = parts + [(node["kind"], node["num"], node["branch"])]
        out.append({"uid": make_uid(law_id, parts), "kind": node["kind"], "text": node.get("text") or ""})
        for child in node.get("children") or []:
            walk(child, parts)

    walk(article, [])
    return out


def _rows(answer: dict, key: str) -> list[dict]:
    v = answer.get(key)
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def _bigrams(text: str) -> set[str]:
    return {w[i:i + 2] for w in _HANGUL.findall(text) for i in range(len(w) - 1)}


def _tail(uid: str) -> str:
    """"L000001.A3.P2.I1" → "A3.P2.I1"."""
    return uid.split(".", 1)[-1]


def _mentions(blob: str, uid: str) -> bool:
    return re.search(re.escape(_tail(uid)) + r"(?![0-9_])", blob) is not None


def _formulas(answer: dict):
    for n in _rows(answer, "norms"):
        for f in ("subject", "cond", "act", "exempt", "alt"):
            if not n.get("skip") and n.get(f):
                yield f"{n.get('slot')}.{f}", n[f]
    for s in _rows(answer, "sanctions"):
        for f in ("subject", "trigger"):
            if s.get(f):
                yield f"{s.get('id')}.{f}", s[f]
    for d in _rows(answer, "deemings"):
        if d.get("who"):
            yield f"{d.get('id')}.who", d["who"]
    for v in _rows(answer, "vocab"):
        if v.get("def"):
            yield f"{v.get('name')}.def", v["def"]


def _check(status: str, detail=()) -> dict:
    return {"status": status, "detail": list(detail)}


def triage(law_id: str, article: dict, answer: dict) -> dict:
    """→ {"gate": pass|deferred|fail, "checks": {name: {status, detail}}}."""
    slots = article_slots(law_id, article)
    norms = {n.get("slot"): n for n in _rows(answer, "norms")}
    us = units(law_id, article)
    blob = json.dumps(answer, ensure_ascii=False)
    checks = {}

    want = [s["slot"] for s in slots]
    got = [n.get("slot") for n in _rows(answer, "norms")]
    checks["slots"] = _check("ok") if got == want else _check("fail", [f"want {len(want)} slots, got {len(got)}"])

    bad, later, seen = [], [], False
    for s in slots:
        if not s.get("proviso"):
            continue
        seen = True
        n = norms.get(s["slot"])
        if n is not None and n.get("skip"):
            later.append(s["unit"])
        elif n is None or not (n.get("exempt") or n.get("alt")
                               or any(c in f"{n.get('cond', '')} {n.get('act', '')}" for c in _NEG)):
            bad.append(s["unit"])
    checks["proviso"] = _check("fail", bad) if bad else _check("deferred", later) if later else \
        _check("ok" if seen else "n/a")

    wording = _bigrams(blob)
    items = [u for u in us if u["kind"] in ("item", "subitem") and not u["text"].strip().startswith("삭제")]
    missing = []
    for u in items:
        own = _bigrams(re.sub(r"<[^>]*>", "", u["text"]))
        if own and not _mentions(blob, u["uid"]) and len(own & wording) / len(own) < ITEM_OVERLAP:
            missing.append(u["uid"])
    checks["items"] = _check("fail", missing) if missing else _check("ok" if items else "n/a")

    # slot units carry per-호 penalties; the text search catches penalty sentences the slot hints miss
    need = [s["unit"] for s in slots if s["hint"] == "sanction"]
    have = _rows(answer, "sanctions")
    if need or any(_SANCTION.search(u["text"]) for u in us):
        lost = []
        if not have:
            lost = need or ["(article)"]
        elif len(need) > 1:
            names = " ".join(f"{h.get('id')} {h.get('src')}" for h in have)
            per_item = [x for x in need if ".I" in x]
            lost = [x for x in per_item if not _mentions(names, x)] if len(have) < len(need) else []
        checks["sanctions"] = _check("fail", lost) if lost else _check("ok")
    else:
        checks["sanctions"] = _check("n/a")

    has_mutatis = any(s["hint"] == "mutatis" for s in slots) or any(_MUTATIS.search(u["text"]) for u in us)
    if not has_mutatis:
        checks["mutatis"] = _check("n/a")
    elif any(n.get("skip") == "mutatis" for n in norms.values()) or "준용" in blob:
        checks["mutatis"] = _check("deferred", ["IR has no representation of the applied provisions"])
    else:
        checks["mutatis"] = _check("fail", ["준용 not marked"])

    errors = []
    for where, f in _formulas(answer):
        try:
            Parser(f).parse()
        except (SymError, TypeError, AttributeError) as e:
            errors.append(f"{where}: {str(e)[:80]}")
    checks["formula"] = _check("fail", errors) if errors else _check("ok")

    states = {c["status"] for c in checks.values()}
    gate = "fail" if "fail" in states else "deferred" if "deferred" in states else "pass"
    return {"gate": gate, "checks": checks}
