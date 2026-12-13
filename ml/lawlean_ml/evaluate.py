# SPDX-License-Identifier: Apache-2.0
"""Model-independent evaluation of predictions.

Predictions: JSONL {"article": uid, "answer": {...} | null}. Every article of the reference counts; a missing
or unparsed answer counts against every rate. Reference: examples (lawlean-ml.example/v1) or lawlean
gold/ir.jsonl (norm kinds only).
"""
from __future__ import annotations

from collections import Counter

from .triage import CHECKS, triage

SKIPS = {"delegation", "sanction", "deeming", "definition", "mutatis"}


def reference_norms(row: dict) -> tuple[str, dict[str, str]]:
    """→ (article uid, {slot: kind or skip})."""
    if "gold" in row:
        norms = (row["gold"].get("ir") or {}).get("norms") or []
        return row["key"], {n["slot"]: n.get("kind", "") for n in norms if n.get("slot")}
    norms = row["target"]["norms"]
    return row["article"], {n.get("slot"): n.get("skip") or n.get("kind", "") for n in norms}


def _names(answer: dict) -> set[str]:
    return {v.get("name") for v in answer.get("vocab") or [] if isinstance(v, dict) and v.get("name")}


def evaluate(reference: list[dict], predictions: dict[str, dict | None], lookup) -> dict:
    """lookup(uid) → (law_id, article) | None. Rates are in [0, 1]; n_* give their denominators."""
    c: Counter = Counter()
    for row in reference:
        uid, ref = reference_norms(row)
        ans = predictions.get(uid)
        c["articles"] += 1
        c["ref_slots"] += len(ref)
        found = lookup(uid)
        gate = None
        if ans is not None:
            c["answered"] += 1
            pred = {n.get("slot"): n.get("skip") or n.get("kind", "") for n in ans.get("norms") or []
                    if isinstance(n, dict)}
            c["slot_aligned"] += list(pred) == list(ref)
            for slot, kind in ref.items():
                got = pred.get(slot)
                c["kind_match"] += got == kind or (kind in SKIPS and got in SKIPS)
        if found:
            c["with_article"] += 1
            if ans is not None:
                gate = triage(*found, ans)
                c["gate_" + gate["gate"]] += 1
                for name in CHECKS:
                    c["fail_" + name] += gate["checks"][name]["status"] == "fail"
        if "target" in row and ans is not None:
            a, b = _names(ans), _names(row["target"])
            if a or b:
                c["vocab_n"] += 1
                c["vocab_jaccard"] += len(a & b) / len(a | b)

    def rate(num, den):
        return round(c[num] / c[den], 4) if c[den] else None

    out = {"n_articles": c["articles"], "n_ref_slots": c["ref_slots"], "n_with_article": c["with_article"],
           "answered": rate("answered", "articles"), "slot_aligned": rate("slot_aligned", "articles"),
           "kind_accuracy": rate("kind_match", "ref_slots"), "vocab_jaccard": rate("vocab_jaccard", "vocab_n"),
           "gate_pass": rate("gate_pass", "with_article"), "gate_deferred": rate("gate_deferred", "with_article")}
    out["fail"] = {name: c["fail_" + name] for name in CHECKS}
    return out
