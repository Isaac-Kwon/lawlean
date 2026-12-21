# SPDX-License-Identifier: Apache-2.0
"""Statutory ranges on delegation edges, and the values of the lower instrument against them.

A range is a sentence of the form "N년 이내에서 대통령령으로 정하는 기간", "100분의 75 이하의 범위에서 대통령령으로 정하는
비율", "20년 이상 30년 이하의 범위에서 ... 정하는 기간" (also 부령, 조례 ... through the wording of `extract.delegation`). The
lower instrument's values come from the units of the delegation's target law that refer to the delegating unit (reference
edges, `via` any) and from their sub-units; only sentences that name the delegated noun (the measure word of the phrase after
"정하는", else of the clause) and values of the same kind are compared. Comparison: `values.compare`; only disjoint
intervals are `out_of_range`. Everything else that cannot be decided is `not_comparable` with its reason.
"""
from __future__ import annotations

import re

from lawlean.corpus.slots import sentences
from lawlean.extract.delegation import WORDING, what_of

from . import concept as C
from . import values as V

_GAP = re.compile(r"^[\s가-힣]{0,14}$")
_JOIN = re.compile(r"^\s*(?:부터|내지|에서|또는|~)?\s*$")
OBJECT_RESULTS = ("in_range", "partial_overlap", "out_of_range", "not_comparable")


def find_ranges(sentence: str) -> list[dict]:
    """Ranges the sentence states before a delegation wording. Pure."""
    occs = V.occurrences(sentence)
    out = []
    for m in WORDING.finditer(sentence):
        before = [o for o in occs if o["end"] <= m.start()]
        if not before:
            continue
        last = before[-1]
        gap = sentence[last["end"]:m.start()]
        if not _GAP.match(gap) or not re.search(r"범위|에서", gap):
            continue
        members = [last]
        i = occs.index(last)
        if i > 0:
            p = occs[i - 1]
            if p["vtype"] == last["vtype"] and p["cmp"] in ("ge", "gt", "eq") and last["cmp"] in ("le", "lt", "eq") \
                    and _JOIN.match(sentence[p["end"]:last["start"]]):
                members.insert(0, p)
        parts = []
        for k, o in enumerate(members):
            cmp = o["cmp"]
            if cmp == "eq":
                if len(members) == 2:
                    cmp = "ge" if k == 0 else "le"
                elif "범위" in gap:
                    cmp = "le"
                else:
                    parts = []
                    break
            parts.append({**o, "cmp": cmp})
        if not parts:
            continue
        iv = V.interval(parts[0])
        for o in parts[1:]:
            iv = V.intersect(iv, V.interval(o))
        what = what_of(sentence, m)
        if what and what.startswith("방법ㆍ절차"):
            what = None
        concept, how = C.concept_of(sentence, parts[0]["start"], parts[0]["end"])
        needle = C.head_word(what or "") or C.head_word(concept)
        out.append({"instrument": m.group("who"), "what": what or "", "concept": concept or (what or ""), "how": how,
                    "needle": needle, "vtype": parts[0]["vtype"], "interval": iv, "proto": parts[0],
                    "show": " .. ".join(o["show"] for o in parts), "sentence": sentence,
                    "surface": sentence[parts[0]["start"]:last["end"]]})
    return out


def ranges_of(uid: str, text: str) -> list[dict]:
    out = []
    for s in sentences(text or ""):
        for r in find_ranges(s):
            r["src"] = uid
            out.append(r)
    return out


def link_level(ref_dst: str, src: str) -> str:
    if ref_dst == src:
        return "exact"
    return "article_level" if src.startswith(ref_dst + ".") else "descendant"


def evaluate(rng: dict, cands: list[dict]) -> list[dict]:
    """Pair rows of one range against the candidate units of the lower instrument.
    cands: {uid, text, scope, force, flag, link}; scope = text of the referring unit for its sub-units, '' for the unit itself."""
    rows = []
    n_sent = n_other = 0
    others: set[str] = set()
    needle = rng["needle"]
    for c in cands:
        for sent in sentences(c["text"]):
            if needle and needle not in sent and needle not in c["scope"]:
                continue
            n_sent += 1
            for o in V.occurrences(sent):
                if o["vtype"] != rng["vtype"]:
                    n_other += 1
                    others.add(o["vtype"])
                    continue
                res, why = V.compare(rng, o)
                rows.append({"dst": c["uid"], "result": res, "reason": why, "value": o["show"], "surface": o["surface"],
                             "dst_force": c["force"], "dst_effective": c["flag"].get("effective", ""),
                             "link": c["link"], "dst_sentence": sent[:300]})
    if rows:
        return rows
    if not cands:
        why = "no_decree_unit_refers_to_the_delegating_unit"
    elif not needle:
        why = "no_concept_noun"
    elif not n_sent:
        why = "concept_noun_not_in_decree"
    elif others:
        why = "decree_value_type_differs:" + "/".join(sorted(others))
    else:
        why = "decree_sentence_without_value"
    return [{"dst": "", "result": "not_comparable", "reason": why, "value": "", "surface": "", "dst_force": "",
             "dst_effective": "", "link": "", "dst_sentence": ""}]


def overall(pairs: list[dict]) -> str:
    rs = {p["result"] for p in pairs}
    for k in ("out_of_range", "in_range", "partial_overlap"):
        if k in rs:
            return k
    return "not_comparable"
