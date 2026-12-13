# SPDX-License-Identifier: Apache-2.0
"""Rule sanction records against the model's sanction records of the same article: differences are review
candidates (either side may be right)."""
from __future__ import annotations

import json
import re

_REF = re.compile(r"@(?:breach|unlicensed)\[(?:(L\d+)\.)?(A\d+(?:_\d+)?)")
_SORTS = ("과징금", "과태료", "형벌")
_PENAL = ("사형", "징역", "금고", "벌금", "구류", "과료", "몰수", "자격정지", "자격상실")


def tail(uid: str) -> str:
    return uid.split(".", 1)[-1]


def mentions(blob: str, uid: str) -> bool:
    return re.search(re.escape(tail(uid)) + r"(?![0-9_])", blob) is not None


def mentions_exactly(blob: str, uid: str) -> bool:
    return re.search(re.escape(tail(uid)) + r"(?![0-9_.])", blob) is not None


def rows_of(answer: dict) -> list[dict]:
    v = answer.get("sanctions")
    return [x for x in v if isinstance(x, dict)] if isinstance(v, list) else []


def compare(records: list[dict], answer: dict) -> list[dict]:
    """records: the rule's sanction records of one article. -> [{unit, difference, rule, model}]."""
    model = rows_of(answer)
    names = [f"{m.get('id')} {m.get('src')}" for m in model]
    out = []

    def add(r, kind, rule, got):
        out.append({"type": "sanction_difference", "by": "rule", "rule": "sanction_compare/1", "unit": r["unit"],
                    "article": r["article"], "difference": kind, "rule_value": rule, "model_value": got})

    units = {r["unit"] for r in records}
    for r in records:
        own = [m for m, n in zip(model, names) if mentions(n, r["unit"])]
        if not own and r.get("head") != r["unit"]:     # one model record for the whole list: compared, not missing
            own = [m for m, n in zip(model, names) if mentions_exactly(n, r["head"])]
        if not own and len(units) == 1:
            own = model
        if not own:
            add(r, "no_model_record_for_unit" if model else "no_model_sanction", r.get("sorts"), None)
            continue
        sorts = {"형벌" if str(m.get("sort")) in _PENAL else str(m.get("sort")) for m in own}
        if r.get("category") in _SORTS and r["category"] not in sorts:
            add(r, "sort", r["category"], sorted(sorts))
        rule_won = {a["won"] for a in r.get("amounts") or [] if a["kind"] == "won"}
        caps = {c.get("won") for m in own for c in (m.get("cap") if isinstance(m.get("cap"), list) else [])
                if isinstance(c, dict) and isinstance(c.get("won"), int)}
        if rule_won and not rule_won & caps:
            add(r, "amount", sorted(rule_won), sorted(caps))
        breach = r.get("breach") or {}
        if breach.get("status") != "decided":
            continue
        own_law = r["article"].split(".")[0]
        want = {tuple(x["uid"].split(".")[:2]) for x in breach["refs"] if x["uid"] and "." in x["uid"]}
        got = {(a or own_law, b) for t in (str(m.get("trigger", "")) for m in own) for a, b in _REF.findall(t)}
        if not want:
            continue
        if not got:
            add(r, "model_names_no_breached_article", sorted(".".join(x) for x in want),
                [str(m.get("trigger", ""))[:120] for m in own][:3])
        elif not want & got:
            add(r, "breached_article", sorted(".".join(x) for x in want), sorted(".".join(x) for x in got))
    return out
