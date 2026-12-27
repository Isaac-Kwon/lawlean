# SPDX-License-Identifier: Apache-2.0
"""Several violations an annex disposes of one by one ("각 위반행위에 따라 각각 처분한다"): each disposition has its own
period, so periods and dispositions in words are never added up. Amounts of money are each due, so their total may
be given, with the parts named."""
from __future__ import annotations

import re
from fractions import Fraction

from .calc import Refuse, show

RE_EACH = re.compile(
    r"(?:둘|2|두) ?(?:개|가지|건)? ?이상[^.]{0,80}?(?:"
    r"각각(?:의 (?:처분|부과) ?기준에 따라)?(?: ?구분하여)? ?(?:과태료를 |과징금을 )?(?:처분|부과)(?:한다|하여야 한다|하며|함|할 것)"
    r"|(?:행위|사항)마다(?: ?각각)? ?(?:처분|부과))")
SENTENCE = re.compile(r"(?<=[다것함]\.)\s+")


def sentence(rule_record: dict | None, paragraphs: list) -> str:
    """The sentence by which the annex disposes of several violations one by one, "" where it has none or also has
    one by which they are added up."""
    records = (rule_record or {}).get("rules", [])
    found = ""
    for r in records:
        if r["kind"] != "sum_of_several":
            continue
        how = r.get("params", {}).get("how") or r.get("params", {}).get("mode") or ""
        if "summed" in how or how == "added":
            return ""
        if how in ("separately", "imposed separately"):
            found = found or r.get("source", "")
    if found:
        return found
    texts = [s.get("text", "") for s in (rule_record or {}).get("segments", [])] + list(paragraphs)
    return next((s for t in texts for s in SENTENCE.split(" ".join(str(t).split())) if RE_EACH.search(s)), "")


def other_rule(rule_record: dict | None, said: str) -> str:
    """Another sentence of the annex about several violations, which may set a case apart from "one by one"."""
    return next((r.get("source", "") for r in (rule_record or {}).get("rules", [])
                 if r["kind"] != "sum_of_several" and str(r.get("scope") or "").startswith("several")
                 and r.get("source", "") != said), "")


def single(query: dict, lookup: dict) -> dict:
    """The query for one violation alone."""
    facts = {k: v for k, v in (query.get("facts") or {}).items()
             if k not in ("combine", "combine_extra", "disposition")}
    return {**{k: v for k, v in lookup.items() if k != "b"}, "facts": facts}


def together(query: dict, lookups: list, said: str, rule_record: dict | None, solve) -> dict:
    """The answer to a query that combines violations the annex disposes of one by one."""
    facts = query.get("facts") or {}
    quoted = f"\"{said[:300]}\""
    money = all(q.get("unit") == "원" for q in lookups)
    if "compute" in query:
        raise Refuse(f"the annex disposes of each violation on its own ({quoted}): ask each alone, a computation over "
                     "several of them is not made")
    if facts.get("combine") != "sum":
        return {}                               # "heaviest" is held to the sentence that says so, or refused
    if apart := other_rule(rule_record, said):
        raise Refuse(f"the annex disposes of each violation on its own ({quoted}) and another sentence sets a case "
                     f"apart, so the sum asked for is not given: \"{apart[:300]}\"")
    if facts.get("offence") is not None:
        raise Refuse(f"the annex disposes of each violation on its own ({quoted}): ask each alone, with its own "
                     "earlier dispositions")
    parts = [solve(single(query, q)) for q in lookups]
    for name, part in zip("abcdefgh", parts):
        if part["status"] not in ("value", "range"):
            why = part.get("reason") or "it depends on a condition that is open"
            raise Refuse(f"the annex disposes of each violation on its own ({quoted}), and {name} alone is not "
                         f"answered: {why}")

    def words(part: dict) -> str:
        unit = part["unit"] if part["unit"] not in (None, "action") else ""
        return f"{part['value']}{unit}"
    named = "; ".join(f"{n}: {words(p)}" for n, p in zip("abcdefgh", parts))
    out = {**parts[0]}
    for key in ("doubts", "applied", "ruled_out", "open_grounds", "unread", "unadjusted", "ceilings",
                "checked_ceilings", "open_caps", "added_sanctions", "unused_facts", "row_conditions", "constants",
                "sources"):
        if key in out or any(key in p for p in parts):
            every: list = []
            for p in parts:
                every += [x for x in p.get(key) or [] if x not in every]
            out[key] = every
    record = [r for r in (rule_record or {}).get("rules", []) if r.get("source") == said]
    out["applied"] = out["applied"] + [{"kind": "sum_of_several", "origin": r.get("origin", "pattern"), "source": said}
                                       for r in record[:1]]
    out["separate"] = [{"lookup": n, **{k: p.get(k) for k in ("status", "value", "unit", "open_below", "open_above")}}
                       for n, p in zip("abcdefgh", parts)]
    out["review_candidate"] = True
    if money:
        total = _total([p["value"] for p in parts])
        if total is None:
            raise Refuse(f"the annex disposes of each violation on its own ({quoted}) and the amounts do not add up "
                         f"to one figure: {named}")
        out["doubts"] = sorted(set(out["doubts"]) | {f"each amount is due on its own ({quoted}): {named}; the value "
                                                     "is their total"})
        return {**out, "value": total, "unit": "원",
                "status": "range" if ".." in total else "value"}
    out["doubts"] = sorted(set(out["doubts"]) | {f"each violation is disposed of on its own and nothing is added: "
                                                 f"{quoted}"})
    return {**out, "value": named, "unit": "each",
            "status": "range" if any(p["status"] == "range" for p in parts) else "value",
            "disposition": None, "otherwise": None, "open_below": False, "open_above": False}


def _total(values: list) -> str | None:
    """The sum of amounts given as "N" or "N..M"."""
    low = high = Fraction(0)
    for v in values:
        m = re.fullmatch(r"(\d+(?:/\d+)?)(?:\.\.(\d+(?:/\d+)?))?", str(v))
        if not m:
            return None
        low += Fraction(m[1])
        high += Fraction(m[2] or m[1])
    return show(low) if low == high else f"{show(low)}..{show(high)}"
