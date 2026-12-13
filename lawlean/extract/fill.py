# SPDX-License-Identifier: Apache-2.0
"""A rule-filled copy of a model answer: what the rules decided and the coverage gate found missing is added;
nothing of the model's answer is changed or removed. Every added entry carries "by": "rule"."""
from __future__ import annotations

import copy
import re

from . import compare

RULE = "fill/1"
FILLABLE = ("sanctions", "delegation", "deeming", "mutatis")


def _name(kind: str, uid: str, k: int = 0) -> str:
    return f"규칙{kind}_{compare.tail(uid).replace('.', '_')}" + (f"_{k}" if k else "")


def _list(answer: dict, key: str) -> list:
    v = answer.get(key)
    answer[key] = list(v) if isinstance(v, list) else []
    return answer[key]


def _prim(name: str, uid: str, gloss: str) -> dict:
    return {"name": name, "arity": 1, "kind": "prim", "src": uid, "gloss": gloss[:200], "by": "rule"}


def fillable_sanction(r: dict) -> bool:
    """Sort known, and the breached provisions decided or no violation claimed."""
    if r["type"] != "sanction" or not r.get("category") or not r.get("condition"):
        return False
    return r["breach"]["status"] == "decided" or "위반" not in r["condition"]


def _sanctions(out: dict, records: list[dict]) -> int:
    have = " ".join(f"{m.get('id')} {m.get('src')}" for m in compare.rows_of(out))
    n = 0
    seen = set()
    for r in records:
        uid = r["unit"]
        if not fillable_sanction(r) or compare.mentions(have, uid) or uid in seen:
            continue
        seen.add(uid)
        refs = [x["uid"] for x in r["breach"]["refs"]] if r["breach"]["status"] == "decided" else []
        own = r["article"].split(".")[0] + "."
        targets = [x[len(own):] if x.startswith(own) else x for x in refs if "." in x]
        vocab = _list(out, "vocab")
        subject = _name("수범자", uid)
        vocab.append(_prim(subject, uid, r["condition"]))
        if targets:
            trigger = " ∨ ".join(f"@breach[{t}](x)" for t in targets)
        else:
            vocab.append(_prim(_name("요건", uid), uid, r["condition"]))
            trigger = _name("요건", uid) + "(x)"
        won = [a["won"] for a in r["amounts"] if a["kind"] == "won" and a["bound"] != "이상"]
        _list(out, "sanctions").append({
            "id": compare.tail(uid), "src": uid, "sort": r["category"], "imposer": r.get("imposer") or "미상",
            "mandatory": r["mandatory"], "subject": f"{subject}(x)", "trigger": trigger,
            "cap": [{"when": "⊤", "won": max(won)}] if won else [], "by": "rule", "rule": r["rule"]})
        n += 1
    return n


def _delegations(out: dict, records: list[dict]) -> int:
    n = 0
    count: dict[str, int] = {}
    for r in records:
        if r["status"] != "decided":
            continue
        count[r["unit"]] = k = count.get(r["unit"], 0) + 1
        _list(out, "vocab").append({"name": _name("위임", r["unit"], k), "arity": 1, "kind": "delegated",
                                    "src": r["unit"], "instrument": r["instrument"], "what": r["what"], "by": "rule"})
        n += 1
    return n


def _deemings(out: dict, records: list[dict]) -> int:
    n = 0
    seen = set()
    for r in records:
        uid = r["unit"]
        if r["status"] != "decided" or uid in seen:
            continue
        seen.add(uid)
        who = _name("대상", uid)
        _list(out, "vocab").append(_prim(who, uid, r["who"]))
        scope = {"allPenal": True} if r["all_penal"] else {"uids": r["scope_uids"]}
        _list(out, "deemings").append({"id": compare.tail(uid), "src": uid, "as": r["as"], "who": f"{who}(x)",
                                       "scope": scope, "by": "rule", "rule": r["rule"]})
        n += 1
    return n


def fill(answer: dict, records: dict[str, list[dict]], failing: set[str]) -> tuple[dict, dict[str, int]]:
    """records: {"sanctions": [...], "delegation": [...], "deeming": [...], "mutatis": [...]} of the article."""
    out = copy.deepcopy(answer)
    added = {}
    if "sanctions" in failing:
        added["sanctions"] = _sanctions(out, records["sanctions"])
    if "delegation" in failing:
        added["delegation"] = _delegations(out, records["delegation"])
    if "deeming" in failing:
        added["deeming"] = _deemings(out, records["deeming"])
    if "mutatis" in failing:
        decided = [r for r in records["mutatis"] if r["status"] == "decided"]
        if decided:
            out["rule_mutatis"] = decided
        added["mutatis"] = len(decided)
    if any(added.values()):
        out["rule_filled"] = {"rule": RULE, "added": added}
    return out, added
