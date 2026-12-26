# SPDX-License-Identifier: Apache-2.0
"""What a sentence states and none of its records holds: the last check on a sentence that a model reading would count
as fully read.

A figure (share, amount, period, date, count) is held when a parameter or an inline condition states it, a bound word
after it ("3회 이상") also by the mode or the kind of a record. A word that narrows the rule (경우, 제외, 한정, 다만,
각각, "제2호의 개별기준") is held when a phrase of a record covers it. The quote and the source of a record hold
nothing: they are the words, not what was read from them. The check compares values, not places: a figure stated twice
and held once is not reported.
"""
from __future__ import annotations

import re
from fractions import Fraction


_ASIDE = re.compile(r"\((?:[^()]|\([^()]*\))*?(?:말한다|말하며|이하[^()]*(?:한다|같다)|이라 한다)\)")
_LAW = re.compile(r"「[^」]*」|별표 ?\d*(?:의 ?\d+)?|제 ?\d+(?:조의 ?\d+|조|항|장|절|편)")
_SHARE = re.compile(r"(?P<den>\d[\d,]*)분의 ?(?P<num>\d+(?:\.\d+)?)|(?P<pct>\d+(?:\.\d+)?) ?(?:%|퍼센트)|(?P<times>\d+(?:\.\d+)?) ?배(?![가-힣]*[출상])")
_FIGURE = re.compile(
    r"(?P<date>\d{4}년 ?\d{1,2}월 ?\d{1,2}일|\d{4}\. ?\d{1,2}\. ?\d{1,2}\.?)|"
    r"(?P<amount>\d[\d,]*(?:\.\d+)?(?: ?(?:억|천만|백만|십만|만|천|백)(?: ?\d[\d,]*(?: ?(?:천만|백만|만|천))?)*)? ?원)|"
    r"(?P<period>(?P<pn>\d+) ?(?P<pu>개월|년|일(?!반)|시간|주(?![가-힣])))|"
    r"(?P<count>(?P<cn>\d[\d,]*(?:\.\d+)?) ?(?P<cu>차(?![량선])|회|번(?!호)|건|명|인(?![가-힣])|개(?!월)|곳|점|세(?![대부])|톤|마리|대(?![상해])|"
    r"㎡|㎥|㎞|㎏|ℓ|킬로|미터|리터))")
_BOUND = re.compile(r" ?(?:(?:의|을|를) )?(?P<b>이상|초과|미만|이하|이내)")
_SEVERAL = re.compile(r"(?:둘|셋|2|3|두 ?가지|2 ?개|2 ?가지|2 ?건) ?이상(?:의)? ?(?:[가-힣]{0,6} ?)?(?:위반|처분|사유|행위|업무)")
_CASE = re.compile(r"(?<![이그각] )경우|(?<=[가-힣] )때(?=에|는|,| |\)|$)")
_WORDS = (("except", re.compile(r"제외|[은는] 뺀다|아니한다\)|그러하지 ?(?:아니|않)|그렇지 ?(?:아니|않)")),
          ("only", re.compile(r"한정|에 한하|에 한한|만 해당|에만|경우만|만을")),
          ("each", re.compile(r"각각|각 (?=위반|처분|행위|기준)")),
          ("proviso", re.compile(r"(?<!^)다만[, ]")))
_ITEMS = re.compile(r"(?:제\d+호(?:의\d+)?(?:[가-하]목)?|(?<![가-힣])[가-하]목)"
                    r"(?:(?:부터|까지|및|ㆍ|,|또는| )+(?:제\d+호(?:의\d+)?(?:[가-하]목)?|[가-하]목))*(?:까지)?"
                    r"(?=(?:의)? ?(?:개별 ?기준|기준|규정|위반|처분|[을를] 제외|에 ?해당|에 ?따|의 ))")
_CEILING = re.compile(r"(?:초과|넘)(?:할|을) ?수(?:는)? ?없|(?:넘|초과하)지 (?:못|아니|않)")
_SCOPED = r"제\d+호(?:[가-하]목)?(?:(?:부터|까지|및|ㆍ|,|또는| )+제\d+호(?:[가-하]목)?)*(?:까지)?(?:의)? ?개별 ?기준"
_LINK = re.compile(r"(?:는|은|를|을)? ?")
_EXCEPTED_BY_SUM = re.compile(r"제외한 (?:나머지 )?(?:금액|액)")            # arithmetic, not an exception
_COMPUTED = re.compile(r"에 ?따(?:라 산정(?:된|한)|른) (?:과징금|과태료)")
_UP_TO = ("up_to", "add_within")


def _squash(text: str) -> str:
    return re.sub(r"\s+", "", text)


def _held(records: list[dict]) -> list[str]:
    """Every string a record holds as read: parameters, scope, limit, inline conditions and exceptions."""
    out: list[str] = []
    for r in records:
        out += [str(v) for v in r["params"].values()]
        out += [r.get("scope") or "", r.get("sets_aside") or ""]
        out += [str(v) for v in (r.get("limit") or {}).values()]
        out += [c.get("text", "") for k in ("conditions", "unless") for c in r.get(k) or []
                if c.get("of") not in ("listed", "unread", "deleted")]
        out += [w.get("when", "") for w in r.get("unread_when") or []]
    return [x for x in out if x]


def _spans(text: str, phrases: list[str]) -> list[tuple[int, int]]:
    spans = []
    for p in phrases:
        if len(p) > 1:
            spans += [m.span() for m in re.finditer(re.escape(p), text)]
    return spans


def _covered(spans: list, start: int, end: int) -> bool:
    return any(a <= start and end <= b for a, b in spans)


def _number(text: str) -> Fraction:
    return Fraction(text.replace(",", ""))


def _share_value(m: re.Match) -> Fraction:
    if m["pct"]:
        return _number(m["pct"]) / 100
    if m["times"]:
        return _number(m["times"])
    den = _number(m["den"])
    return _number(m["num"]) / den if den else Fraction(-1)


def _shares(held: list[str], records: list[dict]) -> set[Fraction]:
    out = {_share_value(m) for x in held for m in _SHARE.finditer(x)}
    for r in records:
        for k, v in r["params"].items():
            if m := re.fullmatch(r"(\d+(?:\.\d+)?)/(\d+)", str(v)):
                out.add(Fraction(m[1]) / int(m[2]))
            elif k in ("times", "multiplier") and re.fullmatch(r"\d+(?:\.\d+)?", str(v)):
                out.add(Fraction(str(v)))
        if m := re.fullmatch(r"(\d+)/(\d+)", str((r.get("limit") or {}).get("value", ""))):
            out.add(Fraction(int(m[1]), int(m[2])))
    return out


def _figure_key(m: re.Match) -> tuple:
    if m["date"]:
        return "date", tuple(re.findall(r"\d+", m["date"]))
    if m["amount"]:
        from .rules_model import _amount_value                       # the reader of Korean amounts
        return "amount", _amount_value(m["amount"])
    if m["period"]:
        return "period", _number(m["pn"]), m["pu"]
    return "count", _number(m["cn"]), m["cu"]


def _figures(held: list[str], records: list[dict]) -> set[tuple]:
    out = {_figure_key(m) for x in held for m in _FIGURE.finditer(x)}
    for r in records:
        p = r["params"]
        for key, unit in (("years", "년"), ("months", "개월"), ("month_days", "일"), ("days", "일")):
            if re.fullmatch(r"\d+", str(p.get(key, ""))):
                out.add(("period", Fraction(str(p[key])), unit))
        if p.get("month_days"):
            out.add(("period", Fraction(1), "개월"))
        for key, unit in (("count", "회"), ("from", "차"), ("to", "차")):
            if re.fullmatch(r"\d+", str(p.get(key, ""))):
                out |= {("count", Fraction(str(p[key])), u) for u in (unit, "회", "차")}
        if re.fullmatch(r"\d[\d,]*(?:\.\d+)?", str(p.get("per", ""))):
            out.add(("count", _number(str(p["per"])), str(p.get("unit", ""))))
    return out


def _bound_held(bound: str, figure: str, held: list[str], records: list[dict]) -> bool:
    if any(re.search(re.escape(_squash(figure)) + r"(?:의|을|를)?" + bound, _squash(x)) for x in held):
        return True
    modes = {r["params"].get("mode") for r in records}
    kinds = {r["kind"] for r in records}
    limited = any(r.get("limit") for r in records)
    if "range" in modes and bound in ("이상", "이하"):
        return True
    if bound == "이내" and "repeat_window" in kinds:                     # "최근 1년 이내" is what a window is
        return True
    if bound in ("이하", "이내"):
        return bool(modes & set(_UP_TO)) or "cap" in kinds or limited
    if bound == "이상":
        return "at_least" in modes or "floor" in kinds
    if bound == "미만":
        return bool(kinds & {"rounding", "floor"})
    return "cap" in kinds                                              # "…을 초과할 수 없다"


def lost(text: str, records: list[dict], second_table: bool = False) -> list[tuple[str, str]]:
    """(kind of piece, the words) for everything `text` states that `records` do not hold. `second_table`: the annex
    has individual standards beside those of 제2호, so that "제2호" alone narrows a rule."""
    text = _ASIDE.sub(lambda m: " " * len(m[0]), text)
    held = [_ASIDE.sub(lambda m: " " * len(m[0]), x) for x in _held(records)]
    spans = _spans(text, held)
    kinds = {r["kind"] for r in records}
    out: list[tuple[str, str]] = []

    def around(a: int, b: int) -> str:
        return text[max(0, a - 15):b + 12].strip()

    bare = _LAW.sub(lambda m: " " * len(m[0]), text)
    bare = re.sub(r"제 ?\d+호(?:의 ?\d+)?|\d+목", lambda m: " " * len(m[0]), bare)
    shares = _shares(held, records)
    for m in _SHARE.finditer(bare):
        if _share_value(m) not in shares and not _covered(spans, *m.span()):
            out.append(("share", around(*m.span())))
    rest = _SHARE.sub(lambda m: " " * len(m[0]), bare)
    figures = _figures(held, records)
    several = [m.span() for m in _SEVERAL.finditer(text)]
    of_several = kinds & {"heaviest", "sum_of_several"} or any((r.get("scope") or "").startswith("several")
                                                              for r in records)
    for m in _FIGURE.finditer(rest):
        kind = next(k for k in ("date", "amount", "period", "count") if m[k])
        if of_several and _covered(several, *m.span()):
            continue                                                   # "둘 이상의 위반": the kind of record says it
        if m["cu"] == "차" and not _BOUND.match(rest, m.end()) and (
                "repeat_count_basis" in kinds or rest[m.end():].startswith(" 조정")):
            continue                                                   # "1차 위반이란": the name of a step
        if not _covered(spans, *m.span()) and _figure_key(m) not in figures:
            out.append((kind, around(*m.span())))
            continue
        b = _BOUND.match(rest, m.end())
        if b and not _covered(spans, m.start(), b.end()) and not _bound_held(b["b"], m[0], held, records):
            out.append(("bound", around(m.start(), b.end())))
    if not of_several:
        out += [("count", around(a, b)) for a, b in several if not _covered(spans, a, b)
                and not any(k == "count" and w in around(a, b) for k, w in out)]

    for m in _CASE.finditer(text):
        a = m.start()
        if not any(x <= a < y or (y <= a and re.fullmatch(r"(?:인|일|한|할|는|은|된|될|하는|되는|있는|없는|의)? ?",
                                                        text[y:a])) for x, y in spans):
            out.append(("case", text[max(0, a - 30):m.end()].strip()))
    for kind, rx in _WORDS:
        for m in rx.finditer(text):
            if _covered(spans, *m.span()):
                continue
            if kind == "except" and ("exclusion" in kinds or _EXCEPTED_BY_SUM.match(text, m.start())
                                     or any(y <= m.start() and _LINK.fullmatch(text[y:m.start()]) for _, y in
                                            _spans(text, [c["text"] for r in records for c in r.get("unless") or []]))):
                continue
            if kind == "each" and (of_several or "repeat_count_basis" in kinds or any(
                    (r.get("limit") or {}).get("kind") == "sum_of_parts" for r in records) or kinds & {"per_unit_addition", "rounding", "unit_conversion"}
                                   or any("each" in str(r["params"].get("fraction_of", "")) for r in records)):
                continue
            if kind == "proviso" and any(r.get("unless") or r.get("conditions") for r in records):
                continue
            out.append((kind, around(*m.span())))
    if re.match(r"다만\b", text) and not any(r.get("conditions") or r.get("unless") or r.get("limit")
                                            or r.get("sets_aside") or r.get("applies_to") is not None
                                            for r in records) and "exclusion" not in kinds:
        out.append(("proviso", text[:40]))

    squashed = [_squash(x) for x in held]
    for m in _ITEMS.finditer(text):
        cites = re.findall(r"제\d+호(?:의\d+)?(?:[가-하]목)?|[가-하]목", m[0])
        if cites == ["제2호"] and not second_table:             # "제2호의 개별기준": the individual standards
            continue
        if re.search(r"제 ?\d+조(?:의 ?\d+)?(?:제 ?\d+항)?$", text[:m.start()]):
            continue                                                   # "제92조제12호": an item of an article
        if all(c.endswith("목") and len(c) == 2 for c in cites) and _COMPUTED.match(text, m.end()):
            continue                                                   # "나목에 따라 산정된 과징금": which amount
        if not _covered(spans, *m.span()) and not all(any(c in x for x in squashed) for c in cites):
            out.append(("item_scope", around(*m.span())))
    if (m := _CEILING.search(text)) and not kinds & {"cap", "exclusion"} and not any(r.get("limit") for r in records):
        out.append(("ceiling", around(*m.span())))
    return out


def item_scope(records: list[dict], text: str) -> str:
    """Puts on a model reduction, raise or replacement the items of the annex it is stated for ("제2호의 개별기준에 따른
    …"), which its other parameters do not say."""
    m = re.search(r"(" + _SCOPED + r")(?:에 ?따른|에서 정한|의) ", text)
    if not m:
        return ""
    for r in records:
        if r["kind"] in ("reduction", "aggravation", "replacement") and not r.get("scope"):
            r["scope"] = m[1]
    return m[1]

