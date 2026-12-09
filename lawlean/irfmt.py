"""Expand the compact ir output (short keys, slots, unit-only conditions) into the full IR format that the
lean task, the viewer and the metrics read. Keeps downstream code unchanged.

[한국어] 압축 IR(짧은 키·슬롯·단위 ID 조건)을 기존 IR 형식으로 펼친다. lean 작업·뷰어·채점은 기존 형식을 읽는다.
"""
from __future__ import annotations

from typing import Any, Callable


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
        if n.get("time"):
            full["time"] = n["time"]
        if n.get("pen") or n.get("viol"):
            full["sanction"] = {"penalty": n.get("pen", ""), "for_violation_of": list(n.get("viol") or [])}
        norms.append(full)
    issues = list(raw.get("issues") or [])
    want = [s["slot"] for s in slots]
    if seen != want:
        issues.append(f"slot_mismatch: expected {len(want)} {want[:6]}…, got {len(seen)} {seen[:6]}…")
    return {
        "article": key, "category": raw.get("category", ""), "norms": norms,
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
