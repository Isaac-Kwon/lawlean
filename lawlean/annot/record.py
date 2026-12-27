# SPDX-License-Identifier: Apache-2.0
"""The `lawlean.annot/v1` record: schema (annot_record.v1.json), codebooks (codebooks.json) and the validator.

A record is one labelling of one predicate occurrence, keyed by (uid, start, end, text_sha256). See docs/contracts/annot.md.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from jsonschema import Draft202012Validator

from lawlean.llm import ranked

HERE = Path(__file__).resolve().parent
SCHEMA_ID = "lawlean.annot/v1"
FACETS = ("function", "reading", "bearer", "counterparty", "frame", "quantity", "sense")
TIERS = ("silver", "consensus", "contested", "owner")
MAX_CANDIDATES = ranked.MAX_CHOICES      # first, second and third choice of a labeller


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


def check_candidates(codebook: str, candidates) -> list[str]:
    """Problems of a ranked answer (empty when it is valid): 1 to 3 {label, p}, distinct labels of the codebook,
    p in [0, 1], never rising, the first above 0, sum at most 1 (the rest is "some other label"). Nothing is repaired."""
    cb = codebooks().get(codebook)
    if cb is None:
        return [f"unknown codebook {codebook!r}"]
    return ranked.check_ranked(candidates, cb["values"], f"codebook {codebook}")


def read_candidates(codebook: str, candidates) -> tuple[list | None, bool, list[str]]:
    """(list to keep, p_invalid, problems) of a labeller's ranked answer: as check_candidates, but figures that alone are
    wrong do not reject it; the labels keep their order and every p is None (lawlean/llm/ranked.py)."""
    cb = codebooks().get(codebook)
    if cb is None:
        return None, False, [f"unknown codebook {codebook!r}"]
    return ranked.accept(candidates, cb["values"], f"codebook {codebook}")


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
    if "candidates" in rec:
        if rec.get("p_invalid"):
            got, _, bad = read_candidates(rec["codebook"], rec["candidates"])
            if got and any(c.get("p") is not None for c in rec["candidates"]):
                bad = ["a p_invalid record has no probabilities"]
        else:
            bad = check_candidates(rec["codebook"], rec["candidates"])
        out += bad
        cb = codebooks().get(rec["codebook"])
        if cb and not bad and rec["candidates"][0]["label"] != rec["labels"].get(cb["label_field"]):
            out.append("the first candidate differs from the label")
    return out
