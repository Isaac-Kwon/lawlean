# SPDX-License-Identifier: Apache-2.0
"""Per-label precision / recall / F1 for the classify heads, and the same scores for LLM classify answers."""
from __future__ import annotations

import json
from pathlib import Path

from ..bridge import repo  # noqa: F401  (puts lawlean on the path)
from lawlean.llm.categories import convert_v1  # noqa: E402
from . import labels


def prf(tp: int, fp: int, fn: int) -> dict:
    p = tp / (tp + fp) if tp + fp else 0.0
    r = tp / (tp + fn) if tp + fn else 0.0
    return {"precision": round(p, 4), "recall": round(r, 4), "f1": round(2 * p * r / (p + r), 4) if p + r else 0.0,
            "support": tp + fn}


def per_label(gold: list[set], pred: list[set], names) -> dict:
    """{label: prf} for labels with support or predictions, and the macro F1 over labels with support."""
    out = {}
    for n in names:
        tp = sum(n in g and n in p for g, p in zip(gold, pred))
        fp = sum(n not in g and n in p for g, p in zip(gold, pred))
        fn = sum(n in g and n not in p for g, p in zip(gold, pred))
        if tp + fp + fn:
            out[n] = prf(tp, fp, fn)
    seen = [v["f1"] for v in out.values() if v["support"]]
    return {"labels": out, "macro_f1": round(sum(seen) / len(seen), 4) if seen else None}


def score(rows: list[dict], preds: list[dict]) -> dict:
    """rows: dataset rows. preds: [{category?, kinds?: set, needs_sym?: bool}], aligned with rows.

    Category counts only rows with a category label; a missing prediction is wrong."""
    out = {"n": len(rows)}
    idx = [i for i, r in enumerate(rows) if r.get("category")]
    if idx and any("category" in p for p in preds):
        gold = [{rows[i]["category"]} for i in idx]
        pred = [{preds[i].get("category")} for i in idx]
        hit = [preds[i].get("category") == rows[i]["category"] for i in idx]
        lenient = [h or (rows[i].get("category_alt") is not None and preds[i].get("category") == rows[i]["category_alt"])
                   for h, i in zip(hit, idx)]
        out["category"] = {"n": len(idx), "accuracy": round(sum(hit) / len(idx), 4),
                           "accuracy_lenient": round(sum(lenient) / len(idx), 4),
                           **per_label(gold, pred, labels.CATEGORIES)}
    if any("kinds" in p for p in preds):
        out["kinds"] = per_label([set(r["kinds"]) for r in rows], [set(p.get("kinds") or ()) for p in preds],
                                 labels.KINDS)
    if any("needs_sym" in p for p in preds):
        want = [bool(r["needs_sym"]) for r in rows]
        got = [bool(p.get("needs_sym", True)) for p in preds]     # no prediction: route to sym
        pairs = list(zip(want, got))
        yes = prf(sum(w and g for w, g in pairs), sum(g and not w for w, g in pairs),
                  sum(w and not g for w, g in pairs))
        no = prf(sum(not w and not g for w, g in pairs), sum(w and not g for w, g in pairs),
                 sum(g and not w for w, g in pairs))
        out["needs_sym"] = {"needs_sym": yes, "no_sym": no, "routed_to_sym": round(sum(got) / len(got), 4)}
    return out


def llm_predictions(path: Path, rows: list[dict]) -> list[dict]:
    """Predictions of a stored LLM run: lawlean gold/baselines/*/classify.jsonl or ir.jsonl.

    Categories of the older taxonomy are mapped with lawlean's convert_v1, which is approximate."""
    by_key = {}
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            r = json.loads(line)
            by_key[r["key"]] = r.get("result") or {}
    out = []
    for row in rows:
        res = by_key.get(row["article"])
        if not res:
            out.append({})
            continue
        kinds = labels.classify_answer_kinds(res) if "unit_kinds" in res else labels.kinds_of_answer(res)
        pred = {"kinds": kinds, "needs_sym": labels.needs_sym(kinds)}
        category = res.get("category")
        if category:
            pred["category"] = category if category in labels.CATEGORIES and category != "principle" else \
                convert_v1(category, row.get("title", ""))
        out.append(pred)
    return out
