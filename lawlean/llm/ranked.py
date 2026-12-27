# SPDX-License-Identifier: Apache-2.0
"""A ranked answer: where a model picks from a fixed list of options it gives its first, second and third choice with
probabilities, [{"label": option, "p": number}]. One form and one validator for every task (docs/contracts/ranked.md);
the annotation labellers use the same (lawlean/annot/record.py).

In a stored answer the field keeps the first choice, so everything downstream reads it as before, and the list is stored
beside it as `<field>_ranked`. An answer with a single label (no list) is read as one choice without p.

A stated probability of a model is an ordering, not a calibrated figure, until it is measured against labels.
"""
from __future__ import annotations

import math
from typing import Any, Callable

MAX_CHOICES = 3
SUFFIX = "_ranked"
_SUM_SLACK = 1e-9              # binary rounding of figures that add to 1


def _is_number(p: Any) -> bool:
    return not isinstance(p, bool) and isinstance(p, (int, float)) and math.isfinite(p)


def check_p(p: Any) -> list[str]:
    return [] if _is_number(p) and 0 <= p <= 1 else [f"p={p!r} is not a number in [0, 1]"]


def check_ranked(candidates: Any, values: Any | Callable[[Any], bool], where: str = "the options") -> list[str]:
    """Problems of a ranked answer (empty when it is valid): 1 to 3 {label, p}, distinct labels out of `values` (a
    collection, or a predicate for lists that depend on the input), p in [0, 1], never rising, the first above 0, sum at
    most 1 (the rest is "some other label"). Nothing is repaired."""
    if not isinstance(candidates, list) or not 1 <= len(candidates) <= MAX_CHOICES:
        return [f"candidates must be a list of 1 to {MAX_CHOICES} entries"]
    if any(not isinstance(c, dict) or set(c) != {"label", "p"} for c in candidates):
        return ["every candidate must be an object with exactly label and p"]
    # the type counts: 1, 1.0 and True are not the same option
    allowed = values if callable(values) else lambda x: any(type(x) is type(v) and x == v for v in values)
    out, seen, figures = [], [], []
    for c in candidates:
        label, p = c["label"], c["p"]
        if not isinstance(label, (str, int, type(None))) or not allowed(label):
            out.append(f"candidate label {label!r} is not in {where}")
        elif (type(label), label) in seen:
            out.append(f"candidate label {label!r} is given twice")
        else:
            seen.append((type(label), label))
        bad = check_p(p)
        out += bad
        if not bad:
            figures.append(p)
    if len(figures) == len(candidates):
        if any(b > a for a, b in zip(figures, figures[1:])):
            out.append("probabilities must be in descending order")
        if figures[0] <= 0:
            out.append("the first choice needs a probability above 0")
        if math.fsum(figures) > 1 + _SUM_SLACK:
            out.append("probabilities add to more than 1")
    return out


def take_first(obj: dict, field: str, values, where: str | None = None) -> list[str]:
    """In a fresh model answer: replace a ranked list in obj[field] by its first choice and keep the list in
    obj[field + "_ranked"]. A single label stays as it is. An invalid list is left untouched and reported."""
    if not isinstance(obj, dict) or field not in obj:
        return []
    value = obj[field]
    if not isinstance(value, list):
        obj.pop(field + SUFFIX, None)                  # only a checked list is stored under this name
        return []
    bad = check_ranked(value, values, where or f"the options of {field}")
    if bad:
        return [f"{field}: {b}" for b in bad]
    obj[field] = value[0]["label"]
    obj[field + SUFFIX] = value
    return []


def read(obj: dict, field: str) -> list[dict]:
    """The choices of a stored answer, old or new: an old single label is one choice with p = None."""
    if not isinstance(obj, dict):
        return []
    if obj.get(field + SUFFIX):
        return obj[field + SUFFIX]
    return [{"label": obj[field], "p": None}] if field in obj else []


def weighted(candidates: list[dict]) -> list[dict]:
    """The choices that carry weight (an entry with p = 0 counts as left out)."""
    return [c for c in candidates if c["p"] > 0]


def p1(candidates: list[dict]) -> float | None:
    return candidates[0]["p"] if candidates else None


def margin(candidates: list[dict]) -> float | None:
    """p1 - p2 (p1 when there is no second choice); None for an answer without probabilities."""
    if p1(candidates) is None:
        return None
    w = weighted(candidates)
    return round(w[0]["p"] - (w[1]["p"] if len(w) > 1 else 0.0), 9)


def others(candidates: list[dict]) -> str:
    """Second and third choice as one cell of a table."""
    return "; ".join(f"{'null' if c['label'] is None else c['label']} {c['p']:g}" for c in candidates[1:])


def sort_key(candidates: list[dict], by: str) -> tuple[int, float]:
    """by "p": the highest p1 first; by "margin": the smallest p1 - p2 (the closest call) first. Answers without
    probabilities come last in both."""
    if p1(candidates) is None:
        return (1, 0.0)
    return (0, -p1(candidates) if by == "p" else margin(candidates))


SORTS = ("p", "margin")
