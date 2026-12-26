# SPDX-License-Identifier: Apache-2.0
"""Sanctions set by the number of the violation (`step_sanction`) or as a multiple of the step before
(`step_replacement`), and the check that a share a sentence names is held by one of its records.

The rules reader keeps the segment of such a sentence partly read, so that a reader that does not apply these kinds
refuses. Here the sentence is released only as far as it is computed."""
from __future__ import annotations

import re
from fractions import Fraction

RE_NTH = re.compile(r"^\s*\d+(?=\s*(?:차|회))")
RE_SHARE = re.compile(r"(\d+)\s*분의\s*(\d+)")
RE_PLAIN_SHARE = re.compile(r"\d+/\d+")


def _flat(text) -> str:
    return "".join(str(text).split())


def shares(text) -> set:
    """The shares a text names: "2분의 1" is 1/2, and "100분의 50" the same."""
    return {Fraction(int(m[2]), int(m[1])) for m in RE_SHARE.finditer(str(text)) if int(m[1])}


def _stated(x) -> set:
    if isinstance(x, dict):
        return set().union(set(), *(_stated(v) for k, v in x.items() if k not in ("source", "unparsed")))
    if isinstance(x, list):
        return set().union(set(), *(_stated(v) for v in x))
    out = shares(x)
    if RE_PLAIN_SHARE.fullmatch(str(x)) and not str(x).endswith("/0"):
        out.add(Fraction(str(x)))
    return out


def unheld(record: dict | None, sources) -> str | None:
    """The first of the sentences that names a share no record read from it holds: a rule of it was lost, whatever
    its wording."""
    for source in sources:
        named = shares(source)
        if not named:
            continue
        read = [r for r in (record or {}).get("rules", []) if r.get("source") == source and not r.get("unparsed")]
        if read and named - _stated(read):
            return source
    return None


def bound(offence, lookups: list) -> int | None:
    """The highest number this violation can have by the query: the count stated, one more than the latest earlier
    one, else the "N차" the lookups name."""
    if isinstance(offence, dict):
        count = offence.get("count")
        if isinstance(count, int):
            return count
        priors = [p for p in offence.get("priors", []) if p.get("counts") is not False]
        return max((int(p.get("ordinal", 1)) for p in priors), default=0) + 1
    words = [int(m[0]) for q in lookups for k in ("row", "column") for w in q.get(k, [])
             if (m := RE_NTH.match(str(w)))]
    return max(words, default=None)


def released(record: dict | None, highest: int | None) -> dict | None:
    """The rules record with the step sentences read as far as this case needs them: a sanction of a later violation
    than the case can be is not about it, a replacement by a multiple of the step before is computed."""
    if not record:
        return record
    rules = record.get("rules", [])
    clauses: dict = {}                      # source -> [(flat clause, the rule)]
    for r in rules:
        if r.get("unparsed") or r.get("origin", "pattern") != "pattern":
            continue
        if r["kind"] == "step_replacement" and r.get("conditions"):
            clauses.setdefault(r["source"], []).append((_flat(r["conditions"][0]["text"]), r))
        elif r["kind"] == "step_sanction" and highest is not None and highest < int(r["params"]["count"]):
            clauses.setdefault(r["source"], []).append((_flat(r["source"]).rstrip("."), r))
    if not clauses:
        return record
    out, left = [], set()
    for r in rules:
        found = clauses.get(r.get("source"), [])
        rest = _flat(r.get("unparsed") or "").rstrip(".")
        if rest and r.get("origin") == "model" \
                and any(flat == _flat(r.get("source", "")).rstrip(".") for flat, _ in found):
            continue                        # the pattern read the whole sentence; the model's reading of it is not needed
        if rest and found:
            step = [x for flat, x in found if x["kind"] == "step_replacement"]
            if any(rest in flat or flat in rest for flat, _ in found):
                r = {**r, "unparsed": ""}
                if r.get("origin") == "model" and r["kind"] == "replacement":
                    continue
            elif step and r["kind"] == "replacement" and r["params"].get("times_previous", True) \
                    and str(r["params"].get("value", "")).endswith("배"):
                continue                    # the model's reading of the same clause
            else:
                left.add(r.get("source"))
        out.append(r)
    segments = [{**s, "status": "full"} if any(_flat(s.get("text", "")) == _flat(x) for x in clauses if x not in left)
                else s for s in record.get("segments", [])]
    return {**record, "rules": out, "segments": segments}
