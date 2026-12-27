# SPDX-License-Identifier: Apache-2.0
"""A ranked answer: where a model picks from a fixed list of options it gives its first, second and third choice with
probabilities, [{"label": option, "p": number}]. One form and one validator for every task (docs/contracts/ranked.md);
the annotation labellers use the same (lawlean/annot/record.py).

In a stored answer the field keeps the first choice, so everything downstream reads it as before, and the list is stored
beside it as `<field>_ranked`. An answer with a single label (no list) is read as one choice without p.

Where the labels and their order are valid and only the figures break the form (missing, out of range, rising, a sum
above 1), the order is kept, every p of the list is null and the answer is marked `p_invalid`. Nothing is renormalised.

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


def check_form(candidates: Any, values: Any | Callable[[Any], bool], where: str = "the options") -> list[str]:
    """Problems of the labels of a ranked answer: 1 to 3 entries, distinct labels out of `values` (a collection, or a
    predicate for lists that depend on the input). An answer with these problems fails as a whole."""
    if not isinstance(candidates, list) or not 1 <= len(candidates) <= MAX_CHOICES:
        return [f"candidates must be a list of 1 to {MAX_CHOICES} entries"]
    if any(not isinstance(c, dict) or "label" not in c or set(c) - {"label", "p"} for c in candidates):
        return ["every candidate must be an object with label and p"]
    # the type counts: 1, 1.0 and True are not the same option
    allowed = values if callable(values) else lambda x: any(type(x) is type(v) and x == v for v in values)
    out, seen = [], []
    for c in candidates:
        label = c["label"]
        if not isinstance(label, (str, int, type(None))) or not allowed(label):
            out.append(f"candidate label {label!r} is not in {where}")
        elif (type(label), label) in seen:
            out.append(f"candidate label {label!r} is given twice")
        else:
            seen.append((type(label), label))
    return out


def check_figures(candidates: list[dict]) -> list[str]:
    """Problems of the probabilities of a list whose form is valid: p in [0, 1], never rising, the first above 0, sum at
    most 1 (the rest is "some other label")."""
    out, figures = [], []
    for c in candidates:
        bad = check_p(c.get("p"))
        out += bad
        if not bad:
            figures.append(c["p"])
    if len(figures) == len(candidates):
        if any(b > a for a, b in zip(figures, figures[1:])):
            out.append("probabilities must be in descending order")
        if figures[0] <= 0:
            out.append("the first choice needs a probability above 0")
        if math.fsum(figures) > 1 + _SUM_SLACK:
            out.append("probabilities add to more than 1")
    return out


def check_ranked(candidates: Any, values: Any | Callable[[Any], bool], where: str = "the options") -> list[str]:
    """All problems of a ranked answer (empty when it is valid)."""
    return check_form(candidates, values, where) or check_figures(candidates)


def accept(candidates: Any, values, where: str = "the options") -> tuple[list[dict] | None, bool, list[str]]:
    """(list to store, p_invalid, problems of the form). Invalid figures alone do not fail an answer: the labels keep
    their order and every p is None. The list is None when the form is broken."""
    bad = check_form(candidates, values, where)
    if bad:
        return None, False, bad
    if check_figures(candidates):
        return [{"label": c["label"], "p": None} for c in candidates], True, []
    return candidates, False, []


def take_first(obj: dict, field: str, values, where: str | None = None) -> list[str]:
    """In a fresh model answer: replace a ranked list in obj[field] by its first choice and keep the list in
    obj[field + "_ranked"]; obj["p_invalid"] is set when only the figures were wrong. A single label stays as it is.
    A list whose form is invalid is left untouched and reported."""
    if not isinstance(obj, dict) or field not in obj:
        return []
    value = obj[field]
    if not isinstance(value, list):
        obj.pop(field + SUFFIX, None)                  # only a checked list is stored under this name
        return []
    got, invalid, bad = accept(value, values, where or f"the options of {field}")
    if got is None:
        return [f"{field}: {b}" for b in bad]
    obj[field] = got[0]["label"]
    obj[field + SUFFIX] = got
    if invalid:
        obj["p_invalid"] = True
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
    return "; ".join(("null" if c["label"] is None else str(c["label"])) + ("" if c["p"] is None else f" {c['p']:g}")
                     for c in candidates[1:])


def p_group(obj: dict, field: str) -> str:
    """"p": a ranked answer with figures; "p_invalid": ranked, its figures were wrong; "no_p": a single label."""
    got = read(obj, field)
    if p1(got) is not None:
        return "p"
    return "p_invalid" if isinstance(obj, dict) and obj.get(field + SUFFIX) else "no_p"


def sort_key(obj: dict, field: str, by: str) -> tuple[int, float]:
    """by "p": the highest p1 first; by "margin": the smallest p1 - p2 (the closest call) first. Then the answers with
    invalid figures as a group of their own, then those without probabilities."""
    group = p_group(obj, field)
    if group != "p":
        return (1 if group == "p_invalid" else 2, 0.0)
    got = read(obj, field)
    return (0, -p1(got) if by == "p" else margin(got))


SORTS = ("p", "margin")
