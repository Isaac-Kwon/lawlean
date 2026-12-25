# SPDX-License-Identifier: Apache-2.0
"""Answers a query: the lookups of lawlean/annex/calc.py, then the general rules of the annex (annex_rules records).

`query["facts"]` says which rules the case calls for; every amount, fraction and period of a rule comes from the
annex_rules record, never from the query (except `ceiling`, a ceiling the statute sets and the annex only names)::

    reduce, aggravate  true: a ground holds. The range up to the fraction of the reduction / aggravation rule
    ground             words that pick one of several reduction or aggravation rules
    arrears            true: an exclusion "no reduction" applies
    offence            {"count": n, "priors": [{"years_ago": x, "ordinal": k}]}: checked against the window rule
    combine            "heaviest" or "sum" of the lookups "a" and "b"; combine_extra: the case asks for the addition
                       to the heaviest standard, so that rule has to be read
    as                 "day" or "month": the unit of a suspension in the answer (needs the days of a month)
    ceiling            the statute's maximum, in the unit of the answer
    round              true: cut as the rounding rule says
    unsupported        words: the case needs a rule this calculator does not apply, so it is refused

A rule that is needed and was not read, or a sentence on the same subject that was only partly read, refuses the
query and is named. Where discretion is involved the answer is a review candidate, never a decision.
"""
from __future__ import annotations

import re
from fractions import Fraction

from . import values
from .calc import Refuse, evaluate, number, resolve, show, show_span

# words by which a sentence not fully read may be about a rule
TOPICS = {"reduction": r"감경|줄[이여일]", "aggravation": r"가중|늘[리려릴]", "cap": r"상한|넘을 수 없|초과할 수 없|넘지 못",
          "heaviest": r"무거운|둘 이상", "sum_of_several": r"합산|둘 이상", "repeat_window": r"최근\s?\S{0,4}년",
          "rounding": r"끝수|버린|버리|절사", "unit_conversion": r"1개월.{0,10}30일"}


class Rules:
    """The annex_rules record of one annex (None: there is none, or no annex_rules run was given)."""

    def __init__(self, record: dict | None, given: bool) -> None:
        self.record, self.given = record, given
        self.applied: list[str] = []

    def unread(self) -> list[str]:
        return [s["text"] for s in (self.record or {}).get("segments", []) if s["status"] in ("partial", "none")]

    def check_read(self, kind: str) -> None:
        for text in self.unread():
            if re.search(TOPICS[kind], text):
                raise Refuse(f"the {kind} rule is only partly read: \"{text[:120]}\"")

    def of(self, kind: str) -> list[dict]:
        return [r for r in (self.record or {}).get("rules", []) if r["kind"] == kind]

    def missing(self, kind: str) -> Refuse:
        why = ("no annex_rules run is given" if not self.given else
               "the annex has no general rules on record" if self.record is None else
               "it was not read from the annex's general rules")
        return Refuse(f"the {kind} rule is needed and {why}")

    def one(self, kind: str, rules: list, value):
        """The single value that the matching rules state."""
        if not rules:
            raise self.missing(kind)
        got = {value(r) for r in rules}
        if len(got) > 1:
            raise Refuse(f"the {kind} rules of the annex disagree; say which ground holds")
        self.applied.append(kind)
        return got.pop()

    def month_days(self) -> Fraction:
        self.check_read("unit_conversion")
        return self.one("unit_conversion", [r for r in self.of("unit_conversion") if r["params"].get("month_days")],
                        lambda r: number(r["params"]["month_days"]))

    def number_rule(self, name: str) -> Fraction:
        return self.month_days()

    def fraction(self, kind: str, rules: list, ground: str | None) -> Fraction:
        usable = [r for r in rules if r["params"].get("mode") in ("up_to", "add_within") and r["params"].get("fraction")]
        if ground:
            usable = [r for r in usable if ground in r.get("source", "") + str(r.get("conditions"))]
        return self.one(kind, usable, lambda r: number(r["params"]["fraction"]))

    def window(self, offence: dict) -> None:
        self.check_read("repeat_window")
        years = self.one("repeat_window", self.of("repeat_window"), lambda r: number(r["params"]["years"]))
        inside = [p.get("ordinal", 1) for p in offence.get("priors", []) if number(p["years_ago"]) <= years]
        count = max(inside, default=0) + 1
        if count != offence["count"]:
            raise Refuse(f"within {show(years)} years this is offence {count}, the query asks for {offence['count']}")


def _amount(text: str, unit: str, rules: Rules) -> Fraction | None:
    """A ceiling written in an annex ("3천만원", "6개월") in the unit of the answer; None if it is of another kind."""
    got = values.atom(text)
    if not got:
        return None
    if got["type"] == "money":
        return number(got["value"]) if unit == "원" else None
    if got["type"] == "duration" and unit in ("개월", "일") and got["unit"] in ("년", "개월"):
        months = number(got["value"]) * (12 if got["unit"] == "년" else 1)
        return months if unit == "개월" else months * rules.month_days()
    if got["type"] == "duration" and got["unit"] == unit:
        return number(got["value"])
    return None


def _cap(x: tuple, unit: str, raised: bool, facts: dict, rules: Rules) -> tuple:
    """Fixed ceilings of the annex on money always, on periods when the value was raised or combined; a statutory
    ceiling only when raised, and it has to be given."""
    limits = [r["limit"] for k in ("cap", "aggravation") for r in rules.of(k) if r.get("limit")]
    if raised:
        rules.check_read("cap")
    for limit in limits:
        if limit["kind"] == "fixed" and (unit == "원" or raised):
            top = _amount(limit["value"], unit, rules)
            if top is None:
                if raised:
                    raise Refuse(f"the cap '{limit['value']}' cannot be read in {unit}")
                continue
            if x[1] > top:
                rules.applied.append("cap")
            x = (min(x[0], top), min(x[1], top))
        elif limit["kind"] == "statutory_maximum" and raised:
            if "ceiling" not in facts:
                raise Refuse(f"the cap of {limit['ref']} is needed and the annex does not state its amount "
                             "(give facts.ceiling)")
            top = number(facts["ceiling"])
            rules.applied.append("cap")
            x = (min(x[0], top), min(x[1], top))
    return x


def _combine(how: str, a: tuple, b: tuple, facts: dict, rules: Rules) -> tuple:
    if how == "sum":
        rules.check_read("sum_of_several")
        rules.one("sum_of_several", rules.of("sum_of_several"), lambda r: "sum")
        return a[0] + b[0], a[1] + b[1]
    if how != "heaviest":
        raise Refuse(f"unknown way to combine: {how!r}")
    rules.check_read("heaviest")
    top = (max(a[0], b[0]), max(a[1], b[1]))
    more = [r for r in rules.of("aggravation") if r["params"].get("object") == "heaviest standard"
            and r["params"].get("fraction_of", "heaviest standard") == "heaviest standard"]
    if not more:
        if not rules.of("heaviest") or facts.get("combine_extra"):
            raise rules.missing("heaviest" if not rules.of("heaviest") else "addition to the heaviest standard")
        rules.applied.append("heaviest")
        return top
    f = rules.fraction("aggravation", more, None)
    rules.applied.append("heaviest")
    return top[0], min(top[1] * (1 + f), a[1] + b[1])           # never more than the separate standards together


def _words(v) -> str:
    return v if isinstance(v, str) else show_span(v)


def _scalar_duration(v: dict):
    """(value, unit) of a suspension looked up as months and days; a Refuse if both are set."""
    if v["day"] == (0, 0):
        return v["mo"], "개월"
    if v["mo"] == (0, 0):
        return v["day"], "일"
    return Refuse("the period has months and days; say how many days a month counts"), None


def answer(query: dict, record: dict | None, rule_record: dict | None = None, rules_given: bool = False) -> dict:
    """The answer to one query; `record` is the annex_tables record of its annex, `rule_record` the annex_rules one."""
    out = {"id": query.get("id"), "annex": query.get("annex"), "status": "refused", "value": None, "unit": None,
           "review_candidate": False, "reason": None, "applied": [], "unread_rules": 0, "doubts": []}
    rules = Rules(rule_record, rules_given)
    out["unread_rules"] = len(rules.unread())
    try:
        if record is None:
            raise Refuse("annex not in the tables")
        _answer(query, record, rules, out)
    except Refuse as e:
        out.update(status="refused", value=None, reason=str(e))
    out["applied"] = sorted(set(rules.applied))
    return out


def _answer(query: dict, record: dict, rules: Rules, out: dict) -> None:
    facts = query.get("facts", {})
    if facts.get("unsupported"):
        raise Refuse(f"needs a rule this calculator does not apply: {facts['unsupported']}")
    vals: dict = {}
    units: dict = {}
    for name in ("a", "b"):
        if name == "b" and "b" not in query:
            break
        q = {**query, **query["b"]} if name == "b" else query
        got = resolve(record, q)
        out["doubts"] = sorted(set(out["doubts"]) | set(got["doubts"]))
        v, units[name] = got["value"], q.get("unit")
        if q.get("unit") == "susp":
            vals[f"{name}.mo"], vals[f"{name}.day"] = v["mo"], v["day"]
            v, units[name] = _scalar_duration(v)
            want = {"day": "일", "month": "개월"}.get(facts.get("as"))
            if want:
                md = rules.month_days()
                months, days = vals[f"{name}.mo"], vals[f"{name}.day"]
                v = ((months[0] * md + days[0], months[1] * md + days[1]) if want == "일"
                     else (months[0] + days[0] / md, months[1] + days[1] / md))
                units[name] = want
        vals[name] = v
    unit = units["a"]
    if "offence" in facts:
        rules.window(facts["offence"])
    if facts.get("combine"):
        for name in ("a", "b"):
            if name not in vals:
                raise Refuse("combining needs a second lookup \"b\"")
            if isinstance(vals[name], Refuse):
                raise vals[name]
            if isinstance(vals[name], str) or units[name] != unit:
                raise Refuse("only two numbers of one unit can be combined")
        vals["a"] = _combine(facts["combine"], vals["a"], vals["b"], facts, rules)

    if "compute" not in query and isinstance(vals["a"], Refuse):
        if any(facts.get(k) for k in ("reduce", "aggravate", "round", "combine")):
            raise vals["a"]
        out.update(status="value", value=f"{show_span(vals['a.mo'])};{show_span(vals['a.day'])}", unit="개월;일")
        return
    x = evaluate(query.get("compute", "a"), vals, rules.number_rule)

    raised = bool(facts.get("combine"))
    ground = facts.get("ground")
    if isinstance(x, str) and any(facts.get(k) for k in ("reduce", "aggravate", "round")):
        raise Refuse("a general rule on an amount cannot apply to words")
    reduce = bool(facts.get("reduce"))
    if reduce and facts.get("arrears"):
        if not any(r["params"].get("what") == "no reduction" for r in rules.of("exclusion")):
            raise Refuse("whether arrears block the reduction is not read")
        rules.applied.append("exclusion")
        reduce = False
    if reduce:
        rules.check_read("reduction")
        f = rules.fraction("reduction", rules.of("reduction"), ground)
        x = (x[0] * (1 - f), x[1])
    if facts.get("aggravate"):
        rules.check_read("aggravation")
        more = [r for r in rules.of("aggravation") if r["params"].get("object") != "heaviest standard"]
        f = rules.fraction("aggravation", more, ground)
        x, raised = (x[0], x[1] * (1 + f)), True
    if not isinstance(x, str):
        x = _cap(x, unit, raised, facts, rules)
    if facts.get("round"):
        rules.check_read("rounding")
        step = rules.one("rounding", [r for r in rules.of("rounding") if r["params"].get("mode") == "down"],
                         lambda r: _amount(r["params"].get("below", ""), unit, rules))
        if not step:
            raise Refuse("the unit of the rounding rule cannot be read")
        x = ((x[0] // step) * step, (x[1] // step) * step)
    spread = not isinstance(x, str) and x[0] != x[1]
    out.update(status="range" if spread else "value", value=_words(x), unit=unit,
               review_candidate=spread or bool(rules.applied))
