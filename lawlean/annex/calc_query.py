# SPDX-License-Identifier: Apache-2.0
"""The keys of a query. A key the calculator does not know is refused and named, at every level; a key it knows but
that does not change the answer of the case at hand is listed in `unused_facts`."""
from __future__ import annotations

import json

from .calc import Refuse

LOOKUP = frozenset({"row", "column", "section", "num", "of", "share", "year", "unit", "annex"})
QUERY = LOOKUP | {"id", "compute", "facts", "b", "as_of"}
MORE = "cdefgh"                                                  # further lookups written under their own names
OFFENCE = frozenset({"count", "of", "priors"})
PRIOR = frozenset({"ordinal", "years_ago", "years_since_end", "counts"})
CONSTANT = (frozenset({"given", "unit"}), frozenset({"quote", "value", "row", "column"}))
EITHER = frozenset({"either", "name"})


def _unknown(node: dict, known, where: str) -> None:
    if extra := sorted(set(node) - set(known)):
        raise Refuse(f"the query has keys that are not known {where}: {', '.join(map(str, extra))}")


def _object(x, where: str) -> dict:
    if not isinstance(x, dict):
        raise Refuse(f"{where} is an object")
    return x


def _values(x, where: str) -> None:
    """Objects inside a value: only {"either": ...} stands for a value."""
    if isinstance(x, dict):
        if "either" not in x:
            raise Refuse(f"{where} is a value, not an object with the keys {', '.join(map(str, x))}")
        _unknown(x, EITHER, f"in {where}")
    elif isinstance(x, list):
        for y in x:
            _values(y, where)


def _lookup(node: dict, known, where: str) -> None:
    _unknown(node, known, where)
    for k in LOOKUP - {"num"}:
        if k in node:
            _values(node[k], f"{where.strip()} \"{k}\"")
    if "num" in node and "either" not in (num := _object(node["num"], "\"num\"")):
        for k, v in num.items():
            if isinstance(v, dict) and "either" not in v:      # {"average": [..]}: the mean of the amounts
                _unknown(v, {"average"}, "in \"num\"")
            else:
                _values(v, "\"num\"")


def _compute(x) -> None:
    if isinstance(x, list):
        for y in x:
            _compute(y)
    elif isinstance(x, dict) and "either" not in x:
        if "given" in x or "quote" in x:                 # any other object is refused where it is read
            _unknown(x, CONSTANT["given" not in x], "in a compute node")


def normalise(query: dict) -> dict:
    """The query with `c`, `d`, ... put into the list of `b`; refuses a key that is not known."""
    _unknown(query, QUERY | set(MORE), "")
    _lookup({k: v for k, v in query.items() if k in LOOKUP}, LOOKUP, "in the query")
    more = []
    if "b" in query:
        more = query["b"] if isinstance(query["b"], list) else [query["b"]]
    if named := [k for k in MORE if k in query]:
        if "b" not in query or isinstance(query["b"], list):
            raise Refuse(f"further lookups are a list under \"b\", or \"b\", \"c\", ... each one object; the query "
                         f"has {', '.join(named)} with " + ("a list under \"b\"" if "b" in query else "no \"b\""))
        if named != list(MORE[:len(named)]):
            raise Refuse(f"lookups are named \"b\", \"c\", ... without a gap, the query has b, {', '.join(named)}")
        more = [*more, *(query[k] for k in named)]
    for n, x in enumerate(more):
        where = f"in lookup \"{'bcdefgh'[n:n + 1] or n + 2}\""
        _lookup(_object(x, f"a further lookup ({where})"), LOOKUP, where)
        if "annex" in x and x["annex"] != query.get("annex"):
            raise Refuse(f"every lookup is in the annex of the query; {where} names {x['annex']}")
    if "compute" in query:
        _compute(query["compute"])
    if "facts" in query:
        facts = _object(query["facts"], "\"facts\"")
        offence = facts.get("offence")
        if offence is not None and not (isinstance(offence, dict) and "either" in offence):
            offence = _object(offence, "\"offence\"")
            _unknown(offence, OFFENCE, "in \"offence\"")
            for p in offence.get("priors") or []:
                _unknown(_object(p, "an earlier disposition"), PRIOR, "in an earlier disposition")
    if not named:
        return query
    return {**{k: v for k, v in query.items() if k not in MORE}, "b": more}


def _without(query: dict, path: tuple) -> dict:
    out = json.loads(json.dumps(query))
    at = out
    for k in path[:-1]:
        at = at[k]
    del at[path[-1]]
    return out


def droppable(query: dict, applied: list) -> list[tuple]:
    """[(name, value, path)] of the keys an answer may turn out not to read."""
    out = []

    def lookup(node: dict, at: tuple, name: str) -> None:
        for k in ("of", "share", "year"):
            if k in node:
                out.append((name + k, node[k], (*at, k)))
        for unit, v in (node.get("num") or {}).items():
            out.append((f"{name}num.{unit}", v, (*at, "num", unit)))

    lookup(query, (), "")
    if isinstance(query.get("b"), dict):
        lookup(query["b"], ("b",), "b.")
    for i, x in enumerate(query["b"] if isinstance(query.get("b"), list) else []):
        lookup(x, ("b", i), f"{'bcdefgh'[i]}.")
    facts = query.get("facts") or {}
    # with several lookups "combine" is read however the values come out, and an offence that a window of the annex
    # was checked against is read too
    several = "b" in query or "compute" in query
    checked = {r["kind"] for r in applied} & {"repeat_window", "step_sanction", "step_replacement"}
    for k in ("combine", "combine_extra", "ceiling", "round", "repetitions", "offence"):
        if k in facts and facts[k] is not False and not (k.startswith("combine") and several) \
                and not (k == "offence" and checked):
            out.append((k, facts[k], ("facts", k)))
    return out


def said(out: dict) -> str:
    """What of an answer a key of the query could change."""
    parts = {k: out.get(k) for k in ("status", "value", "unit", "disposition", "otherwise", "open_above",
                                     "open_below")}
    parts["cases"] = [[c.get("value"), c.get("unit"), [(a["id"], a["holds"]) for path in
                       (c.get("assume", []), *c.get("or_assume", [])) for a in path]]
                      for c in out.get("cases") or []]
    return json.dumps(parts, ensure_ascii=False, sort_keys=True, default=str)


def unused(query: dict, out: dict, solve) -> dict:
    """`out` with every key listed in `unused_facts` whose removal leaves the answer as it is."""
    if out.get("status") == "refused":
        return out
    listed = list(out.get("unused_facts") or [])
    for name, value, path in droppable(query, out.get("applied") or []):
        if any(x["fact"] == name for x in listed):
            continue
        if said(solve(_without(query, path))) == said(out):
            listed.append({"fact": name, "value": value})
    return {**out, "unused_facts": listed}
