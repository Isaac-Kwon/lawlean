# SPDX-License-Identifier: Apache-2.0
"""Precision and recall of the modality detector against span-keyed labels (NM3).

A store is a `.jsonl` file or a directory of them. One record per predicate occurrence: `uid`, `start`, `end`,
`text_sha256` (at the top level or under `key`), `reading` and `function` (at the top level or under `facets`) and `tier`.
The detected class is the one `nlp.clauses` gives the clause that holds the last character of the span. A record is
matched to a unit text when `text_sha256` is the hash of that text, or of the span cut from it.

The detector gives the class of an ending and the label gives a reading, so the two are compared through `COMPATIBLE`:
per class, the share of its hits whose reading admits it (precision); per reading, the share detected with an admitted
class (recall). Only records whose function is `rule` (or not stated) are scored. Tiers are reported apart.
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from lawlean.nlp import clauses

# reading of a label -> the detector classes that agree with it. No reading names `negation`: it is a polarity, not a
# reading, so its precision is not measured here.
COMPATIBLE: dict[str, frozenset[str]] = {k: frozenset(v) for k, v in {
    "duty": ("obligation",),
    "prohibition": ("prohibition", "cannot"),
    "permission": ("may", "may+not"),
    "claim": ("may",),
    "power": ("may",),
    "no_power": ("cannot",),
    "no_right": ("cannot",),
    "constitutive": ("deeming", "presumption", "declarative"),
    "bound": ("cannot", "prohibition", "obligation", "declarative"),
    "factual": ("declarative",),
}.items()}
UNSCORED_CLASSES = ("negation",)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def records(store: Path):
    files = sorted(store.rglob("*.jsonl")) if store.is_dir() else [store]
    for f in files:
        with f.open(encoding="utf-8") as fh:
            for ln in fh:
                if not ln.strip():
                    continue
                r = json.loads(ln)
                key = r.get("key") if isinstance(r.get("key"), dict) else {}
                flat = {**r, **key, **(r.get("facets") or {})}
                if all(k in flat for k in ("uid", "start", "end", "text_sha256")):
                    yield flat


def match(record: dict, texts: list[str]) -> str | None:
    for t in texts:
        if record["text_sha256"] in (sha(t), sha(t[record["start"]:record["end"]])):
            return t
    return None


def detect(cls: list[dict], end: int) -> str | None:
    """The class of the clause (from `clauses.analyze`) that holds the character before `end`."""
    for c in cls:
        if c["start"] <= end - 1 < c["end"]:
            return c["modality"]
    return None


def score(recs: list[dict], texts: dict[str, list[str]]) -> dict:
    """{'rows': [{tier, measure, name, agree, n, value}], 'skipped': {reason: n}}."""
    pairs: list[tuple[str, str, str]] = []          # (tier, detected class, reading)
    skipped: Counter = Counter()
    cache: dict[str, list[dict]] = {}
    for r in recs:
        reading = r.get("reading")
        if reading not in COMPATIBLE:
            skipped["no_reading"] += 1
            continue
        if r.get("function") not in (None, "", "rule"):
            skipped["function_not_rule"] += 1
            continue
        text = match(r, texts.get(r["uid"], []))
        if text is None:
            skipped["text_not_found"] += 1
            continue
        key = sha(text)
        if key not in cache:
            cache[key] = clauses.analyze(text)
        got = detect(cache[key], r["end"])
        if got is None:
            skipped["no_clause_at_span"] += 1
            continue
        pairs.append((str(r.get("tier") or "unstated"), got, reading))
    rows = []
    for tier in sorted({p[0] for p in pairs}):
        mine = [p for p in pairs if p[0] == tier]
        for measure, at in (("precision", 1), ("recall", 2)):
            total, ok = Counter(), Counter()
            for p in mine:
                if measure == "precision" and p[1] in ("declarative",) + UNSCORED_CLASSES:
                    continue
                total[p[at]] += 1
                ok[p[at]] += p[1] in COMPATIBLE[p[2]]
            rows += [{"tier": tier, "measure": measure, "name": k, "agree": ok[k], "n": total[k], "value": f"{ok[k] / total[k]:.3f}"}
                     for k in sorted(total)]
    return {"rows": rows, "skipped": dict(skipped), "scored": len(pairs)}
