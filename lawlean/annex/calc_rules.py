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
    ceiling            the statute's maximum, in the unit of the answer; it wins over a looked-up one, and a
                       difference is reported in `ceilings`
    round              true: cut as the rounding rule says
    unsupported        words: the case needs a rule this calculator does not apply, so it is refused
    holds, not_holds   conditions or exceptions that are true / false in the case: the whole phrase, the id the
                       answer prints, or words that fit only one condition of the annex (words that fit more refuse)
    disposition        the kind of suspension asked about ("업무정지"), where a rule is only for one kind

A record with `unparsed` words is never applied. A record with `conditions`, `unless`, a `scope` of several
violations, `applies_to` or `sets_aside` (a sentence that begins "…에도 불구하고") applies only when they are met.
Where the only obstacle is a condition the query neither states nor answers, the answer is `conditional`: `cases`
holds the answer under each outcome (at most 4, else refused) and none is a default; if all agree, the value is given
and the conditions are listed in `not_material`. A ceiling or floor that would not change the answer is listed in
`open_caps`. A statutory ceiling is taken from `facts.ceiling`, else from the annex_ceilings rows of the annex
(lawlean/annex/ceilings.py; of several maxima only the one the looked-up row's legal basis picks); without either the
query is refused and the article is named in `needs_ceiling`. Each ceiling used is listed in `ceilings`. Every applied
record is named in `applied` with its sentence and origin (pattern / model).

A rule that is needed and was not read, or a sentence on the same subject that was only partly read, refuses the
query and is named. Where discretion is involved the answer is a review candidate, never a decision.
"""
from __future__ import annotations

import hashlib
import re
from fractions import Fraction

from . import ceilings as statute
from . import values
from .calc import Refuse, evaluate, number, resolve, show, show_span, sq

# words by which a sentence not fully read may be about a rule
TOPICS = {"reduction": r"감경|줄[이여일]", "aggravation": r"가중|늘[리려릴]", "cap": r"상한|넘을 수 없|초과할 수 없|넘지 못",
          "heaviest": r"무거운|둘 이상", "sum_of_several": r"합산|둘 이상", "repeat_window": r"최근\s?\S{0,4}년",
          "rounding": r"끝수|버린|버리|절사", "unit_conversion": r"1개월.{0,10}30일",
          "floor": r"하한|미만으로 (?:할|줄|감경|낮)|낮출 수 없|이상으로 (?:한다|하여야|부과)"}
MOST_CASES = 4


# conditions that only restate what the query states; each is matched against the whole condition
_END = r"(?:\s*(?:경우|때)(?:에는|에도|에)?)"
RE_ANNOUNCED = re.compile(r"(?:위반행위(?:자)?(?:가|의 행위가)? )?다음(?: 각 [목호])?의 어느 하나에 해당(?:하는|되는)" + _END)
RE_SEVERAL = re.compile(r"(?:위반행위가 )?둘 이상(?:인|일)" + _END + r"|(?:위반행위가 둘 이상인 경우로서 )?"
                        r"그에 해당하는 각각의 처분 ?기준이 다른" + _END)
RE_ALL_OF = re.compile(r"(?:위반행위가 둘 이상인 경우로서 )?(?:둘 이상의 )?(?:각각의 )?처분 ?기준이 모두 (\S+?정지)(?:인|일)" + _END)
RE_RAISING = re.compile(r"(?:(?:과태료|과징금|처분)[을를]? )?(?:늘리는|늘려 (?:부과|처분)하는|가중(?:하여 (?:부과|처분))?하는)" + _END)
RE_ARREARS = re.compile(r"(?:과태료를 )?(?:체납|미납)하고 있는 (?:위반행위자|" + _END.strip() + r")")
RE_SAME = re.compile(r"같은 (?:유형의 )?위반행위로 [^,]{0,20}?(?:처분|부과)[^,]{0,8}?받은" + _END)
RE_FRACTIONAL = re.compile(r"[^,]*소수점 이하(?:로|가) (?:산출|계산)(?:되는|된)" + _END)
# a list of what the authority weighs: it is what `reduce` / `aggravate` states, not a condition of its own
RE_WEIGHED = re.compile(r"(?P<what>.*?)(?:을|를)? ?(?:모두 |종합적으로 )?고려(?:하여|해서)(?P<rest>.*)")
RE_WEIGHED_REST = re.compile(r"(?: ?[^,]{0,30}?(?:줄일|감경할|늘릴|가중할) ?필요가 있다고 ?인정(?:되|하)는" + _END + r")?")
_WEIGHED_WORDS = re.compile(r"[가-힣 ]{0,20}(?:권자|장관|교육감|기관|청장|지사|시장)[은는] |그 밖에|해당하는|해당|위반 ?행위|"
                            r"위반 ?상태|위반 ?사항|위반|동기|내용|정도|결과|횟수|기간|다음|아래|각 호|어느 하나|사유|사항|"
                            r"등|및|과|와|의|에|그|[ ㆍ·,]")
# the disposition a replacement replaces, as its condition words it
RE_IS_DISPOSITION = re.compile(r"(?:(?:이 경우 )?(?:그 )?(?:행정)?(?:처분이 )?)?(?P<from>[가-힣 ]*?(?:취소|말소|폐쇄))(?:처분)?"
                               r"(?: ?\([^()]*\))?(?:인|일|의)" + _END)
# a sentence that speaks of raising: its ceiling binds only a raised value
RE_RAISE_WORDS = re.compile(r"(?:늘리|늘려|가중)\S*(?: (?:부과|처분)하\S*)? (?:경우|때)")


class Branch(Exception):
    """A condition the answer depends on and the query leaves open: (key, text, source)."""


class NeedsCeiling(Refuse):
    def __init__(self, ref: str, why: str = "") -> None:
        super().__init__(f"the cap of {ref} is needed and the annex does not state its amount (give facts.ceiling)"
                         + (f"; not looked up: {why}" if why else ""))
        self.ref = ref


def key_of(text: str) -> str:
    return sq(text).rstrip(".,")


def id_of(key: str) -> str:
    return "c" + hashlib.sha1(key.encode("utf-8")).hexdigest()[:8]


def weighed(text: str) -> bool:
    m = RE_WEIGHED.fullmatch(text)
    return bool(m) and not _WEIGHED_WORDS.sub("", m["what"]) and bool(RE_WEIGHED_REST.fullmatch(m["rest"]))


class Rules:
    """The annex_rules record of one annex (None: there is none, or no annex_rules run was given)."""

    def __init__(self, record: dict | None, given: bool, facts: dict | None = None,
                 assume: dict | None = None, ceilings: dict | None = None) -> None:
        self.record, self.given, self.facts = record, given, facts if isinstance(facts, dict) else {}
        self.applied: list[dict] = []
        self.money = False          # the answer is an amount of money
        self.actions: list = []     # per lookup, the kinds of suspension its cells state
        self.open_caps: list[dict] = []     # ceilings and floors left undecided because they change nothing
        self.assume = assume or {}          # {key: bool}: the outcome being computed
        self.words = ""                     # the looked-up words, when the answer is a disposition
        self.ceilings = ceilings            # {(ref, kind): annex_ceilings row} of the annex; None: not given
        self.basis: list | None = []        # the legal-basis texts of the looked-up rows; None: one shows none
        self.used_ceilings: list[dict] = []
        self.doubts: list[str] = []         # of the ceilings used
        self.ruled_out: list[dict] = []     # rules dropped because a condition of theirs is false

    def looked_up(self, ref: str, unit: str) -> tuple:
        """(maximum in `unit` or None, the annex_ceilings row, its candidate, why there is none)."""
        if self.ceilings is None:
            return None, None, None, ""
        period = unit in ("개월", "일")
        if not period and unit != "원":
            return None, None, None, f"no ceiling is compared with a value in {unit}"
        rows = [r for (x, kind), r in self.ceilings.items() if x == ref and (kind == statute.PERIOD) == period]
        if len(rows) != 1:
            return None, None, None, "no ceiling row of this kind" if not rows else "maxima of two kinds of penalty"
        row = rows[0]
        if row["status"] == "refused":
            return None, row, None, row["reason"]
        for (x, kind), other in self.ceilings.items():
            if x != ref and (kind == statute.PERIOD) == period and other["status"] != "refused" \
                    and statute.maxima_of(other) != statute.maxima_of(row):
                return None, row, None, f"the annex also names {x}, with other maxima; which one binds the row is not read"
        if row["status"] == "per_provision":
            uids: list[str] = []
            for text in self.basis or []:
                got = row.get("basis", {}).get(statute.text_key(text))
                if not got:
                    uids = []
                    break
                uids += got
            found = statute.choose(row, uids) if self.basis else None
            if found is None:
                listed = ", ".join(f"{c['provision']} {_stated(c)}" for c in row["candidates"][:8])
                return None, row, None, f"several maxima and the row's legal basis does not pick one: {listed}"
        else:
            found = row["candidates"][0]
        if found.get("formula"):
            return None, row, found, f"the maximum is relative ({_stated(found)}), not an amount"
        if not period:
            return Fraction(found["value"]), row, found, ""
        got = _amount(found["value"] + found["unit"], unit, self)
        return got, row, found, "" if got is not None else f"a period in {found['unit']} is not one in {unit}"

    def note_ceiling(self, ref: str, unit: str, given: Fraction | None, got: tuple) -> None:
        looked, row, found, _ = got
        top = given if given is not None else looked
        entry = {"ref": ref, "value": show(top), "unit": unit, "source": "facts" if given is not None else "looked_up",
                 "looked_up": None if looked is None else show(looked),
                 "differs": given is not None and looked is not None and given != looked,
                 "uid": found["uid"] if found else None, "sentence": found["sentence"] if found else None}
        if entry not in self.used_ceilings:
            self.used_ceilings.append(entry)
        if given is None:
            self.doubts += [d for d in row["doubts"] if d not in self.doubts]

    def unread(self) -> list[str]:
        return [s["text"] for s in (self.record or {}).get("segments", []) if s["status"] in ("partial", "none")]

    def check_read(self, kind: str) -> None:
        for text in self.unread():
            if re.search(TOPICS[kind], text):
                raise Refuse(f"the {kind} rule is only partly read: \"{text[:120]}\"")

    def of(self, kind: str) -> list[dict]:
        return [r for r in (self.record or {}).get("rules", []) if r["kind"] == kind]

    def use(self, r: dict) -> None:
        got = {"kind": r["kind"], "origin": r.get("origin", "pattern"), "source": r.get("source", "")}
        if got not in self.applied:
            self.applied.append(got)

    def _disposition(self, kind: str) -> bool | None:
        if not self.facts.get("combine") or self.money:
            return False
        said = self.facts.get("disposition")
        if said:
            return kind in ([said] if isinstance(said, str) else said)
        if len(self.actions) > 1 and all(len(a) == 1 and a[0] for a in self.actions):     # what the cells say
            return all(a[0] == kind for a in self.actions)
        return None

    def _texts(self) -> tuple[set, set]:
        """(keys of every condition and exception of the annex, keys of the sentences that set something aside)."""
        every = (self.record or {}).get("rules", [])
        clauses = {key_of(c["text"]) for r in every for k in ("conditions", "unless") for c in r.get(k) or []
                   if c.get("text") and c.get("of") != "deleted"}
        return clauses, {key_of(r.get("source", "")) for r in every if r.get("sets_aside")}

    def _named(self, name: str, key: str) -> bool:
        """Does a word of `holds` / `not_holds` name the condition with this key?"""
        flat = key_of(name)
        if len(flat) < 2:
            return False
        if flat == key or name == id_of(key):
            return True
        clauses, asides = self._texts()
        if flat in clauses or flat in asides or flat not in key:
            return False
        fits = {k for k in clauses if flat in k}
        fits |= {k for k in asides if flat in k and not any(x in k for x in fits)}
        if len(fits) > 1:
            raise Refuse(f"\"{name}\" fits {len(fits)} conditions of the annex; give the whole phrase or the id")
        return True

    def said(self, text: str) -> bool | None:
        """What the query (or the outcome being computed) says about a condition."""
        key = key_of(text)
        yes = any(self._named(w, key) for w in self.facts.get("holds", []))
        no = any(self._named(w, key) for w in self.facts.get("not_holds", []))
        return None if yes == no else yes

    def judge(self, cond: str, r: dict, listed: bool = False, exception: bool = False) -> bool | None:
        """Is the condition true in the case? None: it is open."""
        f, text = self.facts, " ".join(cond.split()).rstrip(" .,")
        got = self.said(text)
        if got is None:
            got = self._restated(text, r, listed, exception)
        return self.assume.get(key_of(text)) if got is None else got

    def _restated(self, text: str, r: dict, listed: bool, exception: bool) -> bool | None:
        f = self.facts
        flag = None if exception else {"reduction": "reduce", "aggravation": "aggravate"}.get(r["kind"])
        if flag and f.get(flag) and (listed or RE_ANNOUNCED.fullmatch(text) or weighed(text)):
            return True                                    # the query says a ground of this rule holds
        if r["kind"] == "replacement" and self.words and (m := RE_IS_DISPOSITION.fullmatch(text)):
            word, named = sq(self.words), sq(m["from"])
            if word.endswith(named):
                return True
            return None if named.endswith(word) else False     # "영업등록 취소" for a cell "등록취소": open
        if RE_SEVERAL.fullmatch(text):
            return bool(f.get("combine"))
        if m := RE_ALL_OF.fullmatch(text):
            return self._disposition(m[1])
        if RE_RAISING.fullmatch(text):
            return bool(f.get("aggravate") or f.get("combine"))
        if RE_ARREARS.fullmatch(text) and "arrears" in f:
            return bool(f["arrears"])
        if RE_SAME.fullmatch(text) and "offence" in f:
            return True
        if RE_FRACTIONAL.fullmatch(text) and f.get("round"):
            return True
        return None

    def clauses(self, r: dict, key: str) -> list[dict]:
        """The conditions or exceptions of a record. A model may state a clause on only one of the rules it reads
        from a sentence, so a model record without one takes those of the other rules of that sentence."""
        if r.get(key) or r.get("origin") != "model":
            return r.get(key) or []
        return [c for x in (self.record or {}).get("rules", [])
                if x.get("origin") == "model" and x.get("source") == r.get("source") for c in x.get(key) or []]

    def _ruled_out(self, r: dict) -> None:
        got = {"kind": r["kind"], "source": r.get("source", "")}
        if got not in self.ruled_out:
            self.ruled_out.append(got)

    def state(self, r: dict, seen: frozenset = frozenset()) -> list[tuple] | None:
        """None: the record is not about this case. Else its open conditions and exceptions, as (key, words, source)."""
        open_: list[tuple] = []
        source = r.get("source", "")
        at = r.get("applies_to")
        if at is not None:
            every = (self.record or {}).get("rules", [])
            if not 0 <= at < len(every):
                raise Refuse(f"the rule that \"{r.get('source', '')[:120]}\" qualifies is not on record")
            target = every[at]
            need = {"reduction": ("reduce",), "aggravation": ("aggravate", "combine"), "heaviest": ("combine",),
                    "sum_of_several": ("combine",)}.get(target["kind"])
            if need and not any(self.facts.get(k) for k in need):
                return None
            if at not in seen and self.state(target, seen | {at}) is None:
                return None
        if r.get("sets_aside"):
            got = self.said(source)
            if got is None:
                got = self.assume.get(key_of(source))
            if got is False:
                self._ruled_out(r)
                return None
            if got is None:
                open_.append((key_of(source), f"the case of the rule that sets aside {r['sets_aside']}", source))
        scope = r.get("scope") or ""
        if scope.startswith("several violations"):
            every_one = scope.removeprefix("several violations").removeprefix(" all ").strip()
            got = self._disposition(every_one) if every_one else bool(self.facts.get("combine"))
            if got is None:
                words = f"all of the violations are {every_one}"
                got = self.said(words)
                if got is None:
                    got = self.assume.get(key_of(words))
                if got is None:
                    open_.append((key_of(words), words, source))
            if got is False:
                return None
        for c in self.clauses(r, "conditions"):
            if c.get("of") == "deleted" or not c.get("text"):
                continue
            got = self.judge(c["text"], r, c.get("of") == "listed")
            if got is False:
                self._ruled_out(r)
                return None
            if got is None:
                open_.append((key_of(c["text"]), c["text"], source))
        for c in self.clauses(r, "unless"):
            if c.get("of") == "deleted" or not c.get("text"):
                continue
            got = self.judge(c["text"], r, exception=True)
            if got:
                self._ruled_out(r)
                return None
            if got is None:
                open_.append((key_of(c["text"]), c["text"], source))
        return open_

    @staticmethod
    def partial(r: dict) -> Refuse:
        return Refuse(f"the {r['kind']} rule is only partly read ({r['unparsed'][:60]}): "
                      f"\"{r.get('source', '')[:120]}\"")

    @staticmethod
    def undecided(r: dict, open_: list[tuple]) -> Branch:
        return Branch(*open_[0])

    def usable(self, kind: str, fits=None) -> list[dict]:
        """The records of a kind that apply to the case. One that may apply and cannot be decided refuses."""
        out = []
        for r in self.of(kind):
            open_ = self.state(r)
            if open_ is None:
                continue
            if r.get("unparsed"):
                raise self.partial(r)
            if fits and not fits(r):
                continue
            if open_:
                raise self.undecided(r, open_)
            out.append(r)
        return out

    def excluded(self, words: str) -> list[dict]:
        """The exclusions about `words` (reducing or raising) that apply to the case."""
        def about(r):
            return r["params"].get("what") == "no reduction" and "감경" in words or \
                bool(re.search(words, r.get("quote") or r.get("source", "")))
        out = []
        for r in filter(about, self.of("exclusion")):
            open_ = self.state(r)
            if open_ is None:
                continue
            if r.get("unparsed"):
                raise self.partial(r)
            if open_:
                raise self.undecided(r, open_)
            out.append(r)
        return out

    def missing(self, kind: str) -> Refuse:
        why = ("no annex_rules run is given" if not self.given else
               "the annex has no general rules on record" if self.record is None else
               "no rule of the annex for this case was read from its general rules")
        return Refuse(f"the {kind} rule is needed and {why}")

    def one(self, kind: str, rules: list, value):
        """The single value that the matching rules state."""
        if not rules:
            raise self.missing(kind)
        got = {value(r) for r in rules}
        if len(got) > 1:
            raise Refuse(f"the {kind} rules of the annex disagree; say which ground holds")
        for r in rules:
            self.use(r)
        return got.pop()

    def month_days(self) -> Fraction:
        self.check_read("unit_conversion")
        return self.one("unit_conversion", self.usable("unit_conversion", lambda r: r["params"].get("month_days")),
                        lambda r: number(r["params"]["month_days"]))

    def number_rule(self, name: str) -> Fraction:
        return self.month_days()

    def fraction(self, kind: str, rules: list, ground: str | None) -> Fraction:
        if ground:
            rules = [r for r in rules if ground in r.get("source", "") + str(r.get("conditions"))]
        return self.one(kind, rules, lambda r: number(r["params"]["fraction"]))


def _replaced_from(r: dict) -> str:
    if r["params"].get("from"):
        return r["params"]["from"]
    for c in r.get("conditions") or []:
        if m := RE_IS_DISPOSITION.fullmatch(" ".join(c.get("text", "").split()).rstrip(" .,")):
            return m["from"]
    return ""


def _replace(word: str, rules: Rules) -> tuple | None:
    """What a reduction puts in the place of a disposition: ((lower, upper) or words, unit, the new disposition).
    None: a replacement of this disposition is on record and its conditions or exceptions rule it out."""
    rules.words = word
    rules.check_read("reduction")
    fit, dropped = [], False
    for r in rules.of("replacement"):
        was = _replaced_from(r)
        if was and not (sq(word).endswith(sq(was)) or sq(was).endswith(sq(word))):
            continue
        open_ = rules.state(r)
        if open_ is None:
            dropped = dropped or bool(was)
            continue
        if r.get("unparsed"):
            raise rules.partial(r)
        if not was:
            continue
        if open_:
            raise rules.undecided(r, open_)
        fit.append(r)
    if not fit:
        if dropped:
            return None
        raise Refuse("a general rule on an amount cannot apply to words")
    got = set()
    for r in fit:
        p = r["params"]
        ends = [p["min"], p["max"]] if p.get("min") and p.get("max") else [p["value"]] if p.get("value") else []
        if p.get("mode") == "at_least":
            raise Refuse(f"the replacement states no upper bound: \"{r.get('source', '')[:120]}\"")
        if not ends:
            got.add((p.get("to", ""), None, p.get("to", "")))
            continue
        atoms = [values.atom(x) for x in ends]
        unit = "일" if all(a and a.get("unit") == "일" for a in atoms) else "개월"
        span = [_amount(x, unit, rules) for x in ends]
        if None in span or not p.get("to"):
            raise Refuse(f"the replacement cannot be read: \"{r.get('source', '')[:120]}\"")
        low = Fraction(0) if p.get("mode") == "up_to" else span[0]
        got.add(((low, span[-1]), unit, p["to"]))
    if len(got) > 1:
        raise Refuse("the replacement rules of the annex disagree; say which ground holds")
    for r in fit:
        rules.use(r)
    return got.pop()


def _floor(x: tuple, unit: str, before: tuple, rules: Rules) -> tuple:
    """The floors of the annex on a reduced value; one that may bind and cannot be read refuses."""
    rules.check_read("floor")
    for r in rules.of("floor"):
        open_ = rules.state(r)
        if open_ is None:
            continue
        value = r["params"].get("value", "")
        if not _limit_kind(value):
            raise rules.partial({**r, "unparsed": r.get("unparsed") or "no usable floor"})
        low = _amount(value, unit, rules)
        if low is None:
            continue                                  # a floor of another kind of quantity
        if r.get("unparsed"):
            raise rules.partial(r)
        if x[0] >= low:
            if open_:
                rules.open_caps.append(_left_open(r, open_))
            continue
        if open_:
            raise rules.undecided(r, open_)
        if low > before[1]:
            raise Refuse(f"the floor is above the amount of the table: \"{r.get('source', '')[:120]}\"")
        rules.use(r)
        x = (max(x[0], low), max(x[1], low))
    return x


def _stated(c: dict) -> str:
    """A candidate maximum of an annex_ceilings row in words."""
    f = c.get("formula")
    return f"{f['factor']} of {f['of'] or 'an amount the sentence names'}" if f else f"{c['value']}{c['unit']}"


def _left_open(r: dict, open_: list) -> dict:
    return {"kind": r["kind"], "origin": r.get("origin", "pattern"), "source": r.get("source", ""),
            "open": [o[1] if isinstance(o, tuple) else o for o in open_]}


def _states_fraction(r: dict) -> bool:
    return r["params"].get("mode") in ("up_to", "add_within") and bool(r["params"].get("fraction"))


def _window(offence: dict, rules: Rules) -> None:
    rules.check_read("repeat_window")
    years = rules.one("repeat_window", rules.usable("repeat_window"), lambda r: number(r["params"]["years"]))
    inside = [p.get("ordinal", 1) for p in offence.get("priors", []) if number(p["years_ago"]) <= years]
    count = max(inside, default=0) + 1
    if count != offence["count"]:
        raise Refuse(f"within {show(years)} years this is offence {count}, the query asks for {offence['count']}")


def _limit_kind(text: str) -> str | None:
    """"money" or "duration" where the words of a ceiling or floor are one."""
    got = values.atom(text) if text else None
    return got["type"] if got and got["type"] in ("money", "duration") else None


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
    """Ceilings of the annex: fixed ones on money always, on periods when the value was raised or combined; a
    statutory ceiling only when raised, and it has to be given. A ceiling with an open condition, or one only partly
    read, refuses where it could change the answer."""
    if raised:
        rules.check_read("cap")
    every = (rules.record or {}).get("rules", [])
    for r in every:
        p, limit = r["params"], r.get("limit")
        if r["kind"] not in ("cap", "aggravation") or r["kind"] == "aggravation" and not (limit and raised):
            continue
        if not limit and p.get("value"):             # a conditional ceiling of a model reading
            limit = {"kind": "fixed", "value": p["value"]}
        if not limit and p.get("ref"):
            limit = {"kind": "statutory_maximum", "ref": p["ref"]}
        if limit and (limit["kind"] == "sum_of_parts" or limit.get("value") == "sum of the separate standards"):
            continue                                 # `_combine` never goes above the separate standards together
        at = r.get("applies_to")
        of_raising = (p.get("object") == "가중" or at is not None and 0 <= at < len(every)
                      and every[at]["kind"] == "aggravation" or bool(RE_RAISE_WORDS.search(r.get("source", ""))))
        if r["kind"] == "cap" and of_raising and not raised:
            continue
        open_ = rules.state(r)
        if open_ is None:
            continue
        fixed = bool(limit) and limit["kind"] == "fixed"
        kind_known = fixed and _limit_kind(limit["value"]) is not None
        top = _amount(limit["value"], unit, rules) if kind_known and (unit == "원" or raised) else None
        on_subject = raised or unit == "원"
        if not limit or fixed and not kind_known:             # no usable limit: never skipped
            if on_subject:
                raise rules.partial({**r, "unparsed": r.get("unparsed") or "no usable limit"})
            continue
        if r.get("unparsed"):
            if raised or unit == "원" and top is not None and x[1] > top:
                raise rules.partial(r)
            if top is not None:
                rules.open_caps.append(_left_open(r, [f"partly read: {r['unparsed']}"]))
            continue
        if fixed:
            if not on_subject:
                continue
            if top is None:                                   # a ceiling on another kind of quantity
                if raised:
                    raise Refuse(f"the cap '{limit['value']}' cannot be read in {unit}")
                continue
        else:
            if not raised:
                continue
            given = number(facts["ceiling"]) if "ceiling" in facts else None
            got = rules.looked_up(limit["ref"], unit)
            top = given if given is not None else got[0]
            if top is None:
                if open_:
                    raise rules.undecided({**r, "kind": "cap"}, open_)
                raise NeedsCeiling(limit["ref"], got[3])
            rules.note_ceiling(limit["ref"], unit, given, got)
        if x[1] <= top:                                       # it changes nothing
            if open_:
                rules.open_caps.append(_left_open(r, open_))
            elif not fixed:
                rules.use(r)
            continue
        if open_:
            raise rules.undecided({**r, "kind": "cap"}, open_)
        rules.use(r)
        x = (min(x[0], top), min(x[1], top))
    return x


def _combine(how: str, a: tuple, b: tuple, facts: dict, rules: Rules) -> tuple:
    if how == "sum":
        rules.check_read("sum_of_several")
        rules.one("sum_of_several", rules.usable("sum_of_several"), lambda r: "sum")
        return a[0] + b[0], a[1] + b[1]
    if how != "heaviest":
        raise Refuse(f"unknown way to combine: {how!r}")
    rules.check_read("heaviest")
    top = (max(a[0], b[0]), max(a[1], b[1]))
    heaviest = rules.usable("heaviest")
    more = rules.usable("aggravation", lambda r: _states_fraction(r) and r["params"].get("object") == "heaviest standard"
                        and r["params"].get("fraction_of", "heaviest standard") == "heaviest standard")
    if not more:
        if not heaviest or facts.get("combine_extra"):
            raise rules.missing("heaviest" if not heaviest else "addition to the heaviest standard")
        for r in heaviest:
            rules.use(r)
        return top
    f = rules.fraction("aggravation", more, None)
    for r in heaviest:
        rules.use(r)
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


def answer(query: dict, record: dict | None, rule_record: dict | None = None, rules_given: bool = False,
           ceilings: dict | None = None) -> dict:
    """The answer to one query; `record` is the annex_tables record of its annex, `rule_record` the annex_rules one,
    `ceilings` the annex_ceilings rows of the annex by (ref, kind)."""
    leaves: list[tuple] = []

    def explore(assume: dict, asked: list) -> None:
        out = {"id": query.get("id"), "annex": query.get("annex"), "status": "refused", "value": None, "unit": None,
               "review_candidate": False, "reason": None, "applied": [], "open_caps": [], "unread_rules": 0,
               "doubts": [], "cases": [], "not_material": [], "needs_ceiling": None, "ruled_out": [], "disposition": None,
               "ceilings": []}
        rules = Rules(rule_record, rules_given)
        try:
            rules = Rules(rule_record, rules_given, query.get("facts"), assume, ceilings)
            out["unread_rules"] = len(rules.unread())
            if record is None:
                raise Refuse("annex not in the tables")
            _answer(query, record, rules, out)
        except Branch as b:
            key, words, source = b.args
            if len(leaves) + sum(c["holds"] for c in asked) + 2 > MOST_CASES or key in assume:
                raise Refuse(f"the answer depends on more conditions than {MOST_CASES} outcomes hold") from None
            for holds in (True, False):
                item = {"id": id_of(key), "condition": words, "source": source, "holds": holds}
                explore({**assume, key: holds}, [*asked, item])
            return
        except Refuse as e:
            out.update(status="refused", value=None, unit=None, reason=str(e),
                       needs_ceiling=getattr(e, "ref", None))
        out["applied"] = sorted(rules.applied, key=lambda r: (r["kind"], r["source"]))
        if out["status"] != "refused":
            out["open_caps"], out["ruled_out"] = rules.open_caps, rules.ruled_out
            out["ceilings"] = rules.used_ceilings
            out["doubts"] = sorted(set(out["doubts"]) | set(rules.doubts))
            out["review_candidate"] = out["review_candidate"] or bool(rules.doubts) \
                or any(c["differs"] for c in rules.used_ceilings)
        leaves.append((asked, out))

    try:
        explore({}, [])
    except Refuse as e:
        return {**(leaves[0][1] if leaves else _empty(query)), "status": "refused", "value": None, "unit": None,
                "reason": str(e), "applied": [], "open_caps": [], "ruled_out": []}
    return _together(leaves)


def _empty(query: dict) -> dict:
    return {"id": query.get("id"), "annex": query.get("annex"), "review_candidate": False, "unread_rules": 0,
            "doubts": [], "cases": [], "not_material": [], "needs_ceiling": None,
            "ceilings": []}


def _together(leaves: list[tuple]) -> dict:
    """One answer of the outcomes: the only one, their common value, or all of them as cases."""
    asked, out = leaves[0]
    if not asked:
        return out
    for conditions, leaf in leaves:
        if leaf["status"] == "refused":
            why = "; ".join(f"{c['condition'][:60]} = {str(c['holds']).lower()}" for c in conditions)
            return {**leaf, "reason": f"if {why}: {leaf['reason']}", "applied": []}
    gather = {k: [] for k in ("applied", "open_caps", "ruled_out", "doubts", "ceilings")}
    for _, leaf in leaves:
        for k, seen in gather.items():
            seen += [x for x in leaf[k] if x not in seen]
    out = {**out, **gather, "review_candidate": True}
    if len({(leaf["value"], leaf["unit"]) for _, leaf in leaves}) == 1:
        material = {c["id"]: {k: c[k] for k in ("id", "condition", "source")} for conditions, _ in leaves
                    for c in conditions}
        return {**out, "not_material": list(material.values())}
    return {**out, "status": "conditional", "value": None, "unit": None,
            "cases": [{"assume": conditions, "value": leaf["value"], "unit": leaf["unit"]}
                      for conditions, leaf in leaves]}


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
        rules.actions.append(got["actions"])
        if rules.ceilings is not None and rules.basis is not None:
            named = statute.basis_of(record, got["matched"])
            rules.basis = None if named is None else [*rules.basis, *named]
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
    rules.money = unit == "원"
    if "offence" in facts:
        _window(facts["offence"], rules)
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
    if isinstance(x, str) and any(facts.get(k) for k in ("aggravate", "round")):
        raise Refuse("a general rule on an amount cannot apply to words")
    reduce = bool(facts.get("reduce"))
    if reduce and isinstance(x, str):
        rules.words = x
    if reduce:
        barred = rules.excluded(r"감경|줄[이여일]")
        for r in barred:
            stated = rules.clauses(r, "conditions") or r.get("sets_aside")
            if r["params"].get("what") != "no reduction" or not stated:
                raise Refuse(f"an exclusion of the reduction applies: \"{r.get('source', '')[:120]}\"")
            rules.use(r)
            reduce = False                     # the case it names holds: the table's amount stays
        excepts = any(RE_ARREARS.fullmatch(c.get("text", "").rstrip(" .")) for r in rules.of("reduction")
                      for c in r.get("unless") or [])
        if facts.get("arrears") and not barred and not excepts:
            raise Refuse("whether arrears block the reduction is not read")
    if reduce and isinstance(x, str):
        got = _replace(x, rules)
        if got is not None:
            new, unit, disposition = got
            x, out["disposition"] = new, disposition
    elif reduce:
        rules.check_read("reduction")
        fitting = rules.usable("reduction", _states_fraction)
        if fitting or not any(map(_states_fraction, rules.of("reduction"))):      # else: none is about the case
            f = rules.fraction("reduction", fitting, ground)
            before = x
            x = _floor((x[0] * (1 - f), x[1]), unit, before, rules)
    if facts.get("aggravate"):
        for r in rules.excluded(r"(?:가중|늘[려리])\S* [^.,]{0,10}(?:수 없|않)"):
            raise Refuse(f"an exclusion of the aggravation applies: \"{r.get('source', '')[:120]}\"")
        rules.check_read("aggravation")
        fitting = rules.usable(
            "aggravation", lambda r: _states_fraction(r) and r["params"].get("object") != "heaviest standard")
        if fitting or not any(_states_fraction(r) and r["params"].get("object") != "heaviest standard"
                              for r in rules.of("aggravation")):
            f = rules.fraction("aggravation", fitting, ground)
            x, raised = (x[0], x[1] * (1 + f)), True
    if not isinstance(x, str):
        x = _cap(x, unit, raised, facts, rules)
    if facts.get("round"):
        rules.check_read("rounding")
        step = rules.one("rounding", rules.usable("rounding", lambda r: r["params"].get("mode") == "down"),
                         lambda r: _amount(r["params"].get("below", ""), unit, rules))
        if not step:
            raise Refuse("the unit of the rounding rule cannot be read")
        x = ((x[0] // step) * step, (x[1] // step) * step)
    spread = not isinstance(x, str) and x[0] != x[1]
    out.update(status="range" if spread else "value", value=_words(x), unit=unit,
               review_candidate=spread or bool(rules.applied or rules.ruled_out))
