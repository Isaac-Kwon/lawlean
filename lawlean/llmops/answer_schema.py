# SPDX-License-Identifier: Apache-2.0
"""JSON schema of one sym/p7 answer, for `output_config.format` (switched on by `"answer_schema": true` in the run
configuration). It fixes the shape only: formula strings cannot be constrained, and `symir` still checks every answer.

Two things the validator kept rejecting are fixed by it: an effect `value` without `bound`, and an empty `penalties`
(`minItems: 1`, one of the two values the API accepts). Keywords used are those the installed SDK passes on: types,
enum, anyOf, required, additionalProperties false, minItems 1.

Not settled: the documentation at hand states no limit on schema size or on the number of optional properties
(`optional_properties`), so it is off by default and has not been sent to the API.
"""
from __future__ import annotations

from lawlean.lean import symir

_S = {"type": "string"}
_N = {"type": "number"}
_B = {"type": "boolean"}


def _enum(values) -> dict:
    return {"type": "string", "enum": list(values)}


def _arr(items: dict, some: bool = False) -> dict:
    return {"type": "array", "items": items, **({"minItems": 1} if some else {})}


def _obj(required: dict, optional: dict | None = None) -> dict:
    return {"type": "object", "properties": {**required, **(optional or {})}, "required": list(required),
            "additionalProperties": False}


KINDS = ("obligation", "prohibition", "permission", "power", "right", "deeming", "presumption", "constitutive",
         "declaration")
SKIPS = ("delegation", "sanction", "deeming", "definition", "mutatis")
CLASSES = ("personal_data", "record", "body", "proceeding", "money", "measure", "right", "rule", "act", "person")
VOCAB_KINDS = ("prim", "def", "delegated", "ot", "timely", "measure", "ext")


def schema() -> dict:
    value = _obj({"num": _S, "unit": _enum(symir.EFFECT_UNITS), "bound": _enum(symir.EFFECT_BOUNDS)})
    effect = _obj({"kind": _enum(symir.EFFECT_KINDS), "what": _S, "span": _S},
                  {"value": value, "anchor": _S, "until": _S, "holder": _S, "unless": _S})
    effects = {"anyOf": [_enum(("none",)), _arr(effect)]}
    mark = {"effect": effects, "effect_none": _S, "note": _S}
    norm = {"anyOf": [
        _obj({"slot": _S, "skip": _enum(SKIPS)}, mark),
        _obj({"slot": _S, "kind": _enum(KINDS), "vars": _arr(_S), "subject": _S, "cond": _S, "act": _S, "tgt": _S,
              "tgt_class": _enum(CLASSES), "obj": _S, "obj_class": _enum(CLASSES)},
             {"exempt": _S, "alt": _S, "overrides": _arr(_S), **mark})]}
    amount = {"max": _N, "min": _N, "unit": _enum(symir.PENALTY_UNITS), "ratio": _arr(_N, True), "of": _S}
    item = _obj({"kind": _enum(symir.PENALTY_KINDS)},
                {**amount, "min_unit": _enum(symir.PENALTY_UNITS), "min_ratio": _arr(_N, True),
                 "set_by": _enum(symir.SET_BY), "ref": _S, "when": _S, "per": _enum(symir.PENALTY_PER), "times": _S,
                 "plus": _S, "exact": _B, "higher_of": _arr(_obj({}, amount), True)})
    head = {"id": _S, "src": _S, "sort": _enum(("과징금", "과태료", "이행강제금", "형벌")), "imposer": _S}
    sanction = {"anyOf": [
        _obj({**head, "mandatory": _B, "subject": _S, "trigger": _S, "penalties": _arr(item, True)},
             {"combine": _enum(symir.COMBINE)}),
        _obj({**head, "levy": _obj({"by": _S})})]}
    scope = {"anyOf": [_obj({"allPenal": _B}), _obj({"uids": _arr(_S)})]}
    deeming = _obj({"id": _S, "src": _S, "as": _S, "who": _S, "scope": scope})
    vocab = _obj({"name": _S, "arity": {"type": "integer"}, "kind": _enum(VOCAB_KINDS)},
                 {"src": _S, "gloss": _S, "params": _arr(_S), "def": _S, "instrument": _S, "what": _S, "phrase": _S,
                  "see": _S})
    return _obj({"vocab": _arr(vocab), "norms": _arr(norm), "sanctions": _arr(sanction), "deemings": _arr(deeming)})


def optional_properties(node) -> int:
    """How many properties of the schema may be left out (the figure an API limit would be set on)."""
    if isinstance(node, dict):
        own = len(node["properties"]) - len(node.get("required", [])) if "properties" in node else 0
        return own + sum(map(optional_properties, node.values()))
    return sum(map(optional_properties, node)) if isinstance(node, list) else 0


def mismatches(value, node: dict, at: str = "$") -> list[str]:
    """Where `value` does not fit the schema, for the keywords used here (no jsonschema dependency)."""
    if "anyOf" in node:
        tried = [mismatches(value, n, at) for n in node["anyOf"]]
        return [] if any(not t for t in tried) else min(tried, key=len)
    want = node["type"]
    ok = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int, "number": (int, float)}[want]
    if not isinstance(value, ok) or (want in ("integer", "number") and isinstance(value, bool)):
        return [f"{at}: not {want}"]
    if "enum" in node and value not in node["enum"]:
        return [f"{at}: {value!r} is not in the list"]
    out: list[str] = []
    if want == "object":
        out += [f"{at}: {k} is missing" for k in node["required"] if k not in value]
        out += [f"{at}: {k} is not a property" for k in value if k not in node["properties"]]
        for k, v in value.items():
            if k in node["properties"]:
                out += mismatches(v, node["properties"][k], f"{at}.{k}")
    elif want == "array":
        if len(value) < node.get("minItems", 0):
            out.append(f"{at}: empty")
        for i, v in enumerate(value):
            out += mismatches(v, node["items"], f"{at}[{i}]")
    return out
