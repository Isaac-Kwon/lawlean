# SPDX-License-Identifier: Apache-2.0
"""The two forms of a general rule that stand in a list under their sentence (`rules_forms`). No model is called.

`by_ground`: the amount of the table is raised or lowered by the share or amount of the case the query names. The words
of one case in `facts.holds` name it; with a reduction or a raise asked and no case named, the answer is conditional on
the case. Cases are never added up unless the sentence says how. `previous_imposed` needs `facts.previous_imposed`.

`application_order`: the steps named in `facts.holds` are applied to the amount one after the other, each to the result
of the one before, not as shares added to one another. A step whose rule is not read refuses.

The amount itself is what the calculator answers for the same query without these facts; everything else about the query
is decided there."""
from __future__ import annotations

import math
import re
from fractions import Fraction

from .calc import Refuse, number, show, sq

FLAGS = {"lower": "reduce", "raise": "aggravate"}
RE_ARREARS = re.compile(r"체납")
RE_FIRST = re.compile(r"처음")
RE_SELF_PAID = re.compile(r"자진하여 ?납부")
RE_ARTICLE = re.compile(r"제(\d+)조(?:의\d+)?")
RE_TERM = re.compile(r"(\d+) ?(년|개월)")


def forms(rule_record: dict | None, kind: str) -> list[dict]:
    return [r for r in (rule_record or {}).get("rules", []) if r["kind"] == kind]


def _fits(word: str, grounds: list) -> bool:
    w = sq(word)
    return len(w) >= 4 and any(w in sq(g) for g in grounds)


def _asked(facts: dict, direction: str) -> bool:
    return facts.get(FLAGS[direction]) in (True, "unknown")


def _named(facts: dict, cases: list) -> tuple[list, list]:
    """(cases the query names, the words that name them). Words that fit several cases name none."""
    named, words = [], []
    for h in facts.get("holds") or []:
        hit = [c for c in cases if _fits(h, c["ground"])]
        if len(hit) > 1:
            asked = [c for c in hit if _asked(facts, c["direction"])]
            hit = asked if len(asked) == 1 else hit
        if len(hit) > 1:
            raise Refuse(f"the words \"{h}\" fit {len(hit)} cases of the list: name one by words of its own")
        if hit:
            words.append(h)
            if hit[0] not in named:
                named.append(hit[0])
    return named, words


def _without(query: dict, names: tuple, words: list) -> dict:
    facts = {k: v for k, v in (query.get("facts") or {}).items() if k not in names}
    if "holds" in facts:
        facts["holds"] = [h for h in facts["holds"] if h not in words]
        if not facts["holds"]:
            del facts["holds"]
    out = {**query, "facts": facts}
    if not facts:
        del out["facts"]
    return out


def _ends(got: dict) -> tuple:
    if got["status"] not in ("value", "range") or got.get("disposition") or not isinstance(got.get("value"), str):
        why = got.get("reason") or f"the amount itself is not one value ({got['status']})"
        raise Refuse(f"{why}; nothing is raised or lowered before the amount is fixed")
    try:
        ends = [number(x) for x in got["value"].split("..")]
    except (ValueError, ZeroDivisionError):
        raise Refuse(f"\"{got['value']}\" is no amount that a share can be taken of") from None
    return ends[0], ends[-1]


def _span(lo: Fraction, hi: Fraction) -> str:
    return show(lo) if lo == hi else f"{show(lo)}..{show(hi)}"


def _answer(base: dict, lo: Fraction, hi: Fraction, doubts: list, applied: list) -> dict:
    return {**base, "status": "value" if lo == hi else "range", "value": _span(lo, hi), "review_candidate": True,
            "doubts": list(dict.fromkeys([*(base.get("doubts") or []), *doubts])),
            "applied": [*(base.get("applied") or []), *applied]}


def _conditional(base: dict, outcomes: list, doubts: list, applied: list) -> dict:
    """outcomes [(condition, lo, hi)]."""
    cases = [{"assume": [{"id": f"g{n}", "condition": words, "source": "a case of the list of the general rules",
                          "holds": True}], "value": _span(lo, hi), "unit": base.get("unit"), "disposition": None,
              "open_above": False, "otherwise": None, "open_below": False}
             for n, (words, lo, hi) in enumerate(outcomes, 1)]
    out = _answer(base, Fraction(0), Fraction(0), doubts, applied)
    return {**out, "status": "conditional", "value": None, "unit": None, "cases": cases}


def _ceiling(base: dict, facts: dict, rule_record: dict, path: list) -> tuple[Fraction | None, str]:
    """(the most a raised value may come to, a doubt). Refuses where the text names a ceiling that is not known."""
    unit = base.get("unit")
    caps = [r for r in forms(rule_record, "cap") if (r.get("path") or [])[:len(path) - 1] == path[:-1]]
    if unit == "원":
        if "ceiling" in facts:
            return number(facts["ceiling"]), ""
        found = {number(x["value"]) for x in [*(base.get("ceilings") or []), *(base.get("checked_ceilings") or [])]
                 if x.get("unit") == "원" and x.get("value")}
        if len(found) == 1:
            return found.pop(), ""
        if any("상한" in r.get("source", "") for r in caps):
            raise Refuse("needs_ceiling: the raised amount may not pass the ceiling of the Act, and it is not looked "
                         "up: give it in facts.ceiling")
        return None, "no statutory ceiling was looked up for the raised amount"
    terms = {number(m[1]) * (12 if m[2] == "년" else 1) for r in caps
             if (m := RE_TERM.search(str(r["params"].get("value") or "")))}
    if unit == "개월" and len(terms) == 1:
        return terms.pop(), ""
    raise Refuse(f"the raised value in {unit} has no ceiling that can be told")


def by_ground(query: dict, rule_record: dict | None, run) -> dict | None:
    """The answer where the query asks about a reduction or raise chosen by ground, else None."""
    recs = forms(rule_record, "by_ground")
    facts = query.get("facts") or {}
    if not recs or "compute" in query:
        return None
    cases = [c for r in recs for c in r["params"]["cases"]]
    named, words = _named(facts, cases)
    wanted = {c["direction"] for c in named} | {d for d in FLAGS if _asked(facts, d)
                                                and any(c["direction"] == d for c in cases)}
    if not wanted:
        return None
    hit = [r for r in recs if any(c["direction"] in wanted for c in r["params"]["cases"])]
    if len(hit) != 1:
        raise Refuse("two lists of grounds apply and how they come together is not stated")
    rec, p = hit[0], hit[0]["params"]
    source = rec.get("source", "")
    if other := next((d for d in FLAGS if d not in wanted and _asked(facts, d)), None):
        raise Refuse(f"the list of grounds does not cover \"{FLAGS[other]}\", and how the two come together is not "
                     "stated")
    paid = [r.get("source", "") for r in rule_record.get("rules", []) if RE_SELF_PAID.search(r.get("source", ""))]
    further = [f"a further reduction for voluntary payment is not part of this list and is not applied: \"{x[:200]}\""
               for x in dict.fromkeys(paid)]
    if p.get("incomplete"):
        raise Refuse(f"the list of grounds is not complete ({'; '.join(p['incomplete'])}): \"{source[:160]}\""
                     + (f"; {further[0]}" if further else ""))
    if facts.get("combine"):
        raise Refuse("a list of grounds and several violations in one query are not worked out")
    conditions = [c["text"] for c in rec.get("conditions") or [] if RE_FIRST.search(c.get("text", ""))]
    used: list = []
    first_denied = False
    if conditions:
        held = [h for h in facts.get("holds") or [] if RE_FIRST.search(h)]
        count = (facts.get("offence") or {}).get("count")
        if any(RE_FIRST.search(h) for h in facts.get("not_holds") or []) or isinstance(count, int) and count > 1:
            first_denied = True
        elif not held and count != 1:
            raise Refuse(f"the list applies only where \"{conditions[0]}\": say whether it is so (facts.holds, "
                         "facts.not_holds)")
        used += held
    arrears_said = [x for x in p.get("exceptions") or [] if RE_ARREARS.search(x)]
    previous = facts.get("previous_imposed")
    base = run(_without(query, ("reduce", "aggravate", "previous_imposed",
                                *(("arrears",) if arrears_said else ())), [*words, *used]))
    lo, hi = _ends(base)
    applied = [{"kind": "by_ground", "origin": "pattern", "source": source}]
    arrears_bar = "lower" in wanted and bool(arrears_said)
    if first_denied:
        return _answer(base, lo, hi, [f"not lowered: the list applies only where \"{conditions[0]}\""], [])
    if arrears_bar and facts.get("arrears") is True:
        return _answer(base, lo, hi, [f"not lowered: \"{arrears_said[0]}\""], [])

    listed = [c for c in p["cases"] if c["direction"] in wanted
              and not any(_fits(h, c["ground"]) for h in facts.get("not_holds") or [])]
    chosen = [c for c in named if c in p["cases"]]
    marks = {c["mark"] for c in chosen}
    left = [c for c in chosen if not marks & set(c.get("excluded_marks") or [])]

    def span(c: dict) -> tuple:
        def add(x: Fraction) -> Fraction:
            if c["base"] == "none":
                if base.get("unit") != "원":
                    raise Refuse("the case states an amount of money and the value asked is not one")
                m = re.fullmatch(r"([\d,]+)(억|천|백)?(만)? ?원", c["amount"])
                if not m:
                    raise Refuse(f"the amount \"{c['amount']}\" of the case is not read")
                unit = {"억": 10 ** 8, "천": 1000, "백": 100, None: 1}[m[2]] * (10 ** 4 if m[3] else 1)
                return Fraction(int(m[1].replace(",", "")) * unit)
            if c["base"] == "previous_imposed":
                if previous is None:
                    raise Refuse(f"the case \"{c['ground'][-1][:80]}\" is a share of the amount imposed before "
                                 f"({c['base_words']}): give it in facts.previous_imposed")
                return number(c["share"]) * number(previous)
            return number(c["share"]) * x
        if c["direction"] == "lower":
            return max(Fraction(0), lo - add(lo)), hi
        up = hi + add(hi)
        top, note = _ceiling(base, facts, rule_record, rec["path"])
        if note:
            further.append(note)
        return lo, up if top is None else max(hi, min(up, top))

    exception = ""
    if arrears_bar and "arrears" not in facts:
        exception = f"the person is not in arrears of a fine (\"{arrears_said[0]}\")"
    combine = p.get("combine") or {}
    if len(left) > 1 and len({c["direction"] for c in left}) == 1 and combine.get("how") == "summed":
        if any(c["base"] != "table_amount" for c in left):
            raise Refuse("the cases named are not all shares of the amount of the table: their sum is not stated")
        total = sum(number(c["share"]) for c in left)
        total = min(total, number(combine["at_most"])) if combine.get("at_most") else total
        left = [{**left[0], "share": show(total)}]
    if len(left) == 1:
        a, b = span(left[0])
        if not exception:
            return _answer(base, a, b, further, applied)
        return _conditional(base, [(exception, a, b), ("the person is in arrears of a fine", lo, hi)], further, applied)
    if len(left) > 1:
        outcomes = [(f"only the case \"{c['ground'][-1][:120]}\" is applied", *span(c)) for c in left]
        return _conditional(base, outcomes, [*further, "the sentence does not say how several grounds come together: "
                                             "they are not added up, each is given alone"], applied)
    if not listed:
        raise Refuse("every case of the list is denied by the query")
    outcomes = [(f"the case \"{c['ground'][-1][:120]}\" applies" + (f" and {exception}" if exception else ""),
                 *span(c)) for c in listed]
    return _conditional(base, outcomes, [*further, "no case of the list is named by the query; several are not added "
                                         "up"], applied)


def _step_rules(rule_record: dict, rec: dict, step: dict) -> list[dict]:
    top = (rec.get("path") or ["1."])[0]
    return [r for r in rule_record.get("rules", []) if (r.get("path") or [])[:2] == [top, f"{step['item']}."]
            and r["kind"] in ("reduction", "aggravation")]


def application_order(query: dict, rule_record: dict | None, run) -> dict | None:
    """The answer where the query names steps of a stated order of raises and reductions, else None."""
    recs = forms(rule_record, "application_order")
    if not recs:
        return None
    facts = query.get("facts") or {}
    rec, p = recs[0], recs[0]["params"]
    named, words = [], []
    for h in facts.get("holds") or []:
        hit = [s for s in p["steps"] if sq(h) and (sq(h) == sq(s["by"]).removesuffix("등") or any(
            _fits(h, [c["text"] for c in r.get("conditions") or []]) for r in _step_rules(rule_record, rec, s)))]
        if len(hit) > 1:
            raise Refuse(f"the words \"{h}\" fit {len(hit)} steps of the order")
        if hit:
            words.append(h)
            if hit[0] not in named:
                named.append(hit[0])
    if not named:
        if any(_asked(facts, d) for d in FLAGS):
            raise Refuse("the annex applies its raises and reductions in a stated order: name the step in facts.holds ("
                         + ", ".join(s["by"] for s in p["steps"]) + ")")
        return None
    if facts.get("combine"):
        raise Refuse("steps of the order together with several violations are not worked out")
    if p.get("incomplete"):
        raise Refuse(f"the order is not read in full: {'; '.join(p['incomplete'])}")
    plan = []
    for step in p["steps"]:
        if step not in named:
            continue
        rules = _step_rules(rule_record, rec, step)
        if len(rules) != 1 or rules[0].get("unparsed") or not rules[0]["params"].get("fraction") \
                or rules[0].get("modality") != "must":
            raise Refuse(f"the step \"{step['by']}\" ({step['item']}목) has no share that is read: it is not applied")
        plan.append((step, rules[0]))
    base = run(_without(query, ("reduce", "aggravate"), words))
    lo, hi = _ends(base)
    row = " ".join(str(x) for x in query.get("row") or [])
    row += " " + " ".join(str(x) for labels in base.get("labels") or [] for x in labels)
    a, b, added = lo, hi, Fraction(0)
    for step, r in plan:
        said = " ".join(c["text"] for c in r.get("conditions") or [])
        cited, under = set(RE_ARTICLE.findall(said)), set(RE_ARTICLE.findall(row))
        if cited and not cited & under:
            raise Refuse(f"the step \"{step['by']}\" is for offences under 제{'·'.join(sorted(cited))}조, and the row "
                         "asked for is not shown to be one")
        share = number(r["params"]["fraction"]) * (1 if step["direction"] == "raise" else -1)
        a, b, added = a * (1 + share), b * (1 + share), added + share
    doubts = []
    if len(plan) > 1:
        doubts.append("the steps are applied one after the other in the stated order; each sentence names its share of "
                      "the amount of the table, and as added shares the result would be "
                      f"{_span(lo * (1 + added), hi * (1 + added))}")
    if base.get("unit") == "원" and any(x % 10 for x in (a, b)):
        a, b = Fraction(math.floor(a / 10) * 10), Fraction(math.floor(b / 10) * 10)
        doubts.append("an amount under 10원 is dropped")
    doubts.append("the ceiling of the statutory fine on the result is not compared")
    return _answer(base, a, b, doubts, [{"kind": "application_order", "origin": "pattern",
                                         "source": rec.get("source", "")},
                                        *({"kind": r["kind"], "origin": r.get("origin", "pattern"),
                                           "source": r.get("source", "")} for _, r in plan)])
