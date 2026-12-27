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


_ASIDE = re.compile(r"\((?:[^()]|\([^()]*\))*?(?:말한다|말하며|이하[^()]*(?:한다|같다)|이라 한다)\)|\(예: [^()]*\)|(?<![\d,])1원 단위까지 (?:산정|계산)하되|\d[\d,]*원 미만은 버리고,? \d[\d,]*원 이상은 [\d,]*[천만]원으로 올린다")
_LAW = re.compile(r"「[^」]*」|별표 ?\d*(?:의 ?\d+)?|제 ?\d+(?:조의 ?\d+|조|항|장|절|편)")
_SHARE = re.compile(r"(?P<den>\d[\d,]*)분의 ?(?P<num>\d+(?:\.\d+)?)|(?P<pct>\d+(?:\.\d+)?) ?(?:%|퍼센트)|(?P<times>\d+(?:\.\d+)?) ?배(?![가-힣]*[출상])")
_FIGURE = re.compile(
    r"(?P<date>\d{4}년 ?\d{1,2}월 ?\d{1,2}일|\d{4}\. ?\d{1,2}\. ?\d{1,2}\.?)|"
    r"(?P<amount>\d[\d,]*(?:\.\d+)?(?: ?(?:억|천만|백만|십만|만|천|백)(?: ?\d[\d,]*(?: ?(?:천만|백만|만|천))?)*)? ?원)|"
    r"(?P<period>(?P<pn>\d+) ?(?P<pu>개월|년|일(?!반)|시간|주(?![가-힣])))|"
    r"(?P<count>(?P<cn>\d[\d,]*(?:\.\d+)?) ?(?P<cu>차(?![량선])|회|번(?!호)|건|명|인(?![가-힣])|개(?!월)|곳|점|세(?![대부])|톤|마리|대(?![상해])|"
    r"㎡|㎥|㎞|㎏|ℓ|킬로|미터|리터))")
_BOUND = re.compile(r" ?(?:(?:의|을|를) )?(?P<b>이상|초과|미만|이하|이내|넘(?=는|게))")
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
_STOCK = tuple((frozenset(k.split()), re.compile(v)) for k, v in (
    ("repeat_window", r"(?:같은|동일한)[^,.()]{0,25}?(?:위반|처분)[^,.]{0,45}?(?:(?:받은|받는|하는|한|적발된) 경우|받았을 때)"),
    ("repeat_window repeat_count_basis", r"(?:가중(?:된|한)? ?)?(?:행정|부과)? ?(?:처분|업무 ?정지|영업 ?정지)(?: ?등)?을? (?:를 )?(?:하는|할|한) 경우"),
    ("repeat_count_basis", r"(?:처분|위반)[^,.()]{0,30}?둘 이상(?: ?이)? ?(?:있었던|있는|인) 경우"),
    ("heaviest sum_of_several aggravation cap",
     r"위반 ?행위가 (?:둘|2) ?(?:(?:가지|개) )?이상(?:인|일|이 적발된|이 있는)? ?(?:경우|때)"),
    ("heaviest sum_of_several aggravation", r"(?:처분|부과)? ?기준이 (?:서로 |각각 )?(?:다른|다를) (?:경우|때)"),
    ("heaviest sum_of_several aggravation cap",
     r"(?:처분 ?기준이|위반 ?(?:행위|사항) ?[이가]) (?:둘|2|두) ?(?:(?:가지|개) )?이상[^,.]{0,12}?(?:경우|때)"),
    ("heaviest sum_of_several aggravation cap",
     r"(?:둘|2|두) ?(?:(?:가지|개) )?이상의 위반 ?(?:행위|사항)[^,.]{0,15}?(?:경우|때)"),
    ("cap", r"(?:원|개월|년|일)(?:을|를) (?:초과|넘)(?:하는|한|는)? ?(?:경우|때)"),
    ("cap", r"사유가 여러 ?(?:개|가지)[^,.]{0,10}?(?:경우|때)"),
    ("cap", r"(?:늘릴|가중할|줄일|감경할) 때"),
    ("heaviest", r"(?:둘|2) ?이상의 [^,.]{0,20}?부과 ?기준에 해당하는 경우"),
    ("cap", r"(?:늘리|늘려|가중)[^,.]{0,20}?(?:경우|때)"),
    ("unit_conversion", r"제 ?\d+조(?:의 ?\d+)?(?=[^,.]{0,30}?[1일]개?월)"),
))
_ANNOUNCED = re.compile(r"다음(?: 각 (?:[호목]|세목))?(?:의)? ?(?:어느 ?하나|사유|사항|구분|해당 ?(?:하는 )?사유)|다음 \d\)부터|"
                        r"다음 각 (?:[호목]|세목)에 해당")
_ATTACHED = ("listed", "items", "unread", "deleted")
# kinds of which a pattern sentence becomes partial; the others are only written to the checks of a run, because on
# annexes they were not tuned on the flags were wording the record states by its kind
HARD = ("grounds", "share", "amount", "period", "count", "date", "bound", "article_part")
_BASIS = re.compile(r"(?:제\d+항)?(?:제\d+호)? ?에 ?따라 ")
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
        bare = re.sub(r"\s+", "", p)
        if len(bare) > 1:
            bare = re.sub(r"(?<=경우|때임)(?:에는|에|는)$", "", bare)
            spans += [m.span() for m in re.finditer(r"\s*".join(map(re.escape, bare)), text)]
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
        if re.fullmatch(r"\d+", str(p.get("cap", ""))) and p.get("cap_unit"):
            out.add(("period", Fraction(str(p["cap"])), str(p["cap_unit"])))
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
    return "cap" in kinds or any(r["params"].get("cap") for r in records)   # "…을 초과할 수 없다"


_JO = re.compile(r"제 ?(\d+)조(?:의 ?(\d+))?")


def articles(text: str) -> set[tuple[str, str]]:
    return {(m[1], m[2] or "") for m in _JO.finditer(text)}


def unbracketed(text: str) -> str:
    text = re.sub(" {2,}", " ", text)
    while (out := re.sub(r"\([^()]*\)", "", text)) != text:
        text = out
    return text


def ceiling_part(text: str, conditions: list[str]) -> str:
    """The words that name the ceiling of one record: after its own case ("물류창고업자의 경우 법 제21조의9…"), else
    the sentence without its asides, up to the word for a ceiling."""
    bare = unbracketed(text)
    for c in reversed(conditions):
        c = unbracketed(c)
        if c.endswith("경우") and c != "이 경우" and c in bare:
            rest = bare[bare.index(c) + len(c):]
            if (m := re.search(r"상한|한도", rest)) and articles(rest[:m.start()]):
                return rest[:m.start()]
    m = re.search(r"상한|한도", bare)
    return bare[:m.start()] if m else bare


def _stock(text: str, records: list[dict]) -> list[tuple[int, int]]:
    """The spans of the standard wording of the drafting manual that a pattern record states by its kind and
    parameters, and not by a phrase of its own."""
    kinds = {r["kind"] for r in records}
    spans = []
    for held_by, rx in _STOCK:
        if kinds & held_by:
            spans += [m.span() for m in rx.finditer(text)]
    for r in records:
        for c in [*(r.get("conditions") or []), *(r.get("unless") or [])]:     # "제2호하목의 경우에는"
            if c.get("text"):
                spans += [m.span() for m in re.finditer(
                    re.escape(c["text"]) + r"(?:에 ?따른 위반 ?행위)?의 ?경우", text)]
        if r["kind"] == "replacement":          # "감경하는 경우": a replacement without a direction is the lighter one
            word = "가중" if r["params"].get("direction") == "heavier" else "(?:감경|경감)"
            spans += [m.span() for m in re.finditer(word + r"(?:하(?:는|려는)|할) 경우", text)]
        if r["params"].get("ground_marks"):
            spans += [m.span() for m in re.finditer(r"\d+\)의 경우", text)]
        scope = r.get("scope") or ""
        if scope.startswith("several violations all "):
            for word in re.split(r" 또는 |ㆍ|, |와 |과 ", scope.removeprefix("several violations all ")):
                word = " ?".join(map(re.escape, word.replace(" ", "")))
                spans += [m.span() for m in re.finditer(
                    r"(?:처분 ?기준|처분|위반 ?행위|둘 ?이상)[^,.]{0,30}?" + word + r"[^.]{0,40}?(?:경우|때)", text)]
        if r["params"].get("only_after_disposition"):
            spans += [m.span() for m in re.finditer(r"처분 ?후 ?의 위반 ?행위만 해당한다", text)]
        if r["kind"] == "rounding":
            spans += [m.span() for m in re.finditer(r"(?:미만|이하)(?:은|는)? [^,.]{0,20}?제외한다", text)]
        for c in r.get("unless") or []:
            words = c.get("text", "")
            cites = re.findall(r"[가-하]목|\d+\)", words)
            spans += [m.span() for m in re.finditer(r"제외", text)
                      if words[:8] and words[:8] in text[:m.start()]
                      or cites and all(x in text[max(0, m.start() - 60):m.start()] for x in cites)]
        for c in r.get("conditions") or []:                    # "1차 위반의 경우에 한정하여": the case is the limit
            spans += [(m.start(1), m.end(1)) for m in re.finditer(
                re.escape(c.get("text", "") or "\0") + r"(?:에|에만)? ?(한정|만 해당|에 한하)", text)]
    if any(c.get("of") == "listed" for r in records for c in r.get("conditions") or []):    # the grounds are attached
        spans += [m.span() for m in re.finditer(
            r"(?:다음(?: 각 [호목])?(?:의)? ?(?:어느 ?하나|사유|사항|경우)|다음 [^,.]{0,20}?사유)(?:[^,.]{0,20}?(?:경우|때))?", text)]
        spans += [m.span() for m in re.finditer(r"다음[^,.]{0,30}?(?:어느 ?하나|사유|사항)[^,.]{0,20}?(?:경우|때)", text)]
    return spans


def _uncovered_cases(text: str, spans: list) -> list[tuple[int, str]]:
    out = []
    for m in _CASE.finditer(text):
        a = m.start()
        if not any(x <= a < y or (y <= a and re.fullmatch(r"(?:인|일|한|할|는|은|된|될|하는|되는|있는|없는|의)? ?",
                                                        text[y:a])) for x, y in spans):
            out.append((a, text[max(0, a - 30):m.end()].strip()))
    return out


# the sentence that counts the offence number, with or without the words "적용 차수는" for its subject
STEP = re.compile(r"적용 ?차수는|차수[^.]{0,90}?의 다음 ?차수")


def lost(text: str, records: list[dict], second_table: bool = False, pattern: bool = False) -> list[tuple[str, str]]:
    """(kind of piece, the words) for everything `text` states that `records` do not hold. `second_table`: the annex
    has individual standards beside those of 제2호, so that "제2호" alone narrows a rule."""
    text = _ASIDE.sub(lambda m: " " * len(m[0]), text)
    text = text.replace("·", "ㆍ")
    held = [_ASIDE.sub(lambda m: " " * len(m[0]), x).replace("·", "ㆍ") for x in _held(records)]
    spans = _spans(text, held)
    # the standard sentence that counts the offence number: its two cases are what its parameters mean
    step = any(r["kind"] == "repeat_count_basis" and r["params"].get("next") for r in records) \
        and STEP.search(text)
    if pattern or step:
        spans += _stock(text, records)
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
        elif (b := _BOUND.match(bare, m.end())) and b["b"] == "넘" and not _covered(spans, m.start(), b.end()) \
                and not _bound_held("넘", m[0], held, records):          # "100분의 50을 넘는 금액": more than it
            out.append(("bound", around(m.start(), b.end())))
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

    cases = _uncovered_cases(text, spans)
    if pattern and cases and (bare_text := unbracketed(text)) != text:
        left = _uncovered_cases(bare_text, _spans(bare_text, [unbracketed(x) for x in held])
                                + _stock(bare_text, records))
        inside = [m.span() for m in re.finditer(r"\([^()]*\)", text)]
        cases = [c for c in cases if any(x <= c[0] < y for x, y in inside)] + left
    out += [("case", words) for _, words in cases]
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
            if pattern and kind == "each" and (kinds & {"cap", "reference"}
                                               or sum(r["kind"] == "replacement" for r in records) > 1):
                continue
            if kind == "proviso" and any(r.get("unless") or r.get("conditions")
                                         or (r.get("scope") or "").startswith("several violations all ")
                                         for r in records):
                continue
            out.append((kind, around(*m.span())))
    if re.match(r"다만\b", text) and not any(r.get("conditions") or r.get("unless") or r.get("limit")
                                            or (r.get("scope") or "").startswith("several violations all ")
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
    named = {a for x in held for a in articles(x)}
    for m in _JO.finditer(text):
        if kinds & {"cap", "replacement"} and _BASIS.match(text, m.end()):
            continue                                                   # "법 제39조제1항에 따라 …": on what ground
        if (m[1], m[2] or "") not in named and not _covered(spans, *m.span()):
            out.append(("article", around(*m.span())))
    for r in records:
        ref = r["params"].get("ref") or (r.get("limit") or {}).get("ref") or ""
        if r["kind"] == "cap" and articles(ref):
            part = articles(ceiling_part(text, [c["text"] for c in r.get("conditions") or []]))
            if part and articles(ref) != part:
                out.append(("article_part", f"{ref} against {sorted(part)}"))
    if (m := _ANNOUNCED.search(text)) and kinds - {"reference"} and not any(
            c.get("of") in _ATTACHED for r in records for c in r.get("conditions") or []):
        out.append(("grounds", around(*m.span())))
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

