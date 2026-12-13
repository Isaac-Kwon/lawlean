# SPDX-License-Identifier: Apache-2.0
"""Expand the compact ir output (short keys, slots, unit-only conditions) into the full IR format that the
lean task, the viewer and the metrics read. Keeps downstream code unchanged.

[한국어] 압축 IR(짧은 키·슬롯·단위 ID 조건)을 기존 IR 형식으로 펼친다. lean 작업·뷰어·채점은 기존 형식을 읽는다.
"""
from __future__ import annotations

from typing import Any, Callable

from .categories import CATEGORIES, convert_v1, derive_categories


def _conds(xs: Any, text_of: Callable[[str], str | None]) -> list[dict]:
    out = []
    for c in xs or []:
        if not isinstance(c, dict):
            continue
        unit = c.get("unit")
        text = c.get("text") or ((text_of(unit) or "")[:200] if unit else "")
        out.append({"id": c.get("id", ""), "text": text, "refs": list(c.get("refs") or []),
                    **({"unit": unit} if unit else {})})
    return out


AMBIG_MARGIN = 0.2   # top-1 minus top-2 score below this → ambiguous
AMBIG_TOP = 0.5      # or top-1 score below this → no label fits well


def scored(label: str, alt: str | None, scores: Any) -> dict:
    """{alt, scores, margin, ambiguous} from a label, its runner-up and [s1, s2]. Missing scores = confident."""
    sc = [float(x) for x in scores if isinstance(x, (int, float))][:2] if isinstance(scores, list) else []
    if not sc:
        return {}
    s1, s2 = sc[0], (sc[1] if len(sc) > 1 else 0.0)
    out = {"scores": [round(s1, 3), round(s2, 3)], "margin": round(s1 - s2, 3),
           "ambiguous": (s1 - s2) < AMBIG_MARGIN or s1 < AMBIG_TOP}
    if alt and alt != label:
        out["alt"] = alt
    return out


def _parts(key: str, parts: Any, issues: list) -> list:
    """Per-paragraph categories: short unit names ("P1") → full IDs, with scores. Overlaps are reported."""
    out, seen = [], []
    for p in parts or []:
        if not isinstance(p, dict) or not p.get("category"):
            continue
        units = [u if u.startswith(key) else f"{key}.{u}" for u in p.get("units") or [] if isinstance(u, str)]
        seen += units
        cat = p["category"] if p["category"] in CATEGORIES else convert_v1(p["category"])
        out.append({"units": units, "category": cat,
                    **({"category_score": sc} if (sc := scored(cat, p.get("cat2"), p.get("cs"))) else {})})
    if len(seen) != len(set(seen)):
        issues.append("parts_overlap: a paragraph is in more than one part")
    return out


def expand(key: str, raw: dict, slots: list[dict], text_of: Callable[[str], str | None] = lambda u: None) -> dict:
    if not isinstance(raw, dict) or "norms" in raw and raw.get("norms") and isinstance(raw["norms"][0], dict) \
            and "source" in raw["norms"][0]:
        return raw  # already full format
    unit_of = {s["slot"]: s["unit"] for s in slots}
    norms, seen = [], []
    for n in raw.get("norms") or []:
        if not isinstance(n, dict):
            continue
        slot = n.get("slot", "")
        seen.append(slot)
        full: dict[str, Any] = {
            "slot": slot, "source": unit_of.get(slot, key), "kind": n.get("kind", ""),
            "subject": {"text": n.get("subj", "")}, "conditions": _conds(n.get("cond"), text_of),
            "condition_logic": n.get("logic", ""), "action": {"text": n.get("act", "")},
            "exceptions": _conds(n.get("exc"), text_of), "overrides": list(n.get("over") or []),
            "refs": list(n.get("refs") or []), "confidence": n.get("conf", 0.95)}
        ks = scored(full["kind"], n.get("k2"), n.get("ks"))
        if ks:
            full["kind_score"] = ks
        if n.get("role"):  # norm-level axes (gold/norm_axes.md)
            full["role"] = n["role"]
            if (rs := scored(n["role"], n.get("r2"), n.get("rs"))):
                full["role_score"] = rs
            to = n.get("to")
            full["addressee"] = [to] if isinstance(to, str) else list(to or [])
            if n.get("to2"):
                full["addressee_alt"] = [n["to2"]] if isinstance(n["to2"], str) else list(n["to2"])
            full["addressee_class"] = n.get("to_class", "")
            full["object"] = n.get("obj", "")
            if n.get("obj2"):
                full["object_alt"] = n["obj2"]
            full["object_class"] = n.get("obj_class", "")
            full["target"] = n.get("tgt", "")
            if n.get("tgt2"):
                full["target_alt"] = n["tgt2"]
            full["target_class"] = n.get("tgt_class", "")
            if (tcs := scored(full["target_class"], n.get("tc2"), n.get("tcs"))):  # 문맥 따라 갈리는 경우 (알릴 사항: record/act)
                full["target_class_score"] = tcs
            if not full["subject"]["text"] and full["addressee"] and full["addressee"] != ["-"]:
                full["subject"]["text"] = ", ".join(full["addressee"])
        if n.get("time"):
            full["time"] = n["time"]
        if n.get("pen") or n.get("viol"):
            full["sanction"] = {"penalty": n.get("pen", ""), "for_violation_of": list(n.get("viol") or [])}
        norms.append(full)
    issues = list(raw.get("issues") or [])
    want = [s["slot"] for s in slots]
    if seen != want:
        issues.append(f"slot_mismatch: expected {len(want)} {want[:6]}…, got {len(seen)} {seen[:6]}…")
    derived = derive_categories(key, norms)
    if derived:  # v3: categories are aggregated from norm roles
        out = _assemble(key, raw, slots, norms, seen, want, issues, unit_of)
        out.update({"category": derived["category"], "category_derived": True, "role_profile": derived["role_profile"]})
        out.pop("category_v1", None)
        out.pop("category_score", None)
        if derived.get("category_parts"):
            out["category_parts"] = derived["category_parts"]
        return out
    return _assemble(key, raw, slots, norms, seen, want, issues, unit_of)


def _assemble(key, raw, slots, norms, seen, want, issues, unit_of) -> dict:
    return {
        "article": key, "category": cat if (cat := raw.get("category", "")) in CATEGORIES else convert_v1(cat),
        **({"category_v1": cat} if cat and cat not in CATEGORIES else {}),
        **({"category_score": cs} if (cs := scored(raw.get("category", ""), raw.get("cat2"), raw.get("cs"))) else {}),
        **({"category_parts": cp} if (cp := _parts(key, raw.get("parts"), issues)) else {}),
        "norms": norms,
        "definitions": [{"term": d.get("term", ""), "source": unit_of.get(d.get("slot", ""), key),
                         "genus": d.get("genus", ""), "differentia": list(d.get("diff") or []),
                         "refs": list(d.get("refs") or []),
                         **({"logic": d["logic"]} if d.get("logic") else {}),
                         **({"borrowed_from": d["borrowed_from"]} if d.get("borrowed_from") else {})}
                        for d in raw.get("defs") or [] if isinstance(d, dict)],
        "delegations": [{"source": d.get("unit", key), "instrument": d.get("inst", ""), "what": d.get("what", ""),
                         **({"target_law": d["target_law"]} if d.get("target_law") else {})}
                        for d in raw.get("deleg") or [] if isinstance(d, dict)],
        "open_texture": list(raw.get("ot") or []), "primitives": list(raw.get("prim") or []),
        "issues": issues, "slots_ok": seen == want}
