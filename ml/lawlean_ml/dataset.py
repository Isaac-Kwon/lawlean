# SPDX-License-Identifier: Apache-2.0
"""Training-set format lawlean-ml.example/v1: one JSON object per line, one article per example.

  {schema, article, law, split, ir_schema,
   input:  {units: [{uid, kind, text}], slots: [{slot, unit, hint, proviso}]},
   target: the sym answer {vocab, norms, sanctions, deemings},
   gate:   {gate, checks},
   provenance: {run_id, batch, custom_id, model}}

Splits are by law, so no law is shared between them. Gold laws are always "gold" and never trained on.
"""
from __future__ import annotations

import hashlib

from .bridge import article_slots, ir_schema, require_unsplit
from .triage import triage, units

SCHEMA = "lawlean-ml.example/v1"
GOLD_LAWS = ("L011357", "L011468", "L001242")    # laws covered by lawlean gold/ir.jsonl
TARGET_KEYS = ("vocab", "norms", "sanctions", "deemings")


def split_of(law: str) -> str:
    if law in GOLD_LAWS:
        return "gold"
    bucket = int(hashlib.sha256(law.encode()).hexdigest()[:8], 16) % 20
    return "dev" if bucket == 0 else "test" if bucket == 1 else "train"


def example(uid: str, law_id: str, article: dict, answer: dict, provenance: dict, schema: dict | None = None) -> dict:
    law = uid.split(".")[0]
    require_unsplit(answer, uid)
    return {
        "schema": SCHEMA, "article": uid, "law": law, "split": split_of(law), "ir_schema": schema or ir_schema(),
        "input": {"units": units(law_id, article),
                  "slots": [{"slot": s["slot"], "unit": s["unit"], "hint": s["hint"],
                             "proviso": bool(s.get("proviso"))} for s in article_slots(law_id, article)]},
        "target": {k: answer.get(k) or [] for k in TARGET_KEYS},
        "gate": triage(law_id, article, answer),
        "provenance": provenance,
    }


_ORDER = {"pass": 0, "deferred": 1, "fail": 2}


def better(new: dict, old: dict) -> bool:
    """Which of two answers for one article to keep: the better gate, then fewer failed checks."""
    def rank(e):
        g = e["gate"]
        return _ORDER[g["gate"]], sum(c["status"] == "fail" for c in g["checks"].values())
    return rank(new) < rank(old)
