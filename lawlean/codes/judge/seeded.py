# SPDX-License-Identifier: Apache-2.0
"""Seeded mutants of interpretation records (calibration of the judge) and the detection report.

Every mutant is one edit (lawlean.codes.judge.operators) of one unaltered record view, so a judge's flag on it can be
counted against a known change. The altered copy keeps the unit and is one more packet. `check_mutant` verifies that a
mutant differs from its source in the edited field and only there; `make_mutants` runs it on every packet it makes.
"""
from __future__ import annotations

import json
import math
import random
import re

from .notes import strip_notes
from .operators import EXPECTED, OPERATORS, REF, SITES, XREF_TARGET, apply_site
from .packets import dedupe_records, make_packet, require_text, statute_text, unique_ids


class BadMutant(ValueError):
    """A mutant differs from its source somewhere else than the intended edit, or is not well formed."""


def blind_record(rec: dict) -> dict:
    """The record as every packet shows it: reading items as strings without the writer's notes."""
    reading = [x if isinstance(x, str) else str(x.get("text", x)) for x in rec.get("reading") or []]
    return dict(rec, reading=[strip_notes(x) for x in reading])


def _view(rec: dict, text: str) -> dict:
    return {"reading": rec.get("reading") or [], "xrefs": rec.get("xrefs") or [], "statute_text": text}


def _well_formed(s: str) -> bool:
    return bool(s.strip()) and "  " not in s and " ." not in s and " ," not in s and s.count("(") == s.count(")") \
        and s.count('"') % 2 == 0


def check_mutant(source: dict, mutant: dict, edit: dict, operator: str) -> None:
    """`source` and `mutant` are packets. Raise BadMutant unless they differ exactly by `edit` in `edit['field']`."""
    f, i, k = edit["field"], edit["index"], edit["key"]
    changed = {n for n in set(source) | set(mutant) if n != "packet_id" and source.get(n) != mutant.get(n)}
    if changed != {f}:
        raise BadMutant(f"{operator}: fields changed {sorted(changed)}, intended {f}")
    a, b = list(source[f]), list(mutant[f])
    if edit["action"] == "drop_item":
        if a[:i] + a[i + 1:] != b:
            raise BadMutant(f"{operator}: more than item {i} of {f} differs")
        return
    if len(a) != len(b) or [n for n in range(len(a)) if a[n] != b[n]] != [i]:
        raise BadMutant(f"{operator}: items of {f} other than {i} differ")
    old, new = a[i], b[i]
    if k:                                   # an xref is shown as a JSON string
        old, new = json.loads(old), json.loads(new)
        if {n for n in set(old) | set(new) if old.get(n) != new.get(n)} != {k}:
            raise BadMutant(f"{operator}: more than xref {k} differs")
        old, new = old[k], new[k]
    at, before, after = edit["start"], edit["before"], edit["after"]
    if before == after or old[at:at + len(before)] != before or new != old[:at] + after + old[at + len(before):]:
        raise BadMutant(f"{operator}: the text differs elsewhere than at the edit")
    if operator == "references" and not all(REF.fullmatch(x) or XREF_TARGET.match(x) for x in (before, after)):
        raise BadMutant("references: the edit is not a reference")
    if operator == "numbers" and not all(re.fullmatch(r"[a-z]+|\d+", x) for x in (before, after)):
        raise BadMutant("numbers: the edit is not a number")
    if operator == "over-claim" and (before or at != len(old)):
        raise BadMutant("over-claim: the addition is not at the end")
    if k != "target" and _well_formed(old) and not _well_formed(new):
        raise BadMutant(f"{operator}: the altered text is not well formed: {new[:80]}")


def _leftovers(packet: dict, edit: dict, operator: str) -> list[str]:
    """Fields of the altered packet that still show what was replaced (numbers and references only)."""
    if operator not in ("numbers", "references"):
        return []
    pat = re.compile(rf"(?<![\w]){re.escape(edit['before'])}(?![\d_])")
    return [f for f in ("reading", "assumptions", "questions", "xrefs")
            if any(pat.search(x) for x in packet.get(f) or [])]


def _checkable(edit: dict, unit_id: str, text: str) -> bool:
    """Can the old reference be verified from the statute text of the packet (it names it, or is the unit itself)."""
    m = re.search(r"(\d+)", edit["before"].rsplit("A", 1)[-1])
    own = re.search(r"\.A(\d+)", unit_id)
    return edit["before"] in text or bool(m and own and m.group(1) == own.group(1))


def make_mutants(records: list[dict], seed: int, texts: dict | None = None, per_op: int = 30) -> tuple[list[dict], dict, dict]:
    """Up to `per_op` mutants of each operator, polarity first. Returns (packets, key entries, counts per operator).

    Sites are taken round robin over the units (seeded order), so one record is used a second time only when every
    record with a site for the operator has been used once. No two mutants of an operator edit the same place."""
    recs, _ = dedupe_records(records)
    sources = []
    for r in recs:
        text = statute_text(r, texts)
        if text is None:
            continue
        require_text(r["unit_id"], text)
        r = blind_record(r)
        sources.append((r, text, make_packet(r, text, seed)))
    packets, key, counts = [], {}, {}
    for op in OPERATORS:
        rng = random.Random(f"{seed}|{op}")
        per_unit: list[list] = []
        for src in sources:
            found = {}                                   # keyed by what comes out: two rules may make one mutation
            view = _view(src[0], src[1])
            for s in SITES[op](view):
                found.setdefault(json.dumps(apply_site(view, s), ensure_ascii=False), s)
            sites = list(found.values())
            rng.shuffle(sites)
            if sites:
                per_unit.append([(src, s) for s in sites])
        rng.shuffle(per_unit)
        order = [u[n] for n in range(max(map(len, per_unit), default=0)) for u in per_unit if n < len(u)]
        chosen = order[:per_op]
        counts[op] = {"requested": per_op, "sites": len(order), "made": len(chosen),
                      "units": len({c[0][0]["unit_id"] for c in chosen})}
        for (r, text, base), site in chosen:
            view = apply_site(_view(r, text), site)
            variant = f"mut:{op}:{site['field']}.{site['index']}.{site['key'] or ''}.{site['start']}.{len(site['before'])}.{site['after']}"
            p = make_packet(dict(r, reading=view["reading"], xrefs=view["xrefs"]), text, seed, variant)
            check_mutant(base, p, site, op)
            packets.append(p)
            k = {"unit_id": r["unit_id"], "variant": f"mut:{op}", "operator": op, "expected_error": EXPECTED[op],
                 "description": f"{site['field']}[{site['index']}]: " + (
                     f"drop item: {site['before'][:60]}" if site["action"] == "drop_item"
                     else f"{site['before'] or '(end)'} → {site['after'] or '(removed)'}"),
                 "edit": site, "leftover": _leftovers(p, site, op)}
            if op == "references":
                k["checkable_in_unit"] = _checkable(site, r["unit_id"], text)
            key[p["packet_id"]] = k
    unique_ids(packets, key)
    return packets, key, counts


def wilson(k: int, n: int, z: float = 1.96) -> list[float] | None:
    """95% Wilson score interval of k of n; None without observations."""
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    mid = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return [round(max(0.0, mid - half), 3), round(min(1.0, mid + half), 3)]


def flagged(v: dict) -> bool:
    """A verdict finds a problem when it sets review_candidate, lists an error, or scores any item 0."""
    return bool(v.get("review_candidate") or v.get("errors") or any(s == 0 for s in (v.get("scores") or {}).values()))


def located(v: dict, edit: dict) -> bool:
    """A v2 verdict names the altered field and item. A dropped item has no index to name."""
    return any(e.get("field") == edit["field"] and e.get("index") == edit["index"] for e in v.get("errors") or [])


def _rate(found: int, n: int) -> dict:
    return {"n": n, "flagged": found, "rate": round(found / n, 3) if n else None, "wilson95": wilson(found, n)}


def _report(by: dict, key: dict) -> dict:
    ops: dict[str, dict] = {}
    ctrl_n = ctrl_f = 0
    for pid, k in key.items():
        vs = by.get(pid)
        if k["variant"] == "orig":
            if vs:
                ctrl_n += 1
                ctrl_f += any(flagged(v) for v in vs)
            continue
        d = ops.setdefault(k["operator"], {"n": 0, "found": 0, "type_match": 0, "located": 0, "locatable": 0,
                                           "not_judged": 0})
        if not vs:
            d["not_judged"] += 1
            continue
        d["n"] += 1
        d["found"] += any(flagged(v) for v in vs)
        d["type_match"] += any(e.get("type") == k["expected_error"] for v in vs for e in v.get("errors") or [])
        edit = k.get("edit")
        if edit and edit["action"] == "replace" and any(v.get("schema") for v in vs):
            d["locatable"] += 1
            d["located"] += any(located(v, edit) for v in vs)
    for d in ops.values():
        d.update(rate=_rate(d["found"], d["n"])["rate"], wilson95=wilson(d["found"], d["n"]),
                 located_wilson95=wilson(d["located"], d["locatable"]))
    ordered = {o: ops[o] for o in OPERATORS if o in ops}
    n = sum(d["n"] for d in ops.values())
    f = sum(d["found"] for d in ops.values())
    return {"altered": {"mutants_judged": n, "found": f, "per_operator": ordered},
            "unaltered": _rate(ctrl_f, ctrl_n)}


def mutant_report(verdicts: list[dict], key: dict) -> dict:
    """Detection rate per operator on altered packets and, apart, the false-alarm rate on unaltered packets.
    With several judges the top level counts a packet as flagged when any judge flags it; `per_judge` has each alone."""
    by: dict[str, list] = {}
    for v in verdicts:
        by.setdefault(v["packet_id"], []).append(v)
    rep = _report(by, key)
    judges = sorted({v.get("judge", "") for v in verdicts})
    if len(judges) > 1:
        rep["per_judge"] = {j: _report({p: [v for v in vs if v.get("judge", "") == j] for p, vs in by.items()
                                        if any(v.get("judge", "") == j for v in vs)}, key) for j in judges}
    return rep
