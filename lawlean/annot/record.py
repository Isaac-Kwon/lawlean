# SPDX-License-Identifier: Apache-2.0
"""The `lawlean.annot/v1` record: schema (annot_record.v1.json), codebooks (codebooks.json) and the validator.

A record is one labelling of one predicate occurrence, keyed by (uid, start, end, text_sha256). See docs/contracts/annot.md.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
SCHEMA_ID = "lawlean.annot/v1"
FACETS = ("function", "reading", "bearer", "counterparty", "frame", "quantity", "sense")
TIERS = ("silver", "consensus", "contested", "owner")


@lru_cache(maxsize=None)
def schema() -> dict:
    return json.loads((HERE / "annot_record.v1.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def codebooks() -> dict:
    """codebook id -> {modality, label_field, values, fields: {name: allowed values}}."""
    return json.loads((HERE / "codebooks.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=None)
def _validator() -> Draft202012Validator:
    return Draft202012Validator(schema())


def key_of(rec: dict) -> tuple[str, int, int, str]:
    return rec["uid"], rec["start"], rec["end"], rec["text_sha256"]


def check_labels(codebook: str, labels: dict) -> list[str]:
    """Problems of a verbatim label line against its codebook (empty when it is valid)."""
    cb = codebooks().get(codebook)
    if cb is None:
        return [f"unknown codebook {codebook!r}"]
    out = []
    v = labels.get(cb["label_field"])
    if v not in cb["values"]:
        out.append(f"{cb['label_field']}={v!r} is not in codebook {codebook}")
    for name, allowed in cb.get("fields", {}).items():
        got = labels.get(name)
        items = got if isinstance(got, list) else [got]
        if name not in labels or any(x not in allowed for x in items):
            out.append(f"{name}={got!r} is not in codebook {codebook}")
    return out


def validate(rec: dict) -> list[str]:
    """Problems of one record; an empty list means valid."""
    out = [f"{'/'.join(map(str, e.path)) or '.'}: {e.message}" for e in _validator().iter_errors(rec)]
    if out:
        return out
    if not rec["start"] < rec["end"]:
        out.append("start must be before end")
    if len(rec["span_text"]) != rec["end"] - rec["start"]:
        out.append("span_text length differs from end - start")
    a, b = rec["sentence_span"]
    if not (a <= rec["start"] and rec["end"] <= b):
        out.append("span is outside sentence_span")
    for f in FACETS:
        if (rec["facets"][f] is None) != (f in rec["unset"]):
            out.append(f"facet {f}: unset reason must be given exactly when the facet is null")
    if rec["tier"] == "consensus":
        models = {m["model"] for m in rec["lineage"].get("labellers", [])}
        if len(models) < 2:
            out.append("tier consensus needs labellers of two different models")
    out += check_labels(rec["codebook"], rec["labels"])
    return out
