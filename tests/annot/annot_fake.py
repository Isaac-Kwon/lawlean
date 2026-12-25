# SPDX-License-Identifier: Apache-2.0
"""A small invented label study in a temporary workspace: records, study files and a sampling frame with known weights."""
from __future__ import annotations

import json
from pathlib import Path

from lawlean.annot import record, store

EXTRACTION = "20260101-000000-modal_study-test"
LABELS = "20260101-000001-modal_label-test"
MODEL = "model-a"
SHA = "0" * 64


def rec(rid: str, pid: str, sense: str, *, source: str = "hs5", codebook: str = "hs5-obligation", packet: str = "obligation_01",
        uid: str = "L000001.A1", copied: str | None = None, tier: str = "silver", model: str = MODEL, start: int = 0,
        span: str = "하여야 한다", sentence: tuple[int, int] | None = None, **labels) -> dict:
    cb = record.codebooks()[codebook]
    extra = {"actor": "none_or_thing", "clause_function": "rule", "script_error": ["none"], "note": ""} if codebook.startswith("hs5") else {}
    if codebook == "hs2c-other":
        extra = {"actor": "none_or_thing", "bound_on": "none", "reason": ""}
        for name, allowed in cb.get("fields", {}).items():
            extra[name] = allowed[0]
    lab = {"pid": pid, cb["label_field"]: sense, **extra, **labels}
    facets = dict.fromkeys(record.FACETS)
    facets.update(frame=["main"], sense=sense)
    unset = {f: "not judged" for f, v in facets.items() if v is None}
    return {"schema": record.SCHEMA_ID, "id": rid, "uid": uid, "start": start, "end": start + len(span), "text_sha256": SHA,
            "span_text": span, "sentence_span": list(sentence or (0, start + len(span))), "modality": cb["modality"],
            "codebook": codebook, "tier": tier, "facets": facets, "unset": unset, "labels": lab,
            "lineage": {"source": source, "source_run": LABELS, "extraction_run": EXTRACTION,
                        "file": f"out/runs/{LABELS}/merged/labels_all.jsonl", "line": 1, "packet": packet, "pid": pid,
                        "copied_from": copied, "labellers": [{"model": model, "role": "first" if source in ("hs2", "hs2c", "hs5") else "second"}],
                        "prompts": [{"file": "guide.md", "sha256": SHA}]},
            "match": {"method": "sentence_ending"}}


def jsonl(path: Path, rows) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    return path


def stratified(ws: Path) -> Path:
    """Two obligation pools: verb A with 900 distinct lines of which 2 were sampled, verb B with 100 of which 2.
    A's lines are labelled duty_x, B's duty_y, so the sample share of duty_x is 50% and the weighted share 90%."""
    head = ["modality", "attached", "reps", "sampled", "pool"]
    rows = [["obligation", "A하다", "900", "2", "obligation|A하다"], ["obligation", "B하다", "100", "2", "obligation|(rare)"]]
    groups = ws / "out" / "runs" / EXTRACTION / "groups.tsv"
    groups.parent.mkdir(parents=True, exist_ok=True)
    groups.write_text("".join("\t".join(r) + "\n" for r in [head, *rows]), encoding="utf-8")
    lines = [("p1", "obligation|A하다", "authority_bound_act", "in_force", "L000001.A1"),
             ("p2", "obligation|A하다", "authority_bound_act", "not_yet_in_force", "L000001.A2"),
             ("p3", "obligation|(rare)", "regulated_party_duty", "in_force", "L000001.B1.A1"),
             ("p4", "obligation|(rare)", "regulated_party_duty", "in_force", "L000001.A3")]
    jsonl(ws / "out" / "runs" / LABELS / "merged" / "labels_all.jsonl",
          [{"pid": p, "packet": "obligation_01", "group": g, "force": f, "role": "assertion", "sentence": f"문장 {p}"}
           for p, g, _, f, _ in lines])
    run = ws / "out" / "runs" / "20260101-000002-annot_import-test"
    run.mkdir(parents=True, exist_ok=True)
    store.write_records(run / "records.jsonl", [rec(f"hs5:obligation_01:{p}", p, s, uid=u) for p, _, s, _, u in lines])
    return run
