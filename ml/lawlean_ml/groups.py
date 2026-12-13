# SPDX-License-Identifier: Apache-2.0
"""Triage into groups (PLAN_ML M5.3) from the articles of a gate run.

    python -m lawlean_ml groups --gate-run <ml_gate run> --to <out/runs> [--holdout <jsonl with "law">]

  A  passes every check and is simple → SFT candidates (a balanced subset is flagged `sft`)
  B  fails a check or has omissions → repair candidates; the answer is also a rejected sample
  C  passes but is complex, deferred or carries an answer-quality defect → re-check by a stronger model
  X  never used: law differs from the pinned corpus, answer mapping suspect, deleted article, held-out law

The rules and thresholds below are recorded in the run; group sizes are outputs.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from . import runs

# "simple": every feature at or under its limit
LIMITS = {"slots": 6, "provisos": 1, "items": 5, "sanction_sentences": 1, "mutatis": 0}
# sym-layer defect codes that point at the answer itself. T5/T6 come from answers written without a shared
# lexicon, and N1 and the rest describe the law, so they do not move an article out of A.
QUALITY_DEFECTS = ("T3", "N2", "N3", "N6", "N7", "N8", "N9", "N12")
BALANCE = {"per_law_category": 5, "per_law": 30, "category_share": 0.4}
SEED = "m5.3"


def order(key: str) -> str:
    return hashlib.sha256(f"{SEED}:{key}".encode()).hexdigest()


def excluded_reasons(r: dict, holdout: set[str]) -> list[str]:
    why = []
    if r.get("pin_excluded"):
        why.append("pin")
    if r.get("mapping_suspect"):
        why.append("mapping")
    if r["category"] == "deleted":
        why.append("deleted")
    if r["law"] in holdout:
        why.append("holdout")
    return why


def group_of(r: dict, holdout: set[str] = frozenset()) -> tuple[str, list[str]]:
    """→ (group, reasons)."""
    why = excluded_reasons(r, holdout)
    if why:
        return "X", why
    failed = sorted(c for c, s in r["checks"].items() if s == "fail")
    if r["gate"] == "fail":
        return "B", failed or ["unchecked"]
    why = [f"complex:{n}" for n, limit in LIMITS.items() if r["features"].get(n, 0) > limit]
    why += sorted(f"deferred:{c}" for c, s in r["checks"].items() if s == "deferred")
    why += [f"defect:{c}" for c in r.get("defects") or [] if c in QUALITY_DEFECTS]
    if r.get("axes_missing"):
        why.append("axes")
    return ("C", why) if why else ("A", [])


def balance(rows: list[dict], cfg: dict = BALANCE) -> set[str]:
    """Keys of the SFT subset of group A: capped per law and category, then per category share."""
    per_lc, per_law, by_cat = Counter(), Counter(), defaultdict(list)
    for r in sorted((r for r in rows if r["group"] == "A"), key=lambda r: order(r["key"])):
        lc = (r["law"], r["category"])
        if per_lc[lc] < cfg["per_law_category"] and per_law[r["law"]] < cfg["per_law"]:
            per_lc[lc] += 1
            per_law[r["law"]] += 1
            by_cat[r["category"]].append(r["key"])
    # largest category size c such that no category holds more than `share` of the selection
    sizes = sorted((len(v) for v in by_cat.values()), reverse=True)
    cap = sizes[0] if sizes else 0
    share = max(cfg["category_share"], 1 / max(len(sizes), 1))
    while cap > 1 and cap > share * sum(min(s, cap) for s in sizes):
        cap -= 1
    return {k for v in by_cat.values() for k in v[:cap]}


def feature_table(rows: list[dict]) -> dict:
    """Gate fail share by feature value: the measurement behind LIMITS."""
    out = {}
    for name, limit in LIMITS.items():
        top = 2 * limit + 2
        t: dict[int, list[int]] = defaultdict(lambda: [0, 0])
        for r in rows:
            v = min(r["features"].get(name, 0), top)
            t[v][0] += 1
            t[v][1] += r["gate"] == "fail"
        out[name] = {f"{v}{'+' if v == top else ''}": {"n": n, "fail_pct": round(100 * f / n, 1)}
                     for v, (n, f) in sorted(t.items())}
    return out


def report(rows: list[dict], table: dict) -> str:
    n = len(rows)
    groups = ("A", "B", "C", "X")
    size = Counter(r["group"] for r in rows)
    out = ["# Triage groups (review candidates, not errors)", "",
           f"Articles: {n:,}. Simple = " + ", ".join(f"{k} <= {v}" for k, v in LIMITS.items()) + ".",
           f"Quality defects: {', '.join(QUALITY_DEFECTS)}. SFT balance: {json.dumps(BALANCE)}, seed {SEED!r}.", "",
           "| group | articles | % |", "|---|---:|---:|"]
    out += [f"| {g} | {size[g]:,} | {100 * size[g] / max(n, 1):.1f} |" for g in groups]
    out += [f"| SFT subset of A | {sum(r['sft'] for r in rows):,} | |", ""]
    for field in ("law_kind", "category"):
        out += [f"## By {field.replace('_', ' ')}", "", f"| {field} | A | B | C | X | SFT |",
                "|---|---:|---:|---:|---:|---:|"]
        for v in sorted({r[field] for r in rows}):
            c = Counter(r["group"] for r in rows if r[field] == v)
            sft = sum(r["sft"] for r in rows if r[field] == v)
            out.append(f"| {v} | " + " | ".join(f"{c[g]:,}" for g in groups) + f" | {sft:,} |")
        out.append("")
    out += ["## Reasons (an article can have several)", "", "| group | reason | articles |", "|---|---|---:|"]
    why = Counter((r["group"], w) for r in rows for w in r["reasons"])
    out += [f"| {g} | {w} | {c:,} |" for (g, w), c in sorted(why.items(), key=lambda kv: (kv[0][0], -kv[1]))]
    out += ["", "## Gate fail share by feature value", ""]
    for name, t in table.items():
        out.append(f"- {name}: " + "; ".join(f"{v}: {d['fail_pct']}% of {d['n']:,}" for v, d in t.items()))
    return "\n".join(out) + "\n"


def assign(articles: list[dict], holdout: set[str]) -> list[dict]:
    rows = []
    for r in articles:
        g, why = group_of(r, holdout)
        rows.append({"key": r["key"], "law": r["law"], "bcid": r.get("bcid"), "group": g, "reasons": why,
                     "law_kind": r.get("law_kind", "?"), "category": r["category"]})
    chosen = balance(rows)
    for r in rows:
        r["sft"] = r["key"] in chosen
    return rows


def main(a) -> None:
    src = a.gate_run
    articles = list(runs.read_jsonl(src / "articles.jsonl"))
    holdout: set[str] = set()
    for path in a.holdout or []:
        holdout |= {r["law"] for r in runs.read_jsonl(path)}
    rows = assign(articles, holdout)
    table = feature_table(articles)
    run = runs.new_run(a.to, "ml_groups")
    runs.write_jsonl(run / "groups.jsonl", rows)
    summary = {"articles": len(rows), "sizes": dict(Counter(r["group"] for r in rows)),
               "sft": sum(r["sft"] for r in rows), "holdout_laws": len(holdout)}
    (run / "summary.json").write_text(json.dumps({**summary, "by_feature": table}, ensure_ascii=False, indent=1),
                                      encoding="utf-8")
    (run / "report.md").write_text(report(rows, table), encoding="utf-8")
    inputs = [runs.input_ref(src / n, f"gate {n}", src.name) for n in ("articles.jsonl", "best.jsonl")]
    inputs += [runs.input_ref(p, "held-out laws", p.parent.name) for p in a.holdout or []]
    runs.write_manifest(run, "ml_groups", inputs,
                        {"limits": LIMITS, "quality_defects": QUALITY_DEFECTS, "balance": BALANCE, "seed": SEED})
    print(json.dumps({"run": run.name, **summary}))
