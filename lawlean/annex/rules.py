# SPDX-License-Identifier: Apache-2.0
"""Rule-based parser of the prose general rules of an annex (일반기준, 비고). No model is called.

A text is cut into list items (1. / 가. / 1) / 가) / (1)) and sentences. A sentence is read as one clause or several
joined clauses, and every clause pattern has to match its whole clause: a sentence counts as `full` only when nothing
of it is left over. Otherwise it is `partial` (some clause read, the rest in `unparsed`) or `none`. Listed grounds
under a sentence that announces them are kept as quoted text (`ground`): they are conditions for a person or a model to
judge, not something this parser understands. Patterns were chosen from the sentence frequencies of the corpus.

Records are review candidates read from the text, not legal conclusions."""
from __future__ import annotations

import re
from copy import deepcopy
from fractions import Fraction

KINDS = ("reduction", "aggravation", "repeat_window", "repeat_count_basis", "heaviest", "sum_of_several", "cap",
         "floor", "per_unit_addition", "unit_conversion", "rounding", "proportional_formula", "replacement",
         "exclusion", "reference", "added_sanction", "per_repetition",
         "by_ground", "application_order")       # the last two: `rules_forms`, read by no calculator yet

# ---- marks and segmentation ---------------------------------------------------------------------------------------
_HANGUL = "가나다라마바사아자차카타파하"
MARKS = (("n.", r"\d{1,2}(?:의\d+)?\."), ("h.", rf"[{_HANGUL}]\."), ("n)", r"\d{1,2}(?:의\d+)?\)"), ("h)", rf"[{_HANGUL}]\)"),
         ("(n)", r"\(\d{1,2}\)"), ("(h)", rf"\([{_HANGUL}]\)"), ("c", r"[①-⑳]"), ("-", r"[-ㆍ·○※∘*]+"))
RE_MARK = re.compile(r"^\s*(?:" + "|".join(f"(?P<m{i}>{p})" for i, (_, p) in enumerate(MARKS)) + r")(?=\s|[^\d\s.)])")
RE_INLINE = re.compile(rf"(?:(?<=[다오음함]\.)|(?<=경우)|(?<=여부)|(?<=기준)|(?<=사유))\s+(?=(?:\d{{1,2}}[.)]|[{_HANGUL}][.)])\s)")
RE_STAMP = re.compile(r"\s*[<\[〈](?:개정|신설|전문개정|단서|본조신설|종전)[^<>\[\]〈〉]*[>\]〉]")
RE_HEAD = re.compile(
    r"(?:■.*|<\s*비\s?고\s*>|\(주\)|주\)|[ⅠⅡⅢⅣⅤ]\.? ?(?:일반|개별) ?기준|[ⅠⅡⅢⅣⅤ]\.? ?위반 ?행위(?:별)? ?(?:세부 ?)?(?:처분|부과) ?기준|\[별표[^\]]*\]|삭제.*|\(?\s*단위\s*[:：].*|(?:일반|개별)\s?기준(?:\s*\([^)]*\))?|비\s?고\s*[:：]?|주\s?[:：]|"
    r"(?:가중|감경)\s?(?:사유|기준)?|(?:가중|감경)\s?사유|"
    r"위반 ?행위가 (?:둘|2) ?(?:개 )?이상인 경우의 (?:행정 ?)?(?:처분|부과) ?기준|"
    r"[^.。]{0,40}(?:부과|처분|산정|산출)\s?기준\s*\([^)]*관련\)|[\d.\s]*)")
RE_TERMINAL = re.compile(r"(?:[.:：)>\]】]|경우|여부|기준|사유|사항|만원|원)\s*$")
RE_SPLIT = re.compile(r"(?<=[다음함]\.)\s+")


def _mark(line: str) -> tuple[str, str, str]:
    """(mark type, mark, rest) of a line; ("", "", line) when it has none."""
    m = RE_MARK.match(line)
    if not m:
        return "", "", line.strip()
    i = int(m.lastgroup[1:])
    return MARKS[i][0], m.group(m.lastgroup), line[m.end():].strip()


def pieces(lines: list[str]) -> list[str]:
    """Paragraph lines cut before inline item marks, with broken lines joined again."""
    out: list[str] = []
    for line in lines:
        line = " ".join(RE_STAMP.sub("", line).split())
        if not line:
            continue
        line = re.sub(rf"^((?:\d+\.\s*)?(?:일반|개별)\s?기준)\s+(?=[{_HANGUL}]\.|\d+\))", "\\1\n", line)
        line = re.sub(r"^(비\s?고)\s*[:：]?\s+(?=\d+[.)])", "\\1\n", line)
        for part in line.split("\n"):
            for x in RE_INLINE.split(part):
                if out and not _mark(x)[0] and not RE_TERMINAL.search(out[-1]) and not RE_HEAD.fullmatch(x.strip()) \
                        and not RE_HEAD.fullmatch(_mark(out[-1])[2]):
                    out[-1] += " " + x.strip()
                else:
                    out.append(x.strip())
    return out


def items(lines: list[str]) -> list[dict]:
    """[{mark, path, parent (index or None), text}] of the lines; the list level of a mark type is where it opened."""
    out: list[dict] = []
    stack: list[tuple[str, int]] = []                 # (mark type, item index)
    for line in pieces(lines):
        kind, mark, rest = _mark(line)
        if not kind:
            parent = stack[-1][1] if stack else None
            out.append({"mark": "", "parent": parent, "text": rest,
                        "path": out[parent]["path"] if parent is not None else []})
            if RE_ANNOUNCE.search(rest):
                stack.append(("", len(out) - 1))
            continue
        types = [t for t, _ in stack]
        if kind in types:
            del stack[types.index(kind):]
        parent = stack[-1][1] if stack else None
        path = (out[parent]["path"] if parent is not None else []) + [mark]
        out.append({"mark": mark, "parent": parent, "text": rest, "path": path})
        stack.append((kind, len(out) - 1))
    return out


def sentences(text: str) -> list[str]:
    """Cut after "다./음./함." outside brackets and quotes."""
    out, start = [], 0
    for m in RE_SPLIT.finditer(text):
        head = text[start:m.start()]
        if head.count("(") > head.count(")") or head.count("「") > head.count("」"):
            continue
        out.append(head)
        start = m.end()
    out.append(text[start:])
    return [s.strip() for s in out if s.strip()]


# ---- vocabulary of the patterns -----------------------------------------------------------------------------------
_REF1 = r"(?:「[^」]*」|제\d+(?:조|항|호|목)(?:의\d+)?|[" + _HANGUL + r"]목|\d+\)|각 호 외의 부분|각 호|단서|본문|전단|후단|이 법|이 영|같은 (?:법|영|조|항|호)|법|영|규칙|시행령|시행규칙)"
REF = _REF1 + r"(?:(?:\s|및|ㆍ|,|또는|부터|까지|의 규정|의)*" + _REF1 + r")*(?:까지)?(?:의 규정)?"
FRAC = r"(?:\d+분의 ?\d+|\d+(?:\.\d+)? ?(?:%|퍼센트))"
ACTOR = (r"(?:(?:과태료의?|과징금의?)? ?(?:부과권자|(?:행정)?처분권자)|[가-힣ㆍ]{0,20}(?:장관|청장|위원회|지사|시장|군수|구청장|처장|원장|본부장|교육감|관청|"
         r"행정청|관리청|의 장|허가권자|인가권자|지정권자|등록권자)(?:(?:ㆍ| 또는 | 및 |, ?)[가-힣ㆍ ]{2,20}?(?:장관|청장|지사|시장|군수|구청장|장))*)"
         r"(?:등)?(?:은|는)")
SANCTION = (r"(?:과태료 ?부과 ?처분|과태료 ?처분|과태료|과징금 ?부과 ?처분|과징금 ?처분|과징금|행정 ?처분|부과 ?처분|업무 ?정지 ?처분|"
            r"영업 ?정지 ?처분|업무 ?정지|영업 ?정지|자격 ?정지|처분)")
OBJ = (r"(?:(?:그 )?(?:과태료|과징금)(?: ?부과)?(?: ?금액)?|(?:(?:그|해당) )?(?:업무|영업|자격|사업|효력|지정|운영|조업|운행|사용|입찰 ?참가 ?자격)? ?(?:정지|제한)? ?(?:처분)? ?기간|(?:해당 )?제재 ?기간|(?:입찰 ?참가 ?)?자격 ?제한 ?기간|"
       r"(?:그 )?(?:행정)?처분(?: ?기준)?|그 ?(?:금액|기간))")
STOP = r"(?:일|개월|년)"
# free text of a condition: quoted, never interpreted, and barred from swallowing a second statement
COND = r"(?:(?!다만|다\. |하되|따르되|따르고|따르며|있되|있고,|하고,|그러하지|그렇지).)+?"

SRC = r"(?:(?P<src>(?:제\d+호|[" + _HANGUL + r"]목|같은 호)(?:(?: |ㆍ|, | 및 | 또는 )?(?:제\d+호|[" + _HANGUL + r"]목))*(?:(?:의)? ?(?:개별 ?)?기준)?|(?:[ⅠⅡⅢ]\.? ?)?개별 ?기준|위 (?:제\d+호의 )?개별 ?기준|(?:제\d+호에 ?따른 )?위반행위별 [가-힣 ]{2,12}기준)(?:에 ?따른|에서? ?정한|에 ?정한|의|에 ?의한) |별표(?: ?\d+)?에 ?따른 |위반 ?행위에 해당하는 )?"
UP = r"(?:늘려|늘릴|가중)"
DOWN = r"(?:줄여|줄일|감경|경감)"


def _frac(text: str) -> str:
    if not text:
        return ""
    if "분의" in text:
        den, num = text.split("분의")
        return f"{int(num)}/{int(den)}"
    f = Fraction(re.sub(r"[^\d.]", "", text))
    return f"{f.numerator}/{f.denominator * 100}" if f.denominator > 1 else f"{f.numerator}/100"


def _rec(kind: str, modality: str = "must", scope: str = "", conditions=None, limit=None, **params) -> dict:
    return {"kind": kind, "params": {k: v for k, v in params.items() if v not in ("", None)}, "scope": scope,
            "modality": modality, "conditions": list(conditions or []), "limit": limit, "applies_to": None,
            "source": "", "unparsed": ""}


# a lead that only announces the listed grounds says nothing by itself
RE_BARE_LEAD = re.compile(r"(?:위반 ?행위(?:자(?:가|의 ?위반 ?행위가))? )?다음(?: 각 [호목])?(?:의|에)? ?(?:어느 ?하나|사유|사항)?(?:에)? ?"
                          r"(?:해당하는 )?(?:경우|사유|사항)?(?:에는|에|는|을|를)? ?(?:고려하여)?,?")


RE_ANNOUNCING = re.compile(r"(?P<case>.+?경우(?:로서|에는)?),? [^,.]*?다음(?: 각 [호목])?(?:의|에 해당하는) (?:사유|사항)(?:을|를)? "
                           r"?(?:모두 |종합적으로 )?고려하여")


def _quoted(text: str | None) -> list[dict]:
    t = (text or "").strip()
    if m := RE_ANNOUNCING.fullmatch(t):     # the grounds that follow are the conditions; the case named before stays
        t = m["case"]
    return [{"mark": "", "text": t, "of": "inline"}] if t and not RE_BARE_LEAD.fullmatch(t) else []


# ---- clause patterns ----------------------------------------------------------------------------------------------
PATTERNS: list[tuple[re.Pattern, object]] = []


def clause(pattern: str):
    def deco(fn):
        PATTERNS.append((re.compile(pattern), fn))
        return fn
    return deco


_SUBJECT = r"(?:(?!다만|수 있|하되|하며|하고,|되,|따르|다\. )[^.])+?"


_STOPS = r"(?:업무 ?정지 또는 [가-힣]{0,6}중단|[가-힣ㆍ]{0,8} ?정지(?: ?처분)?)"


def _stops(text: str) -> str:
    """The kind of suspension a scope names, in one spelling ("업무 정지 처분" -> "업무정지")."""
    return re.sub(r" (?=정지)", "", re.sub(r" ?처분$", "", text))


# ---- repeat: window, counting basis, next count
_WHICH = (r"(?P<pre>(?:제\d+호 ?)?[" + _HANGUL + r"]목(?:\d+\))?(?:(?:ㆍ|, | 및 )[" + _HANGUL + r"]목(?:\d+\))?)*에 따른 |그 밖의 경우(?:의|에)?,? )?")
_SINCE = (r"(?:(?:(?:그|해당) )?위반 ?행위(?:가 있(?:는|은|던|었던)|를 한) 날 이전 |"
          r"(?:(?:그|해당) )?위반 ?행위를 한 날(?:을 기준으로|부터 소급하여) )?")


def _for_items(rec: dict, pre: str | None) -> dict:
    """A window stated for some items only ("제2호바목에 따른 위반행위의 …"), or for all the others."""
    pre = (pre or "").strip().rstrip(",")
    if not pre:
        return rec
    if pre.startswith("그 밖의"):
        rec["params"]["other_items"] = "yes"
        rec["conditions"].append({"mark": "", "text": "그 밖의 경우", "of": "inline"})
        return rec
    words = pre.removesuffix("에 따른").strip()
    rec["items"] = {"only": words}
    rec["conditions"].append({"mark": "", "text": words, "of": "items"})
    return rec


@clause(_WHICH + r"(?:위반 ?행위(?:의|와)? ?(?:횟수|차수)에 따른 |행정처분 개별기준의 )(?:가중(?:된)? ?)?(?P<s>(?:" + SANCTION + r"(?: ?부과)?|부과)?)(?:의)? ?(?:가중(?:된|처분)? ?)?"
        r"(?:(?:부과|처분|행정 ?처분|산정)?(?:의)? ?기준|부과|처분|차수)(?:은|는) " + _SINCE + r"최근 ?(?P<n>\d+) ?(?P<u>년|개월|일) ?(?:간| 동안)?(?: 이내에)? (?P<same>(?:같은|동일한)(?: 유형의)?) 위반 ?행위"
        r"(?:(?:로|를 (?:하여|한 ?사유로)) (?:" + SANCTION + r")?(?:\((?P<incl>[^()]*포함[^()]*)\))?(?:을|를)? ?(?:부과 ?)?(?:처분을 )?(?:받은|받는|받았을|처분받은)|(?P<act>를 한|로 적발된|(?:을|를) 한)) ?(?:경우|때)에? ?(?:이를 )?적용(?:한다|하며)")
def _window(m):
    return _for_items(_rec("repeat_window", "must", scope=m["s"] or "", years=m["n"] if m["u"] == "년" else "",
                           months=m["n"] if m["u"] == "개월" else "", days=m["n"] if m["u"] == "일" else "",
                           includes=m["incl"],
                           counted="violations, whether or not a disposition followed" if m["act"] else "",
                           same="same type of violation" if "유형" in m["same"] else "same violation"), m["pre"])


@clause(r"(?:위반 ?행위(?:의|와)? ?(?:횟수|차수)에 따른 )(?:가중(?:된)? ?)?(?P<s>(?:" + SANCTION + r"(?: ?부과)?|부과)?)(?:의)? ?(?:가중(?:된|처분)? ?)?"
        r"(?:(?:부과|처분|행정 ?처분|산정)?(?:의)? ?기준)(?:은|는) " + _SINCE + r"최근 ?(?P<n>\d+) ?(?P<u>년|개월) ?(?:간| 동안)?\((?P<other>(?:(?!다만|하되|으로 하|최근|\d+ ?(?:년|개월)(?! ?이상))[^()])+?)"
        r"(?:(?:에는|의 경우에는|인 경우에는|은|는)|(?<=이면)) (?:최근 )?(?P<n2>\d+) ?(?P<u2>년|개월) ?(?:간)?(?:으로 한다|을 말한다)?\)(?:간)? "
        r"(?P<same>(?:같은|동일한)(?: 유형의)?) 위반 ?행위(?:\((?P<mean>(?:[^()]|\([^()]*\))*?말한다)\))?(?:로|를)? ?(?:(?:하여|한 ?사유로) )?(?:(?:" + SANCTION + r")(?:을|를)? ?(?:부과 ?)?(?:받은|받는|받았을)|한|로 적발된) ?(?:경우|때)에? ?적용(?:한다|하며)")
def _window_two(m):
    same = "same type of violation" if "유형" in m["same"] else "same violation"
    first = _rec("repeat_window", "must", scope=m["s"] or "", years=m["n"] if m["u"] == "년" else "",
                 months=m["n"] if m["u"] == "개월" else "", same=same, same_means=m["mean"])
    second = _rec("repeat_window", "must", scope=m["s"] or "", conditions=[{"mark": "", "text": m["other"], "of": "inline"}],
                  years=m["n2"] if m["u2"] == "년" else "", months=m["n2"] if m["u2"] == "개월" else "", same=same,
                  same_means=m["mean"])
    first["unless"] = [{"mark": "", "text": m["other"], "of": "inline"}]
    return [first, second]


_DAY = r"(?:받은 ?날|받은 ?일|부과받은 ?날|(?:부과)? ?(?:처분)?(?:을)? ?한 ?날|부과한 ?날|처분일|일|날)"
# what counts from that day, as this sentence words it
_COUNTED = (r"(?:(?:영업 ?정지|업무 ?정지|과징금) 또는 과징금(?: ?부과)? ?처분|범칙금 통고 ?처분|(?:참여 ?)?제한 ?처분|조치|" + SANCTION + r")")
# a bracket that says what such a day is; kept, not interpreted
_MEANS = r"(?:\((?P<%s>(?:[^()]|\([^()]*\))*?(?:말한다|한다|본다|날))\))?"


@clause(r"(?:이 경우,? )?(?:(?:기간의 계산|기간 계산|(?:위반 ?)?(?:횟수|차수)(?:별)?(?: (?:부과|처분|행정처분) ?기준의 (?:적용일|계산))?|(?:위반 ?횟수의 계산)|"
        r"(?:(?:(?:부과|처분|행정처분)(?: ?개별)? ?)?기준(?:의)? ?(?:차수 )?(?:적용)(?:일)?)|(?:그 )?적용 ?기준일)(?:은|는)? )?"
        r"(?:(?:(?:같은|동일한)(?: 유형의)? )?위반 ?(?:행위|사항)(?:로|에 (?:대하여|대해서|대해|대한)) )?(?P<first>(?:최초로|처음으로|최초의) )?" + _COUNTED + r"(?:을|를|은)? ?(?P<v>" + _DAY + r")" + _MEANS % "m1" + r"(?:과|부터) "
        r"(?:그 (?:" + _COUNTED + r"|처분일)? ?(?:후|이후)(?:에|의)? ?)?(?:(?:한 )?위반 ?행위가 )?(?:다시 )?"
        r"(?:(?:같은|동일한)(?P<kind> 유형의)? 위반 ?(?:행위|사항)(?P<only>\([^()]*(?:후의|이후의)[^()]*\))?(?:를|을|로|가)? ?(?:하여|해서|한 것이)? ?)?(?:다시 )?"
        r"(?:적발된|적발한) 날" + _MEANS % "m2" + r"(?:을 (?:각각 )?기준으로 (?:(?:하여 )?(?:위반 ?횟수를 )?(?:계산한다|산정한다|적용한다)|한다)|로 (?:한다|본다)|까지(?:로 한다)?)")
def _basis(m):
    received = "받" in m["v"]
    return _rec("repeat_count_basis", start=("first_" if m["first"] else "") +
                ("disposition_received" if received else "disposition"), end="detected_again",
                only_after_disposition="yes" if m["only"] else "",
                same="same type of violation" if m["kind"] else "", day_means=m["m1"], detected_means=m["m2"])


@clause(r"(?P<w>[" + _HANGUL + r"]목|(?:비고 )?제\d+호(?:부터 제\d+호까지의 규정)?|\d+\))에 따라 (?:가중(?:된)? ?)?(?:" + SANCTION + r")(?:을|를)? ?(?:하는|받는|부과하는) 경우 (?:(?:가중(?:된)? ?)?(?:" + SANCTION + r"|(?:행정)?(?:처분|부과))(?:의)? ?)?적용 ?차수는 "
        r"(?:그 )?위반 ?행위 전 (?:" + SANCTION + r"|부과)? ?(?:의 )?(?:차수)?(?P<hi>[\[(](?:(?:(?P=w)|같은 목|제\d+호)에 따른 (?:가중처분 적용 )?|가중처분 적용 )기간(?: (?:내|안))?에 (?:" + SANCTION + r")(?:이|가) 둘 이상 있었던 "
        r"경우에는 높은 차수를 말한다[\])])?(?: ?차수)?의 다음 차수로 한다")
def _next(m):
    return _rec("repeat_count_basis", next="highest_prior_in_window_plus_1" if m["hi"] else "prior_plus_1",
                window_item=m["w"])


@clause(r"(?:다만,? )?적발(?:된)? ?날(?:로)?(?:부터)? ?(?:을 기준으로 )?(?:소급하여 )?(?P<n>\d+)(?P<u>년|개월)(?:이 되는 날)? ?(?:전|이전)에 (?:한|받은) "
        r"(?:" + SANCTION + r")(?:은|는) (?:가중(?:처분)?의 (?:적용 )?차수 (?:산정|계산|선정)(?: ?대상)?에서 제외한다|"
        r"위반 ?행위의 횟수를 (?:정|산정|계산)할 때(?:에)? (?:반영|산입|포함)하지 (?:않는다|아니한다))")
def _lookback(m):
    return _rec("exclusion", what="older disposition not counted",
                years=m["n"] if m["u"] == "년" else "", months=m["n"] if m["u"] == "개월" else "")


@clause(r"(?:다만,? )?(?:(?:위의 )?(?:행정)?처분(?: ?기준)?이 (?P<first>(?:경고|시정 ?명령|시정 ?권고|개선 ?명령|주의)(?: 또는 [가-힣 ]{2,12}명령)?)인 경우(?:에는)?|(?:제\d+호의 개별기준에 따른 )?(?P<first2>경고)를 할 때에는) (?P<n>\d+)(?P<u>개월|일) 이상의 기간을 정하여 "
        r"(?:(?:개선|시정|보완)(?:할 것을 알리고|을 명하고)|시정 또는 변경을 명하고),? 그 기간 (?:동안|내에|안에) (?:그 )?(?:위반 ?행위|위반 ?사항|위반 ?상태)(?:가|이) (?:개선|시정|보완)되지 (?:않으면|아니하면|않은 경우) "
        r"(?P<k>\d+)(?:차|회)(?:를)? 위반한 것으로 본다")
def _deemed(m):
    return _rec("repeat_count_basis", conditions=[{"mark": "", "text": m.group(0), "of": "inline"}],
                scope=m["first"] or m["first2"], deemed_count=m["k"], cure_min=m["n"] + m["u"])


@clause(r"(?:이 경우,? )?(?:" + SANCTION + r") ?기준(?:의)? ?적용(?:일)?(?:은|는) (?:같은|동일한) 위반 ?행위에 (?:대하여|대해|대한) (?:최초로|처음으로) (?:" + SANCTION + r")(?:을|를)? ?(?:한|받은) 날을 기준으로 (?:한다|적용한다)")
def _first(m):
    return _rec("repeat_count_basis", start="first_disposition")


# ---- discretion up and down
# the circumstances before the discretion: quoted whole as the condition, never a second statement or a number
_PRE = r"(?:(?!다만|다\. |수 있|수 없|하되|하며,|따르|상한|\d분의|범위)[^.])"
_GIVEN = (r"(?:(?P<actor>" + ACTOR + r") )?"
          r"(?P<lead>" + _PRE + r"*?(?:경우(?:에는|로서|에)?|때에는|고려하여|에 해당하는 사유),? )?")


def _ud(m, verb_text: str, frac: str, obj: str, cond: str = ""):
    kind = "aggravation" if re.search(UP, verb_text) else "reduction"
    return _rec(kind, "must" if verb_text.endswith("부과한다") else "may", scope=(m.groupdict().get("src") or ""),
                conditions=_quoted(cond), object=(obj or "").strip(), fraction=_frac(frac),
                actor=(m.groupdict().get("actor") or "").rstrip("은는"), mode="up_to" if frac else "unstated")


@clause(_GIVEN + SRC + r"(?P<obj>" + OBJ + r")(?:의)? ?(?P<frac>" + FRAC + r")(?:의)? ?(?:범위(?:에서|내에서| 안에서| 내에서)|범위를 (?:넘지|초과하지) (?:않는|아니하는) 범위에서)"
        r" (?:(?:그 )?(?:금액|기간|처분|과태료)(?:을|를) )?(?P<tail>(?:(?:줄여|늘려) (?:그 )?(?:금액을 )?부과할 수 있다|(?:줄여|늘려) 부과한다|(?:줄여|늘려) 처분할 수 있다|(?:줄일|늘릴) 수 있다|(?:감경|가중|경감)(?:하여)?(?: ?부과| ?처분)?할 수 있다))")
def _updown(m):
    r = _ud(m, m["tail"], m["frac"], m["obj"], m["lead"])
    r["grounds_announced"] = "다음" in (m["lead"] or "")
    return r


@clause(_GIVEN + SRC + r"(?P<obj>" + OBJ + r")(?:을|를) (?P<frac>)(?P<tail>(?:감경|가중|경감|감면)할 수 있다|(?:줄일|늘릴) 수 있다)")
def _updown_plain(m):
    r = _ud(m, m["tail"], "", m["obj"], m["lead"])
    r["grounds_announced"] = "다음" in (m["lead"] or "")
    return r


@clause(_GIVEN + SRC + r"(?P<obj>" + OBJ + r")(?:을|를) (?:(?P<frac>" + FRAC + r")(?:의)? 범위에서 )?"
        r"(?:(?:가중하거나 감경|감경하거나 가중)할 수 있다|(?:늘리거나 줄여|줄이거나 늘려) (?:부과)?할 수 있다|(?:늘리거나 줄일|줄이거나 늘릴) 수 있다)")
@clause(_GIVEN + SRC + r"(?:해당 )?(?P<obj>" + OBJ + r")(?:의)? (?P<frac>" + FRAC + r")(?:의)? ?범위(?:에서| 안에서| 내에서) "
        r"(?:(?:그 )?(?:금액|기간|처분|일수(?:\(日數\))?)(?:을|를) )?"
        r"(?:(?:가중하거나 감경|감경하거나 가중)할 수 있다|(?:늘리거나 줄여|줄이거나 늘려) (?:부과)?할 수 있다|(?:늘리거나 줄일|줄이거나 늘릴) 수 있다)")
def _both(m):
    out = [_rec(k, "may", scope=m["src"] or "", conditions=_quoted(m["lead"]), object=m["obj"],
                fraction=_frac(m["frac"] or ""), mode="up_to" if m["frac"] else "unstated")
           for k in ("aggravation", "reduction")]
    for r in out:
        r["grounds_announced"] = "다음" in (m["lead"] or "")
    return out


_VERB2 = r"(?P<tail>(?:(?:가중하거나 감경|감경하거나 가중)|감경|가중)할 수 있다|(?:늘리거나 줄일|줄이거나 늘릴|줄일|늘릴) 수 있다)"


def _after(m, obj: str):
    words = m["tail"]
    kinds = ("aggravation", "reduction") if re.search("거나", words) else \
        ("aggravation",) if re.search(UP, words) else ("reduction",)
    out = [_rec(k, "may", conditions=_quoted(m["lead"]), object=obj.strip(), fraction=_frac(m["frac"]), mode="up_to",
                actor=(m.groupdict().get("actor") or "").rstrip("은는"))
           for k in kinds]
    for r in out:
        r["grounds_announced"] = "다음" in (m["lead"] or "")
    return out


@clause(_GIVEN + r"(?:위반 ?행위에 해당하는 )?(?P<obj>" + OBJ + r")(?:의)? (?P<frac>" + FRAC + r")(?:의)? ?범위에서 " + SRC + r"(?P<obj2>" + OBJ + r")(?:을|를) " + _VERB2)
def _updown_after(m):
    return _after(m, m["obj2"])


@clause(_GIVEN + SRC + r"(?P<obj>" + OBJ + r")(?:을|를) (?:(?:그 )?처분 ?기준의 )?(?P<frac>" + FRAC + r")(?:의)? ?범위에서 " + _VERB2)
def _updown_before(m):
    return _after(m, m["obj"])


@clause(_GIVEN + SRC + r"(?P<obj>" + OBJ + r")(?:을|를) (?:감경 또는 면제|면제 또는 감경)하거나 (?P<frac>" + FRAC + r")(?:의)? 범위에서 (?:가중)할 수 있다")
def _waive_up(m):
    common = {"conditions": _quoted(m["lead"]), "object": m["obj"]}
    return [_rec("reduction", "may", mode="unstated", waiver="allowed", **common),
            _rec("aggravation", "may", mode="up_to", fraction=_frac(m["frac"]), **common)]


# a cancellation or closure that a lighter sanction takes the place of
_CANCEL = (r"(?:(?:등록|허가|지정|승인|인증|인정|면허|자격|인가|영업 ?등록|영업 ?허가) ?(?:의 )?(?:취소|말소)|영업 ?(?:소)? ?폐쇄|"
           r"(?:허가|승인|등록|지정) 또는 (?:허가|승인|등록|지정)의 취소|계약 ?해지|해임|업무의 폐지|사업 ?폐지|시설의 폐쇄|시설장의 교체|(?:영업장|영업소) ?폐쇄|폐업 ?명령|(?:영업소 ?)?폐쇄 ?명령|[가-힣]{2,8}(?:취소|말소)|폐쇄(?=인 경우))")
_DUR = r"\d+ ?(?:개월|일|년|월)"
_LIGHT = (r"(?:(?:(?P<a>" + _DUR + r") ?(?P<b1>이상|이하|이내)? ?(?:(?P<c>" + _DUR + r") ?(?P<b2>이하|이내) ?)?(?:의)? ?)?"
          r"(?P<what>(?:(?:업무|영업|사업|자격|운영|효력|직무)? ?[가-힣ㆍ]{0,8}?(?:정지|중지|제한|금지))"
          r"(?:(?: ?처분)?(?:, | 또는 )(?:[가-힣]{0,6} ?)?정지)*)"
          r"(?: ?처분)?(?: (?P<d>" + _DUR + r")(?: ?처분)?)?|(?P<words>시정 ?명령|시정 ?요구|경고|시설장의 교체))")


@clause(r"(?:(?:또한,? )?이 경우,? )?(?P<cond>" + _PRE + r"*?(?P<from>" + _CANCEL + r"(?:(?:, |ㆍ| 또는 | 및 )" + _CANCEL + r")*)"
        r"(?: ?처분)?(?:인 경우|의 경우|일 때|인 때))(?:에는)? " + _LIGHT + r"(?:으)?로 (?:감경|줄)(?:일 수 있다|할 수 있다)")
def _replace(m):
    p = {"from": m["from"], "to": m["words"] or _stops(m["what"])}
    if m["c"]:
        p.update(min=m["a"], max=m["c"], mode="range") if m["b1"] == "이상" else p.update(mode="unread")
    elif m["a"]:
        p.update(value=m["a"], mode={"이상": "at_least", "이하": "up_to", "이내": "up_to", None: "exact"}[m["b1"]])
        if m["b1"] == "이상":
            p["upper"] = "not stated"
    elif m["d"]:
        p.update(value=m["d"], mode="exact")
    else:
        p["mode"] = "replace"
    for k in ("value", "min", "max"):                  # "3월" is three months
        if k in p:
            p[k] = re.sub(r"(\d+) ?월$", r"\1개월", p[k])
    if m["what"] and not (m["a"] or m["d"]):
        return None                                       # a suspension without a period states no amount
    cond = m["cond"].strip()
    names = [x.strip() for x in re.split(r", |ㆍ| 또는 | 및 ", m["from"])]
    if len(names) == 1 or not all(x.endswith(("취소", "말소", "폐쇄", "해임", "해지", "폐지", "교체")) for x in names):
        names = [m["from"]]
    elif re.fullmatch(r"(?:그 (?:행정 ?)?처분(?: ?기준)?이 |(?:행정 ?)?처분(?: ?기준)?이 )?" + re.escape(m["from"]) + r"(?: ?처분)?인 경우", cond):
        cond = ""                             # the words only name the dispositions, which `from` states
    return [_rec("replacement", "may", conditions=_quoted(cond), **{**p, "from": x}) for x in names]


@clause(_GIVEN + SRC + r"(?P<obj>" + OBJ + r")(?:의) (?P<frac>" + FRAC + r")까지 (?:(?:그 )?(?:금액|기간|처분)(?:을|를) )?(?P<tail>(?:가중|감경|경감)(?:한다|할 수 있다)|(?:늘릴|줄일) 수 있다|(?:늘려|줄여) (?:처분|부과)(?:한다|할 수 있다))")
def _upto(m):
    r = _ud(m, m["tail"], m["frac"], m["obj"], m["lead"])
    r["modality"] = "may" if m["tail"].endswith("있다") else "must"
    r["grounds_announced"] = "다음" in (m["lead"] or "")
    return r


@clause(r"(?:(?P<actor>" + ACTOR + r") )?(?P<cond>" + _PRE + r"*?경우(?:에는)?) (?:(?P<only>\d+차 위반(?:의 경우)?)에 한정하여 )?(?:개별 ?기준의 |그 )?"
        r"(?P<from>(?:업무|영업|자격|사업) ?정지(?: ?처분)?)(?:을|를)? ?(?:갈음하여|대신하여) (?P<to>시정 ?조치|시정 ?명령|경고)(?:를|을)? ?(?:명할|할) 수 있다")
def _replace_suspension(m):
    return _rec("replacement", "may", conditions=_quoted(m["cond"]) + _quoted(m["only"]), mode="replace",
                **{"from": _stops(m["from"]), "to": m["to"]})


@clause(r"(?:이 경우,? )?(?:적용 ?)?기준일은 (?:같은|동일한) 위반 ?(?:행위|사항)에 대한 (?:행정)?처분일과 (?:그 (?:행정)?처분 ?후 )?(?:다시 )?(?:재)?적발일(?:을 기준으로 한다|로 한다)")
def _basis_days(m):
    return _rec("repeat_count_basis", start="disposition", end="detected_again")


@clause(r"(?:이 경우,? )?(?P<cond>(?:업무|영업|사업|자격) ?정지 ?처분)은 (?:그 )?처분 ?기준의 (?P<frac>" + FRAC + r")(?:의)? 범위에서 "
        r"(?P<tail>감경할 수 있다|줄일 수 있다)")
def _down_stop(m):
    return _rec("reduction", "may", conditions=_quoted(m["cond"]), object="처분 기준", fraction=_frac(m["frac"]),
                mode="up_to")


# ---- limits
@clause(r"(?:다만,? )?(?:(?:과태료|과징금)(?: 금액)?(?:을|를) )?(?:(?:늘려|가중하여) ?(?:부과|처분)?하는 경우(?:에도|라도)?|(?:늘리|가중하)(?:는|더라도)(?: 경우(?:에도|라도)?)?|이 경우(?:에도)?|(?:늘릴|가중할) 사유가 (?:여러 개|둘 이상) 있는 경우라도),? "
        r"(?:(?:그 )?(?:과태료|과징금|업무 ?정지|영업 ?정지)?(?:의)? ?(?:총 ?)?(?:금액|기간|액)(?:은|는) )?(?P<ref>" + REF + r")(?:에 ?따른|에서 정한) "
        r"(?P<what>" + OBJ + r"(?:의)?) ?(?:상한|최고 ?한도|최고액)(?:액)?(?:을|를) (?:넘을|초과할) 수 없다")
@clause(r"(?:다만,? )(?:(?:그 )?(?:과태료|과징금)(?:의)?(?: ?총)?(?: ?금액| ?액)?(?:은|는) )?(?P<ref>" + REF + r")(?:에 ?따른|에서 정한) (?P<what>" + OBJ + r"(?:의)?) ?(?:상한|최고 ?한도|최고액)(?:액)?(?:을|를) (?:넘을|초과할) 수 없다")
def _cap_ref(m):
    return _rec("cap", limit={"kind": "statutory_maximum", "ref": m["ref"]}, object=m["what"].removesuffix("의"),
                ref=m["ref"])


@clause(r"(?:다만,? |이 경우,? )?(?:그 )?(?P<what>(?:가중된|가중한|합산한|더한) ?(?:처분 ?)?기간)(?:은|는) 각 ?(?:위반 ?행위(?:별)? )?(?:각 )?처분 ?기준을 (?:합산한|합한|더한) 기간(?:과| 또는| 및) (?P<v>\d+(?:개월|년|일))(?:을|를) (?:넘을|초과할) 수 없다")
def _cap_two(m):
    return [_rec("cap", object=m["what"], value="sum of the separate standards", limit={"kind": "sum_of_parts"}),
            _rec("cap", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})]


@clause(r"(?:다만,? |이 경우,? )?(?:(?:늘려|가중하여) ?(?:부과|처분)?하는 경우(?:에도|라도)?,? |(?:(?:그 )?(?:(?:업무|영업|자격|사업)? ?정지 ?(?:처분)? ?(?:기간)?|기간)(?:을|를) )?(?:늘리|가중하|가산하)는 경우(?:에도)?,? )?(?:그 )?(?:각 처분 ?기준을 (?:합산한|합한) )?(?P<what>총 ?(?:(?:업무|영업) ?정지 ?|제한 ?)?기간|(?:(?:가중(?:된|한) ?기간을 )?합산한 )?최종 (?:입찰 ?참가 ?자격 )?제한 ?기간|(?:업무|영업|사업) ?정지의 총 ?기간|(?:그 )?늘린 기간을 합산한 기간|가중(?:된|한) (?:처분|업무 ?정지|영업 ?정지)? ?기간|더한 (?:처분 ?)?기간|(?:(?:가중한 기간|처분)을 )?합산한 기간|(?:총 )?(?:과태료|과징금|업무 ?정지|영업 ?정지|사업 ?정지|효력 ?정지|자격 ?정지|운영 ?정지|조업 ?정지|운행 ?정지|사용 ?정지|처분)? ?(?:총 )?(?:합산 )?(?:금액|기간|액))(?:은|는|이) "
        r"(?P<v>(?:\d[\d,]*(?:억|천|백|만)* ?){1,3}원|\d+(?:개월|년|일))(?:을|를) (?:넘을|초과할) 수 없다")
def _cap_fixed(m):
    return _rec("cap", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:다만,? |이 경우,? )?(?:(?:가중|늘리)(?:하)?는 경우(?:에도|라도)? )?(?:각 )?(?:위반 ?행위(?:에 대한|별) )?(?:처분 ?기준(?:일수)?|부과 ?금액|과태료 ?금액|과징금 ?금액)(?:을|를) (?:합산한|합한|더한) (?P<what>기간|금액)(?:을|를) (?:넘을|초과할) 수 없다")
def _cap_sum(m):
    return _rec("cap", object=m["what"], value="sum of the separate standards", limit={"kind": "sum_of_parts"})


@clause(r"(?:다만,? |이 경우,? )?(?:(?:줄여|감경하여) ?(?:부과|처분)?하는 경우(?:에도)?,? )?(?:그 )?(?P<what>(?:과태료|과징금|업무 ?정지|영업 ?정지)? ?(?:금액|기간|액))(?:은|는) "
        r"(?P<v>(?:\d[\d,]*(?:억|천|백|만)* ?){1,3}원|\d+(?:개월|년|일)) 미만(?:으로 (?:할|줄일|감경할) 수 없다|이 될 수 없다)")
def _floor(m):
    return _rec("floor", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:(?P<cond>" + COND + r") )?(?P<what>과태료|과징금)(?: ?산정)? ?(?:금액|액)(?:이|은) (?P<over>(?:\d[\d,]*(?:억|천|백|만)* ?){1,3}원)(?:을|를) (?:초과하는|넘는) 경우(?:에는)? "
        r"(?P<v>(?:\d[\d,]*(?:억|천|백|만)* ?){1,3}원)(?:으로 한다|을 부과한다|로 한다)")
def _cap_over(m):
    return _rec("cap", object=m["what"], value=m["v"], when_over=m["over"], conditions=_quoted(m["cond"]),
                limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:다만,? )?(?:(?:(?:과태료|과징금)(?:을|를) )?(?:(?:감경|줄여 부과할|감경할) ?사유가|(?:과태료|과징금) 금액을 줄일 수 있는 사유가) "
        r"(?:여러 개|둘 이상)(?: ?있는|인) 경우(?:라도|에도) )?(?:감경(?:의)?|줄일 수 있는) ?범위는 "
        r"(?:(?:제\d+호(?:의 개별 ?기준)?에 따른 )?(?P<obj>" + OBJ + r")(?:의)? )?(?P<frac>" + FRAC + r")(?:을|를) (?:넘을|초과할) 수 없다")
@clause(r"(?:이 경우,? )?감경 사유를 여러 개 적용하는 경우에도 총 ?감경액은 (?P<obj>그 (?:과태료|과징금) 금액)의 (?P<frac>" + FRAC + r")(?:을|를) (?:넘을|초과할) 수 없다")
def _cap_down(m):
    return _rec("cap", object=m["obj"] or "reduction", value=_frac(m["frac"]) + " of the standard reduction",
                limit={"kind": "reduction_at_most", "value": _frac(m["frac"])})


@clause(r"(?:다만,? )?(?P<what>(?:과태료|과징금)(?:의)? ?(?:총액|금액))(?:은|는) (?P<ref>" + REF + r")에 ?따른 금액을 (?:초과할|넘을) 수 없다")
def _cap_amount(m):
    return _rec("cap", object=m["what"], ref=m["ref"], limit={"kind": "statutory_maximum", "ref": m["ref"]})


@clause(r"(?:다만,? )?(?:가중하는|늘리는) 경우에도 (?P<v>\d+(?:개월|년|일))(?:을|를) (?:넘을|초과할) 수 없다")
def _cap_period(m):
    return _rec("cap", object="period", value=m["v"], limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:이 경우,? )?그 최대 ?기간은 (?P<v>\d+(?:개월|년|일))로 한다")
def _cap_longest(m):
    return _rec("cap", object="period", value=m["v"], limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:다만,? )?둘 이상의 (?:행정)?처분 ?기준이 모두 (?P<s>" + _STOPS + r")(?: ?처분)?인 경우(?:에는)? (?:가장 )?(?:무거운|중한) 처분 ?기준에 나머지 (?:각각의 )?처분 ?기준의 (?P<frac>" + FRAC + r")(?:의)?(?: 범위에서)? ?(?:을 |를 )?(?:가중한다|가중할 수 있다|더하여 (?:처분|부과)(?:한다|할 수 있다))")
def _add_others(m):
    return _rec("aggravation", "may" if m.group(0).endswith("있다") else "must", scope=f"several violations all {_stops(m['s'])}",
                object="heaviest standard", fraction=_frac(m["frac"]), fraction_of="each other standard",
                mode="up_to" if m.group(0).endswith("있다") else "add_within" if "범위에서" in m.group(0) else "add")


# ---- several violations
_HEAVY = r"(?:(?:가장 )?(?:무거운|중한))"
_TIE = r"(?:\([^()]*(?:(?:하나의 [^()]*(?:말한다|한다)|그 처분 ?기준을 말한다)(?:\. 이하[^()]*같다)?|이하[^()]*한다)\))?"
_SEVERAL = (r"(?:(?:(?:위반 ?(?:행위|사항)가|위반 ?사항이|위반한 행위가) (?:둘|2|두) ?(?:(?:가지|개) )?이상(?:인 ?(?:경우|때)|이면|일 ?(?:경우|때))|"
            r"(?:처분대상자가 )?(?:둘|2) ?이상의 위반 ?행위를 한 (?:경우|때)|동시에 (?:둘|2) ?이상의 위반 ?행위가 있는 (?:경우|때))(?:로서|로써|에는|에)?,? ?"
            r"(?:(?P<differ>(?:그에 (?:해당|따)(?:하|른)는? )?(?:각각의 |각 )?(?:행정|지급제한 |입찰제한 |명령|조치 )?(?:처분|부과)? ?기준(?: 또는 과징금 ?부과 ?기준)?이 (?:각각 )?(?:서로 )?(?:다른|다를) ?(?:경우|때)(?:에는|에)?,? ?))?)")


@clause(r"(?:(?P<at>적발 ?당시를 기준으로) )?(?:부과권자가 (?:과태료|과징금)의 금액을 정할 때 )?(?:" + _SEVERAL + r"|하나의 위반 ?행위가 (?:둘|2) ?이상의 (?:(?:행정)?(?:처분|부과)|과태료 부과|조치)? ?기준에 (?:(?:해당하는|해당될) ?(?:경우|때)(?:에는|에)?|해당하면),? |하나의 위반 ?행위가 (?:둘|2) ?이상의 (?:과태료 부과 ?대상에 해당하는|규정에 따라 과태료 부과 ?대상이 되는) 경우(?:에는)?,? |(?:하나의 )?위반 ?행위에 대한 (?:행정)?(?:처분|부과) ?기준이 (?:둘|2) ?이상인 경우(?:에는)?,? |하나의 (?:위반 ?)?행위가 (?:둘|2) ?이상의 위반 ?행위에 해당하는 경우(?:에는)?,? )"
        r"(?:그 ?중(?:에서)? )?(?:(?P<h>" + _HEAVY + r")|(?P<big>금액이 (?:가장 )?(?:큰|많은))) ?(?:행정)? ?(?:(?:(?:과태료|과징금)의? |지급제한 |입찰제한 |명령 ?|조치 )? ?(?:처분|부과)? ?(?:기준(?: 또는 과징금 ?부과 ?기준)?|금액)|처분(?=에 따))(?:에)?" + _TIE +
        r"(?:(?:을|를)? ?(?:에 )?(?:따른다|따르(?:고|며|되)|따라 (?:처분한다|부과한다|처분하(?:고|며|되))|적용(?:한다|하(?:고|며|되))|의(?:한다|하(?:여 처분한다|고|며|되)))|을 기준으로 한다|만을 부과한다)")
def _heaviest(m):
    return _rec("heaviest", scope="several violations", conditions=_quoted(m["at"]) + _quoted(m["differ"]),
                by="largest amount" if m["big"] else "heaviest standard")




@clause(r"(?:다만,? |이 경우,? )?(?:둘 이상의 (?:각 )?(?:행정)?(?:처분|부과)? ?기준이|(?:각각의|각) (?:처분|부과) ?기준이|처분 ?기준이) (?:모두 |동일한 |같은 )?(?P<s>" + _STOPS + r")(?:\((?P<incl>(?:[^()]|\([^()]*\))*?포함한다)\))?(?:인|일) ?(?:경우|때)(?:에는)?,? "
        r"(?:각(?:각의)? )?(?:처분 ?기준|처분 ?기간)(?:을|를) (?:합산한|합한|더한) (?:기간|범위)(?:을|를)? ?(?:넘지|초과하지) (?:않는|아니하는) 범위에서,? "
        r"(?:가장 )?(?:무거운|중한) ?처분 ?기준(?:에|의|을) (?:(?:그|(?P<others>각각 나머지|나머지 각각의)) 처분 ?기준의 )?(?P<frac>" + FRAC + r")(?:의)?(?: 범위에서| 범위까지|까지)?,? ?(?:을 )?(?:(?:가중|늘려)(?:하여)?(?: 처분)?(?:한다|할 수 있다)|(?:늘릴|가중할) 수 있다)")
def _agg_stop(m):
    may = m.group(0).endswith("있다")
    out = [_rec("aggravation", "may" if may else "must", scope=f"several violations all {_stops(m['s'])}",
                 object="heaviest standard", fraction=_frac(m["frac"]),
                 fraction_of="each other standard" if m["others"] else "heaviest standard",
                 mode="up_to" if may else "add_within" if "범위에서" in m.group(0)[m.end("frac") - m.start():] or
                 "까지" in m.group(0)[m.end("frac") - m.start():] else "add"),
            _rec("cap", scope=f"several violations all {_stops(m['s'])}", value="sum of the separate standards",
                 limit={"kind": "sum_of_parts"})]
    if m["incl"]:
        out[0]["params"]["includes"] = m["incl"]
    return out


@clause(r"(?:다만,? |이 경우,? )?(?:둘 이상(?:의 (?:행정)?처분 ?기준)?이|(?:각각의|각) 처분 ?기준이|처분 ?기준이|각 위반 ?행위에 대한 처분 ?기준이)? ?(?:모두 |동일한 |같은 )?(?P<s>" + _STOPS + r")(?:인|일) ?(?:경우|때)(?:에는)?,? "
        r"(?:그 ?중 )?(?:가장 )?(?:무거운|중한) ?처분(?: ?기준(?: ?일수)?)?(?:의|에) (?P<frac>" + FRAC + r")(?:의)?(?:까지| 범위에서| 범위까지) (?:(?:가중|늘려)(?:하여)? ?(?:처분)?할 수 있(?:되|다)|(?:늘릴|가중할) 수 있(?:되|다)|가중한다|(?P<within>가중하되, 각 처분 ?기준(?: ?일수)?(?:을|를) (?:합산한|합한) 기간을 초과할 수 없다))")
def _agg_stop2(m):
    scope = f"several violations all {_stops(m['s'])}"
    must = m.group(0).endswith("가중한다") or bool(m["within"])
    out = [_rec("aggravation", "must" if must else "may", scope=scope, object="heaviest standard",
                fraction=_frac(m["frac"]), mode="add_within" if m["within"] else "up_to")]
    if m["within"]:
        out.append(_rec("cap", scope=scope, value="sum of the separate standards", limit={"kind": "sum_of_parts"}))
    return out


@clause(r"(?:이 경우 )?(?:가장 )?(?:무거운|중한) ?(?:처분|부과) ?기준의 (?P<frac>" + FRAC + r")(?:까지| 범위에서) (?:(?:늘릴|가중할) 수 있다|(?:늘려|가중하여) ?(?:처분|부과)?할 수 있다)")
def _agg_heavy(m):
    return _rec("aggravation", "may", scope="several violations", object="heaviest standard",
                fraction=_frac(m["frac"]), mode="up_to")


@clause(r"(?:다만,? )?(?:둘 이상의 )?처분 ?기준이 모두 (?P<s>" + _STOPS + r")인 경우(?:에는)? (?:그 )?(?:정지 ?)?기간을 합산한다")
def _sum_stops(m):
    return _rec("sum_of_several", scope=f"several violations all {_stops(m['s'])}", mode="periods summed")


# the suspensions of one kind are added up, up to a ceiling, in one clause
@clause(r"(?:둘 이상의 )?처분 ?기준이 (?:모두 |같은 )?(?P<s>" + _STOPS + r")인 경우(?:에는)? 각 처분 ?기준을 (?:합산한|합한) 기간 동안 (?:(?P=s)|영업)(?:을|를) (?:정지)?하되,? (?P<v>\d+(?:개월|년|일))(?:을|를) (?:초과할|넘을) 수 없다")
def _sum_stops_capped(m):
    scope = f"several violations all {_stops(m['s'])}"
    return [_rec("sum_of_several", scope=scope, mode="periods summed"),
            _rec("cap", scope=scope, value=m["v"], limit={"kind": "fixed", "value": m["v"]})]


# connected violations of one matter: only the heaviest, and "do not add or raise" (`rules_forms.hold_apart`)
@clause(r"(?:다만,? )?(?P<case>위반 ?내용이 인과 ?관계에 있[^.]*?적용할 수 있을 (?:때|경우))(?:에는|에)? 그 ?중 (?:가장 )?(?:무거운|중한) (?:행정)?처분만 (?:적용)하고,? 합산ㆍ가중하여 처분하지 (?:아니한다|않는다)")
def _connected(m):
    return _rec("heaviest", scope="several violations", conditions=_quoted(m["case"]), by="heaviest standard",
                alone="yes")


# two kinds of damage of one case, for the disposition of one row
@clause(r"위 표의 (?P<item>제\d+호)에 따른 (?P<x>[가-힣]+?)정지 ?처분을 하는 경우 (?P<when>[^,.]*?같이 발생한 경우)에는 해당 (?P=x)정지 ?기간을 합산하여 처분하되,? 합산하는 경우에도 (?P=x)정지 ?기간은 (?P<v>\d+(?:개월|년|일))을 초과할 수 없다")
def _damage_sum(m):
    held = [{"mark": "", "text": m["item"], "of": "items"}] + _quoted(m["when"])
    scope = "two kinds of damage of one case"
    return [_rec("sum_of_several", scope=scope, conditions=held, mode="summed"),
            _rec("cap", scope=scope, conditions=held, value=m["v"], limit={"kind": "fixed", "value": m["v"]})]


@clause(r"(?:비고: ?)?위 표 (?P<item>[가-힣]목)에 따라 부과할 수 있는 (?P<what>과태료|과징금)의 최고 ?한도액은 (?P<v>\d[\d,]*[억천백만 ]*원)으로 한다")
def _cap_item(m):
    return _rec("cap", conditions=[{"mark": "", "text": m["item"], "of": "items"}], object=m["what"], value=m["v"],
                limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?P<what>[가-힣]+채권)의 최저 ?(?:매입 )?금액은 (?P<v>\d[\d,]*[억천백만 ]*원)으로 한다")
def _floor_bond(m):
    return _rec("floor", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:점용료|사용료)는 1원 단위까지 산정하되,? 그 산정한 금액 중 (?P<v>\d+원) 미만은 버린다")
def _cut_below(m):
    return _rec("rounding", below=m["v"], mode="down")


# remainders of a unit, rounded half up: both sides of the half are stated
@clause(r"(?:이 경우 )?(?P<h>[\d,]+원) 미만은 버리고,? (?P=h) 이상은 (?P<v>[\d,]*[천만]원)으로 올린다")
def _half_up_unit(m):
    half = int(m["h"].removesuffix("원").replace(",", ""))
    unit = int(m["v"].removesuffix("원").removesuffix("천").removesuffix("만").replace(",", "") or 1) \
        * (1000 if "천" in m["v"] else 10000)
    if unit != 2 * half:
        return None
    r = _rec("rounding", below=m["v"], mode="half_up", half=m["h"])
    if "단수" not in m.string:
        r["note"] = "the sentence does not say 단수 (the remainder of a unit) of what is below the half"
    return r


# a ceiling of a statute, with the other provisions it is borrowed by named in brackets
@clause(r"(?:다만,? )?(?P<ref>" + REF + r")에 ?따른 (?P<what>(?:과태료|과징금)? ?금액)\((?:[^()]|\([^()]*\))*?말한다\)의 상한을 (?:넘을|초과할) 수 없다")
def _cap_ref_borrowed(m):
    return _rec("cap", limit={"kind": "statutory_maximum", "ref": m["ref"]}, object=m["what"], ref=m["ref"])


@clause(_SEVERAL + r"(?:에는 )?(?:각 ?(?:각의 )?)?(?:과태료|과징금|부과 ?금액)(?:을|를)? ?(?:합산|합한 금액을)(?:하여)? ?(?:부과)?한다")
@clause(_SEVERAL + r"(?:에는 )?(?:(?:각 위반 ?(?:행위|사항)에 따라 )?각각(?:의 (?:처분|부과) ?기준에 따라)?|위반 ?행위마다(?: 각각)?) ?(?:처분|부과)(?:한다|하며|하여야 한다)")
def _sum(m):
    return _rec("sum_of_several", scope="several violations",
                mode="summed" if re.search("합산|합한", m.group(0)) else "imposed separately")


@clause(_SEVERAL + r"(?:에는 )?(?:제\d+호에 따른 )?(?:과태료|과징금|부과)? ?금액이 (?:가장 )?(?:높은|큰|많은) (?:위반 ?행위를 기준으로|(?:과태료|과징금)를?을?) ?(?:부과한다)")
def _highest(m):
    return _rec("heaviest", scope="several violations", conditions=_quoted(m["differ"]), by="largest amount")


# ---- exceptions of the sentence before
@clause(r"다만,? (?P<cond>(?:(?:과태료|과징금)(?:을|를) (?:체납|미납)하고 있는|(?:과태료|과징금)(?:을|를) 체납한) ?(?:위반 ?행위자|자|경우)?)"
        r"(?:(?:에 대(?:해서|하여)는|의 경우에는|의 경우는|에게는|에는|인 경우에는|의 경우|은|는)? ?)"
        r"(?:그렇지 않다|그러하지 아니하다|그러하지 않다|(?:그 금액을 )?(?:감경할|줄일|줄여 부과할) 수 없다|(?:이를 )?적용하지 (?:아니한다|않는다))")
def _arrears(m):
    r = _rec("exclusion", what="no reduction", conditions=_quoted(m["cond"]))
    r["needs"] = "reduction"
    return r


@clause(r"(?:다만,? )?(?P<w>(?:[" + _HANGUL + r"]목|제\d+호)(?: ?(?:및|ㆍ|,) ?[" + _HANGUL + r"]목)*)(?: 본문| 단서| 전단| 후단)?에 따른 (?P<k>감경|가중|경감)(?:과|과는|을|를)? (?:중복(?:하여)?|함께) 적용(?:하지 (?:않는다|아니한다)|할 수 없다)")
def _nodouble(m):
    return _rec("exclusion", what=f"not combined with the {'reduction' if m['k'] != '가중' else 'aggravation'} of {m['w']}",
                with_item=m["w"])


@clause(r"(?P<cond>" + _SUBJECT + r")(?:은|는) (?:위 표의 )?(?:처분|부과) ?대상에서 제외한다")
def _off(m):
    return _rec("exclusion", what="not subject to the table", conditions=_quoted(m["cond"]))


# ---- units, rounding, additions, formulas, references
@clause(r"(?:이 경우,? )?(?P<u>1개월|1일|1년)이 (?:되지 (?:않는|아니하는)|안 ?되는) (?:잔여 ?일수|기간|끝수)(?:은|는) (?P<what>[^.,]{0,20}?)에 산입하지 (?:않는다|아니한다)")
def _leftover(m):
    return _rec("rounding", scope=m["what"], below=m["u"], mode="down")


@clause(r"(?:이 (?:표|기준)에서 |위 표의 |(?:(?:법|영) ?)?" + REF + r"에 따른 )?(?:\"|“)?(?P<what>(?:업무|영업|자격|사업|효력|지정|운영|조업|사용|금지|제한)? ?(?:정지|금지|제한)? ?(?:처분)? ?(?:기간(?:의)? )?)?1(?:개)?월(?:\"|”)?(?:은|이란) (?P<n>30)일(?:을 기준으로 (?:한다|산정한다|계산한다)|로 (?:본다|한다|계산한다|산정한다)|을 말한다)")
def _month(m):
    return _rec("unit_conversion", scope=(m["what"] or "").strip(), month_days=m["n"])


@clause(r"(?:다만, )?(?:(?:이 경우 )?(?P<what>[^.,]{0,60}?(?:산정|산출|계산)(?:한|된)? ?(?:결과|금액|기간|값|점수|액)?[^.,]{0,30}?))?(?:에 )?(?:(?P<u>\d[\d,]*(?:만|천)?원|[만천백십]원|1원|원|1일|1개월|1점|1년)) 미만(?:의 (?:끝수|금액|단수|일수)?(?:가|는|은|이)? ?(?:있는 경우(?:에는)?)?|은|는|이면)? ?(?:이를 )?(?P<op>버린다|버리고 계산한다|절사한다|절상한다|반올림한다|올려 계산한다)")
def _round_unit(m):
    unit = "1" + m["u"] if m["u"][0] in "만천백십" else m["u"]        # "천원 미만" is below 1,000 won, not below a won
    return _rec("rounding", scope=(m["what"] or "").strip(), below=unit,
                mode={"버": "down", "절사": "down", "절상": "up", "올": "up", "반": "half_up"}.get(
                    m["op"][:2] if m["op"].startswith("절") else m["op"][:1], "down"))


@clause(r"(?:(?P<what>[^.,]{0,80}?(?:경우(?:에는)?|때(?:에는)?)) )?(?:(?:그 )?소수점(?: 이하)?(?: (?P<pos>첫째|둘째|셋째) ?자리)?(?: 이하)?(?:의 (?:수|값|숫자))?(?:는|은|를|에서)?) (?:이를 )?(?P<op>버린다|절사한다|반올림한다|올림한다|버리고 계산한다)")
def _round_point(m):
    op = m["op"]
    return _rec("rounding", scope=(m["what"] or "").strip(), below="decimal point", position=m["pos"] or "",
                mode="half_up" if op.startswith("반") else "up" if op.startswith("올") else "down")


@clause(r"(?:(?P<cond>" + COND + r"(?:경우(?:에는)?|때(?:에는)?|때마다)),? )?(?:(?:초과(?:하는)? )?(?P<n>\d[\d,]*(?:\.\d+)?) ?(?P<u>[가-힣㎡㎥㎞㎏a-zA-Z]{1,8}?)(?:마다|당|을 초과할 때마다|을 초과하는 매)) "
        r"(?P<amt>\d[\d,]*(?:만|천)? ?원|\d+점)(?:씩)?(?:을|를)? ?(?:가산|추가|더)(?:한다|하여 (?:받는다|납부한다|산정한다)|하여야 한다|한 금액으로 한다)")
def _per_unit(m):
    return _rec("per_unit_addition", conditions=_quoted(m["cond"]), per=m["n"], unit=m["u"], add=m["amt"])


@clause(r"(?P<what>(?:(?:[가-힣]목(?:부터 [가-힣]목까지)?의 규정에 따라 )?(?:가중(?:하거나)? ?(?:또는 )?감경 ?(?:처분)?|감경 ?(?:또는 )?가중 ?(?:처분)?)"
        r"(?:하려는|하는) 경우 )?(?:그 )?(?:업무|영업|자격|사업)? ?정지 ?(?:처분)? ?기간을 (?:산정|계산)할 때) (?P<u>1일) 미만은 "
        r"(?:(?:처분 ?|정지 ?)?기간에서 제외한다|(?:처분 ?|정지 ?)?기간에 산입하지 (?:않는다|아니한다)|버린다)")
def _round_days(m):
    return _rec("rounding", scope=m["what"], below=m["u"], mode="down")


@clause(r"(?:이 경우,? )?(?P<cond>(?:그 )?(?:행정 ?)?처분(?: ?기준)?이 " + _STOPS + r"(?:인 경우|일 때)(?:에는)?) (?:그 )?(?P<frac>" + FRAC +
        r")(?:의)? 범위에서 (?P<tail>(?:가중하거나 감경|감경하거나 가중|감경|가중)할 수 있다|(?:줄이거나 늘릴|늘리거나 줄일|줄일|늘릴) 수 있다)")
def _stop_no_object(m):
    kinds = ("aggravation", "reduction") if "거나" in m["tail"] else \
        ("aggravation",) if re.search(UP, m["tail"]) else ("reduction",)
    return [_rec(k, "may", conditions=_quoted(m["cond"]), fraction=_frac(m["frac"]), mode="up_to") for k in kinds]


# the two factors are told apart only after a noun that can be counted: "... 기간에 ... 을 곱하여"
@clause(r"(?P<what>(?:(?!다만|을 부과하)[^.,])*?(?:과징금|과태료|수수료|사용료|점용료|부담금|금액))(?:은|는) "
        r"(?P<a>(?:(?!다만)[^.,])+?(?:기간|일수|물량|수량|면적|가격|금액|횟수|중량)(?:\([^()]*\))?)에 (?P<b>(?:(?!다만)[^.,])+?)(?:을|를) "
        r"곱(?:하여 (?:산정|산출|계산)(?:한다|한 금액으로 한다)|하여 얻은 금액으로 한다|한 금액(?:으로 한다|을 말한다))")
def _formula(m):
    return _rec("proportional_formula", scope=m["what"], factor_a=m["a"], factor_b=m["b"])


@clause(r"(?P<what>(?:(?!다만|하되|하며|하고,|되,|수 있|따르|준용|적용하)[^.])*?)(?:에 관하여는|에 대해서는|에 대하여는|은|는) (?P<ref>" + REF + r"(?: ?\[?별표(?: ?\d+)?(?:의 ?\d+)?\]?(?: 제\d+호)?)?)(?:을 준용한다|의 예에 따른다|에 따른다|에서 정하는 바에 따른다|을 따른다)")
def _reference(m):
    if re.search(r"(?:기준|처분) ?기준(?:이|은)|둘 이상", m["what"]):
        return None
    return _rec("reference", scope=m["what"], ref=m["ref"])


# ---- the heaviest standard raised, with its ceilings, as one sentence -------------------------------------------
_N = r"\d+(?:개월|년|일)"
_PER = r"(?:처분 ?기준(?:일수)?|처분 ?기간|(?:업무|영업|자격|사업|효력|조업)? ?정지 ?(?:처분 ?)?기간)"
_SUMMED = r"각(?:각의|각)? ?(?:위반 ?행위(?:별)? ?)?(?:" + _PER + r")(?:을|를) ?(?:합산한|합한|더한)"
_NOT_OVER = r"(?:넘지|초과하지) ?(?:않는|아니하는|아니한)"
_WITHIN = r"(?: ?(?:에서|내에서|안에서| 내에서| 안에서))?"
# the kinds of suspension the corpus names; a kind outside this list leaves the sentence unread
_KIND = (r"(?:(?:(?:업무|영업|자격|사업|효력|조업|면허|운영|운행|운항|기능|검사업무|시험ㆍ검사업무|병성감정 업무|인증업무|인증|인정|인증사용|"
         r"표시 사용|인증표시 사용|사용|공사|사육|지원|업무의|사업의|광업|유류세 보조금 지급|재정지원) ?)?(?:일부 ?|전부 ?)?(?:정지|중지|제한|중단|금지))")
_KINDS = _KIND + r"(?: ?처분)?(?:(?:, | 또는 |과 |와 |이거나 )" + _KIND + r"(?: ?처분)?)*"
_STANDARDS = (r"(?:(?:그 )?(?:둘|2|두 가지) ?이상의 (?:(?:각 )?(?:행정)?(?:처분)? ?기준|위반 ?행위에 대한 (?:행정)?처분 ?기준|(?:행정)?처분)이|"
              r"(?:각각의|각) (?:처분 ?)?기준이|(?:그(?:에 대한)? )?처분 ?기준이)")
_SEVERAL_IN = (r"(?:(?:위반 ?(?:행위가|사항이) (?:둘|2) ?(?:개 )?이상인 경우(?:로서)?|"
              r"동시에 (?:둘|2) ?이상의 위반 ?행위가 있는 경우(?:에는)?),? )")
# where the heaviest standard is named, and what the fraction is taken of
_HEAVIEST = (r"(?:그 ?중 )?(?:가장 )?(?:무거운|중한|긴) ?(?:(?:행정)?처분(?:의)? ?(?:(?:업무|영업|사업|자격)? ?정지 ?)?"
             r"(?:기[준분](?:일수)?|기간)?|정지 ?처분 ?(?:기[준분]|기간)|부과 ?기준|(?:(?:참여|등록|허가|입찰 ?참가) ?)?제한 ?(?:처분 ?)?(?:기[준분]|기간)|긴 (?:(?:등록|허가) ?제한 ?)?기간)")
_OTHERS = (r"(?:각각 ?나머지|나머지 ?각각의?|각각의 나머지|나머지 ?각|나머지)"
           r"(?: (?:(?:행정)?처분(?:의)?|(?:(?:업무|영업|사업|자격)? ?정지 ?|(?:(?:참여|등록|허가|입찰 ?참가) ?)?제한 ?)?(?:처분 ?)?(?:기[준분]|기간)(?:의)?)){0,3}")
_RAISE = (r"(?:(?:(?:그 )?(?:기간|처분 ?기간|처분 ?기준|부과 ?금액)(?:을|를) )?"
          r"(?:더하여 (?:처분|가중)(?:한다|하며|하되|할 수 있(?:다|되|으며|으나))|"
          r"(?:가중|늘려)(?:하여)? ?(?:처분)?(?:한다|할 수 있(?:다|되|으며|으나|으되))|"
          r"(?:늘릴|가중할) 수 있(?:다|되|으며|으나|으되)|가중(?:한다|하되|하며)|늘린다))")
_CEIL = (r"(?:(?:" + _SUMMED + r" (?:기간|범위)(?:\((?P<pv1>" + _N + r")(?:을|를) 초과하는 경우(?:에는)? (?P=pv1)(?:을|를) 말한다\))?"
         r"(?:(?:과|와) ?(?P<pv2>" + _N + r")(?: 중 (?:짧은|적은) 기간)?)?(?:을|를)? ?(?:" + _NOT_OVER + r" ?(?:범위|한도)" + _WITHIN +
         r"|한도로)|(?P<pv3>" + _N + r")(?:(?:을|를)? ?" + _NOT_OVER + r" ?(?:범위|한도)|의 ?(?:범위|한도))" + _WITHIN + r"(?: 내)?),? )")
_NO_MORE = r"(?:(?:초과할|넘을) 수 없(?:다|으며)|(?:초과|넘어)서는 (?:아니|안) ?(?:된다|되며)|(?:초과하지|넘지) (?:못한다|아니한다))"
_TAIL = (r"(?:,? ?(?:(?:다만|이 경우),? )?(?:"
         r"(?P<tsum>" + _SUMMED + r" (?:기간|범위))(?:\((?P<tv1>" + _N + r")(?:을|를) 초과하는 경우(?:에는)? (?P=tv1)(?:을|를) 말한다\))?"
         r"(?:(?:과|와|이나| 또는| 및) ?(?P<tv2>" + _N + r"))?(?:을|를)? ?" + _NO_MORE + r"|"
         r"(?:(?:그 )?(?P<what>[가-힣 ]{0,30}?(?:기간(?:을 합산한 (?:기간|기준))?|처분|범위))(?:은|는|이|을|를) )?"
         r"(?P<v>" + _N + r")(?:을|를)? ?" + _NO_MORE + r"|"
         r"(?:그 )?(?:최대 ?기간은|기간은 최대) (?P<vmax>" + _N + r")(?:으)?로 한다|"
         r"(?P<ref>" + REF + r")에 ?따른 [가-힣]{0,6} ?정지 ?(?:처분 ?)?기간의 상한(?:을|를) (?:초과할|넘을) 수 없다))")


@clause(r"(?:(?:다만|이 경우),? )?"
        r"(?:" + _SEVERAL_IN + r"?(?:그에 (?:해당|따)(?:하|른)는? )?" + _STANDARDS +
        r" (?:모두 |동일한 |같은 |각각 )?(?P<s>" + _KINDS + r")(?:\((?P<incl>(?:[^()]|\([^()]*\))*?)\))?"
        r"(?:(?:인|일)|에 해당하는|에 해당할) ?(?:경우|때)(?:에는|에)?,? |"
        r"(?P<same>" + _SEVERAL_IN + r"그에 (?:해당|따)(?:하|른)는? (?:각각의 |각 )(?:행정)?(?:처분)? ?기준이 (?:같은|동일한) (?:경우|때))(?:에는)?,? |"
        r"(?:위반 ?(?:행위가|사항이) (?:둘|2) ?(?:개 )?이상인|동시에 (?:둘|2) ?이상의 위반 ?행위가 있는) 경우(?:에는)?,? )?"
        r"(?P<ceil>" + _CEIL + r")?(?P<ceil2>" + _SUMMED + r" (?:기간|범위)(?:을|를)? ?" + _NOT_OVER + r" ?범위" + _WITHIN + r",? )?"
        + _HEAVIEST +
        r"(?:(?:의|에|을|를)? ?(?:(?P<others>" + _OTHERS + r")|(?:그|해당) ?(?:처분 ?기[준분]|처분 ?기간|기간))?(?:의)? ?)"
        r"(?P<frac>" + FRAC + r")(?:씩)?(?:의)?(?P<in> ?범위에서| 범위 안에서| 범위 내에서| 범위에서까지| 범위까지| 이내에서|까지(?:를)?)?,? ?(?:(?:을|를) )?(?:각각 )?"
        r"(?P<verb>" + _RAISE + r")(?P<tail>" + _TAIL + r")?")
def _agg_family(m):
    may = "수 있" in m["verb"]
    cond = []
    if m["s"]:
        scope = f"several violations all {_stops(m['s'])}"
    elif m["same"]:
        scope = "several violations with the same standard"
        cond = _quoted(m["same"])
    else:
        scope = "several violations"
    mode = "up_to" if may else "add_within" if m["in"] else "add"
    out = [_rec("aggravation", "may" if may else "must", scope=scope, object="heaviest standard", fraction=_frac(m["frac"]),
                fraction_of="each other standard" if m["others"] else "heaviest standard", mode=mode, conditions=cond)]
    if m["incl"]:
        out[0]["params"]["includes"] = m["incl"]
    if re.search("합산|합한|더한", m["ceil"] or "") or m["ceil2"] or m["tsum"]:
        out.append(_rec("cap", scope=scope, value="sum of the separate standards", limit={"kind": "sum_of_parts"},
                        conditions=cond))
    what = (m["what"] or "").strip()
    for v in (m["pv1"], m["pv2"], m["pv3"], m["tv1"], m["tv2"], m["v"], m["vmax"]):
        if v:
            out.append(_rec("cap", scope=scope, object=what, value=v, limit={"kind": "fixed", "value": v},
                            conditions=cond))
    if m["ref"]:
        out.append(_rec("cap", scope=scope, ref=m["ref"], limit={"kind": "statutory_maximum", "ref": m["ref"]},
                        conditions=cond))
    return out


# violations of two classes: the heavier fine, raised by up to a share of it
@clause(r"(?:과태료 부과 시 )?(?P<case>위반 ?행위가 (?:둘|2) ?가지 분류 이상인 경우)에는 (?:중한|무거운) (?:과태료|과징금)를? 부과하되,? 그 금액의 (?P<frac>" + FRAC + r")까지 가중할 수 있다")
def _heavier_class(m):
    return [_rec("heaviest", scope="several violations", conditions=_quoted(m["case"]), by="heaviest standard"),
            _rec("aggravation", "may", scope="several violations", conditions=_quoted(m["case"]),
                 object="heaviest standard", fraction=_frac(m["frac"]), fraction_of="heaviest standard", mode="up_to")]


# the heaviest one applies and is raised in the same clause
@clause(r"하나의 (?:비행 편에서|행위로) (?:둘|2) ?이상의 위반 ?행위가 발생한 경우(?:에는)? 그 ?중 (?:가장 )?(?:무거운|중한) ?처분의 기준에 따르되,? "
        r"(?:그 기준의 )?(?P<frac>" + FRAC + r")(?:의)? 범위에서 가중하여 (?:산정|처분)한다")
def _heaviest_raised(m):
    return [_rec("heaviest", scope="several violations", by="heaviest standard"),
            _rec("aggravation", scope="several violations", object="heaviest standard", fraction=_frac(m["frac"]),
                 fraction_of="heaviest standard", mode="add_within")]


# ---- a floor or ceiling of the fine itself, as an amount
_FINE = r"(?P<what>(?:(?:그|과징금|과태료|부과 ?금액|금액)(?:의)? ?){0,3}(?:총 ?(?:금액|액)(?:의)? ?)?)"
_SUM_V = r"(?P<v>(?:\d[\d,]*(?:억|천|백|만)* ?){1,3}원|\d+(?:개월|년|일))"


@clause(r"(?:다만,? |이 경우,? )?" + _FINE + r"(?:하한(?:선|액)?|최저 ?(?:한도액?|금액|액))(?:은|는) " + _SUM_V + r"(?:으)?로 한다")
def _floor_is(m):
    return _rec("floor", object=m["what"].strip(), value=m["v"], limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:다만,? |이 경우,? )?" + _FINE + r"(?:상한(?:선|액)?|최고 ?(?:한도액?|금액|액))(?:은|는) " + _SUM_V + r"(?:으)?로 한다")
def _cap_is(m):
    return _rec("cap", object=m["what"].strip(), value=m["v"], limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:다만,? |이 경우,? )?(?:그 )?" + _FINE + r"(?:상한(?:액)?|최고 ?(?:한도액?|액))(?:은|는) (?P<ref>" + REF + r")(?:에 ?따른|에서 정한) "
        r"(?:과징금|과태료)(?: ?금액)?의 (?:상한(?:액)?|최고 ?(?:한도액?|액))(?:을|를) (?:초과할|넘을) 수 없다")
def _cap_of_cap(m):
    return _rec("cap", object=m["what"].strip(), ref=m["ref"], limit={"kind": "statutory_maximum", "ref": m["ref"]})


@clause(r"(?P<cond>위반 ?행위에 (?:대하여|대한) [^.,]{0,40}?감경 ?사유가 중복되는 경우)에도 감경되는 (?P<obj>(?:과태료|과징금) (?:부과 ?)?금액)의 총액은 "
        r"제\d+호(?:의 개별 ?기준)?에 따른 (?:과태료|과징금) (?:부과 ?)?금액의 (?P<frac>" + FRAC + r")(?:을|를) (?:넘을|초과할) 수 없(?:다|고)")
def _cap_overlap(m):
    return _rec("cap", conditions=_quoted(m["cond"]), object=m["obj"],
                value=_frac(m["frac"]) + " of the standard reduction",
                limit={"kind": "reduction_at_most", "value": _frac(m["frac"])})


@clause(r"(?:다만,? )?감경 후의 (?P<what>(?:과태료|과징금) 금액)이 (?P<v>(?:\d[\d,]*(?:억|천|백|만)* ?){1,3}원) 미만(?:이 된|인) 경우(?:에는)? (?P=v)(?:으)?로 (?:부과)?한다")
def _floor_after(m):
    return _rec("floor", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})


# ---- what a raise may not pass: "… 늘리는 경우에도 법 제○조에 따른 과태료 금액의 상한을 넘을 수 없다"
_RAISED = (r"(?:(?:(?:그 )?(?:(?:업무|영업) ?정지 ?기간|기간|일수|금액|(?:과태료|과징금)(?: 금액)?)(?:을|를) )?"
           r"(?:늘리는 경우(?:에도|에는|라도)?|늘릴 때(?:에도|에는)|늘리더라도|가중하더라도|가중 ?(?:(?:부과|처분))?하는 경우(?:에도|에는|라도)?|"
           r"(?:가중하여|늘려) ?(?:부과|처분)하는 경우(?:에도|라도)?|가산하는 경우(?:에도|에는|라도)),? )")
_TOTAL = (r"(?:(?:그 )?(?:(?:과태료|과징금|영업 ?정지|업무 ?정지)(?: 금액)?(?:의)? )?(?:총 ?)?(?:기간|금액|액)"
          r"(?: 또는 (?:과태료|과징금|영업 ?정지|업무 ?정지)(?:의)? (?:총 ?)?(?:기간|금액|액))?(?:은|는) )")


@clause(r"(?:(?:다만|이 경우),? )?" + _RAISED + r"(?P<what>" + _TOTAL + r")?(?P<ref>(?:법|「)[^.]{0,3}?(?:" + REF + r")?)"
        r"(?: 각 항)?(?:에 ?따른|에서 정한) "
        r"(?:(?:과태료|과징금|영업 ?정지|업무 ?정지|자격 ?정지|등록 ?제한)(?: ?금액)?(?:의)? )?"
        r"(?:상한(?:금액|액|선)?|최고 ?(?:한도액?|금액|액)|기간(?:의 상한|이나 금액)?)(?:을|를) (?:초과할|넘을) 수 없다")
def _cap_of_raise(m):
    return _rec("cap", object=(m["what"] or "").strip()[:-1], ref=m["ref"],
                limit={"kind": "statutory_maximum", "ref": m["ref"]})


# a computed amount over the ceiling of the Act's fine or charge is that ceiling
@clause(r"(?:[^.]*?에 따라 산정된 )?(?P<what>벌금상당액|과태료|과징금)(?:[이가]) (?P<ref>[^.]*?법[^.]*?"
        r"(?:벌금액|과태료|과징금)(?: ?금액)?의 (?:상한|최고액|최고한도))(?:[을를]) 초과하는 경우에는 [^.]*?"
        r"(?:상한|최고액|최고한도)(?:[을를]) (?P=what)(?:[으]?로) (?:본다|한다)")
def _cap_computed(m):
    return _rec("cap", object=m["what"], ref=m["ref"], limit={"kind": "statutory_maximum", "ref": m["ref"]})


_N = r"(?:(?:\d[\d,]*(?:억|천|백|만)* ?){1,3}원|\d+(?:개월|년|일))"


@clause(r"(?:(?:다만|이 경우),? )?(?:[가-하]목에 (?:따라|따른) )?" + _RAISED + r"(?:그 |(?P<of>[가-하]목(?:(?: 및 |ㆍ|, )[가-하]목)*)에 따른 )?"
        r"(?:(?:업무|영업|자격|사업) ?정지 ?)?기간은 (?P<v>\d+(?:개월|년|일))(?:(?:을|를) (?:초과할|넘을) 수 없다|(?:을|를) (?:넘지|초과하지) 못한다)")
def _cap_raised_period(m):
    return _rec("cap", object="period", value=m["v"], of_items=m["of"] or "", limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:(?:다만|이 경우),? )?" + _RAISED + r"(?P<what>(?:(?:과태료|과징금)(?: 금액)?(?:의)? )?총 ?(?:액|금액|기간))(?:은|는) "
        r"(?P<v>" + _N + r")(?:을|를) (?:초과할|넘을) 수 없다")
def _cap_raised_total(m):
    return _rec("cap", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})


# a ceiling that is a period times the amount for one day: no limit is stated in the record, so it is not applied as
# an amount; the period and the daily amount it multiplies are kept
@clause(r"(?:(?:다만|이 경우),? )?" + _RAISED + r"(?P<n>\d+(?:개월|년|일))(?:\((?P<d>\d+일)\))?에 "
        r"(?P<per>(?:제\d+호(?:[가-하]목)?에 따른 )?1일(?:에 해당하는|당) ?(?:과징금|과태료)(?:의)? ?금액)(?:을|를) 곱한 금액을 "
        r"(?:초과할|넘을) 수 없다")
def _cap_days_times(m):
    return _rec("cap", object="amount", times_period=m["n"], days=m["d"] or "", times=m["per"])


# not above the separate standards together, and that sum itself cut at N
@clause(r"(?:이 경우,? )?각 (?:처분 ?기준을 (?:합산한|합한) )(?P<what>기간)(?:을|를) (?:초과할 수 없고|넘을 수 없으며),? "
        r"(?:합산한 )?(?P<obj>(?:(?:업무|영업|자격|사업) ?정지 ?)?기간)이 (?P<v>\d+(?:개월|년|일))(?:을|를) 초과하는 (?:때|경우)에는 "
        r"(?P=v)(?:으)?로 (?:본다|한다)")
def _cap_sum_and_fixed(m):
    return [_rec("cap", object=m["what"], value="sum of the separate standards", limit={"kind": "sum_of_parts"}),
            _rec("cap", object=m["obj"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})]


# up to a fraction of the lighter (or of the other) standard put on the heaviest, with its own ceiling
@clause(r"(?:다만,? )?(?:둘|2) ?이상의 처분 ?기준이 (?:같은|모두) (?P<s>" + _STOPS + r")인 경우(?:에는)? 무거운 처분(?: ?기준)?의 "
        r"(?:(?:업무|영업|자격|사업) ?정지 ?)?기간에 (?P<which>가벼운|나머지) 처분(?: ?기준)?의 (?P<f>" + FRAC + r")까지 "
        r"(?:가중할 수 있(?:도록 하되|되|으나)|가중하되),? 그 기간은 (?:최대 (?P<v>\d+(?:개월|년|일))(?:으로|로) 한다|"
        r"(?P<v2>\d+(?:개월|년|일))(?:을|를) (?:초과할|넘을) 수 없다)")
def _add_lighter(m):
    of = "lighter standard" if m["which"] == "가벼운" else "each other standard"
    scope = f"several violations all {_stops(m['s'])}"
    raised = _rec("aggravation", "may", scope=scope, object="heaviest standard", fraction=_frac(m["f"]),
                  fraction_of=of, mode="up_to")
    value = m["v"] or m["v2"]
    cap = _rec("cap", scope=scope, object="period", value=value, limit={"kind": "fixed", "value": value})
    cap["of_raise"] = True
    return [raised, cap]


@clause(_SEVERAL + r"(?:에는 )?그 ?중 (?:가장 )?(?:무거운|중한) (?:행정)?처분의 기준에 따르되, 그 (?:행정)?처분의 기준이 "
        r"(?P<s>(?:업무|자격|영업) ?정지(?: 또는 (?:업무|자격|영업) ?정지)?)(?:인|에 해당하는) 경우에는 무거운 처분의 "
        r"[^.]{2,30}?기간에 (?:가벼운|나머지(?: 각각)?) 처분의 [^.]{2,30}?기간별로 (?P<f>" + FRAC + r")(?:까지| 범위에서) "
        r"합산[ㆍ·・]?가중하여 (?:행정)?처분(?:을)? ?한다")
def _heaviest_and_each(m):
    return [_rec("heaviest", scope="several violations", by="heaviest standard"),
            _rec("aggravation", "must", scope=f"several violations all {m['s']}", object="heaviest standard",
                 fraction=_frac(m["f"]), fraction_of="each other standard", mode="up_to")]


# repeated while the proceedings run: the heaviest, and a share of each of the others
@clause(r"(?P<when>행정처분을 하기 위한 절차가 진행(?:되는 기간| ?중)에 반복하여 같은 (?:사항|유형)[을를] 위반한 경우)에는 "
        r"그 위반 ?횟수를 기준으로 (?:그 ?중 )?(?:무거운|중한) (?:행정)?처분 ?기준에 나머지 (?:행정)?처분 ?기준의 (?P<f>" + FRAC
        + r")씩을? 더하여 처분한다")
def _repeated_heaviest_and_each(m):
    return [_rec("heaviest", scope="several violations", conditions=_quoted(m["when"]), by="heaviest standard"),
            _rec("aggravation", "must", scope="several violations", conditions=_quoted(m["when"]), object="heaviest standard",
                 fraction=_frac(m["f"]), fraction_of="each other standard", mode="add")]


# one window for the violations named in square brackets, another for the rest
@clause(r"(?:위반 ?행위(?:의|와)? ?(?:횟수|차수)에 따른 )(?:가중(?:된)? ?)?(?P<s>(?:" + SANCTION + r"(?: ?부과)?|부과)?)(?:의)? ?(?:가중(?:된|처분)? ?)?"
        r"(?:(?:부과|처분|행정 ?처분|산정)?(?:의)? ?기준)(?:은|는) 최근 ?(?P<n>\d+)년 ?(?:간| 동안)?\[(?P<named>[^\[\]]{2,60}?)"
        r"(?:에 따른|의) 위반 ?행위(?:의 경우)?(?:에는|는|에 대해서는|에 대하여는) 최근 ?(?P<n2>\d+)년 ?간\] "
        r"(?P<same>(?:같은|동일한)(?: 유형의)?) 위반 ?행위로 (?:" + SANCTION + r")(?:을|를)? ?(?:받은|받는) 경우에 적용한다")
def _window_bracket(m):
    same = "same type of violation" if "유형" in m["same"] else "same violation"
    named = m["named"].strip()
    mine = _rec("repeat_window", scope=m["s"] or "", years=m["n2"], same=same)
    other = _rec("repeat_window", scope=m["s"] or "", years=m["n"], same=same)
    if re.fullmatch(ITEMS + r"(?:\d\)(?:ㆍ\d\))*)?", named):
        mine["items"], mine["conditions"] = {"only": named}, [{"mark": "", "text": named, "of": "items"}]
        other["items"] = {"except": named}
    else:
        mine["conditions"] = [{"mark": "", "text": named, "of": "inline"}]
    other["unless"] = [{"mark": "", "text": named, "of": "inline"}]
    return [mine, other]


# a surcharge or multiple of a fee for when the service is done
@clause(r"(?P<when>[^.,]{2,30}?(?:에서의|에 하는) [가-힣 ]{2,20}?)(?:의)? ?수수료는 (?:위 표에 따른 )?수수료(?:에 (?P<pct>\d+) ?(?:퍼센트|%)를 "
        r"(?:가산|더)한 금액|의 (?P<times>\d+)배에 해당하는 금액)(?:으로 하고|으로 한다|으로 하며)?")
def _fee_more(m):
    f = _frac(m["pct"] + "%") if m["pct"] else str(int(m["times"]) - 1)
    return _rec("aggravation", "must", conditions=[{"mark": "", "text": m["when"], "of": "inline"}], object="수수료",
                fraction=f, mode="add", times=m["times"] or "")


_WON = r"(?:\d[\d,]*(?:억|천|백|만)* ?){1,3}원"


@clause(r"(?:(?:다만|이 경우),? )?(?:제\d+호(?:[가-하]목)?에 따라 (?:산출|산정)한 )?(?P<what>(?:지정분야별 )?(?:과태료|과징금)(?: 부과)?(?: ?산정)? ?(?:금액|액))"
        r"(?:이|은) (?P<v>" + _WON + r")을 (?:초과하는|넘는) 경우(?:에는)? (?:(?:법|영) 제\d+조(?:의\d+)?(?:제\d+항)?에 따라 )?"
        r"(?:(?:과태료|과징금)(?: 부과)? ?(?:금액|액)(?:을|은) )?(?P=v)(?:으로 한다|을 부과한다|로 한다)")
def _cap_over_same(m):
    return _rec("cap", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:(?:다만|이 경우),? )?(?P<what>(?:과태료|과징금)(?:의)?(?: 부과)? ?(?:총액|합계액|총 ?금액))(?:은|는) "
        r"(?:(?:법|영) 제\d+조(?:의\d+)?(?:제\d+항)?에 따라 )(?P<v>" + _WON + r")을 (?:초과할|넘을) 수 없다")
def _cap_total_by_law(m):
    return _rec("cap", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})


# a ceiling of the base amount is not a ceiling of the result: no limit is stated, the amount is kept
@clause(r"(?:(?:다만|이 경우),? )?(?:산출한 )?기준 ?금액은 (?P<v>" + _WON + r")을 (?:초과할|넘을) 수 없다")
def _cap_base(m):
    return _rec("cap", object="기준금액", base_amount_cap=m["v"])


@clause(r"(?:(?:다만|이 경우),? )?(?:(?:[^.]{0,30}?)(?:처분 ?기준|위반 ?행위)(?:이|가) )?모두 (?P<s>" + _STOPS + r")(?:에 해당(?:하는|할) (?:경우|때)에는|인 경우에는) "
        r"(?:가장 )?(?:무거운|중한) (?:[가-힣]{0,6}정지)? ?(?:처분)? ?(?:기간|기준)(?:\(처분 ?기준이 같을 때에는 그 중 하나의 처분 ?기준\))?에 나머지 "
        r"[^.,]{0,30}?(?:기간|기준)의 (?P<f>" + FRAC + r")(?:을|를)? ?(?:각각 )?(?:더하여 처분한다|"
        r"합산한 기간을 가중하여 (?:처분한다|처분하되, 그 기간은 (?P<v>\d+(?:개월|년|일))(?:을|를) (?:초과할|넘을) 수 없다))")
def _add_each_other(m):
    scope = f"several violations all {_stops(m['s'])}"
    raised = _rec("aggravation", "must", scope=scope, object="heaviest standard", fraction=_frac(m["f"]),
                  fraction_of="each other standard", mode="add")
    base = _rec("heaviest", scope="several violations", by="heaviest standard",
                conditions=[{"mark": "", "text": f"위반행위가 모두 {_stops(m['s'])}인 경우", "of": "inline"}])
    if not m["v"]:
        return [base, raised]
    cap = _rec("cap", scope=scope, object="period", value=m["v"], limit={"kind": "fixed", "value": m["v"]})
    cap["of_raise"] = True
    return [base, raised, cap]


# one actor's discretion both ways, with a fraction stated for the raise only
@clause(_GIVEN + SRC + r"(?P<obj>" + OBJ + r")(?:을|를) 감경하거나 (?P<frac>" + FRAC + r")(?:의)? ?범위에서 가중할 수 있다")
def _cut_or_raise(m):
    actor = (m["actor"] or "").rstrip("은는")
    cond = _quoted(m["lead"])
    return [_rec("aggravation", "may", scope=m["src"] or "", conditions=list(cond), object=m["obj"].strip(), actor=actor,
                 fraction=_frac(m["frac"]), mode="up_to"),  # the reduction last, where a proviso looks
            _rec("reduction", "may", scope=m["src"] or "", conditions=list(cond), object=m["obj"].strip(), actor=actor,
                 mode="unstated")]


@clause(r"(?P<cond>[^.]{10,200}?때에는) (?P<from>[가-힣]{2}취소)(?:는|은) (?P<to>[가-힣]{2}정지) (?P<v>\d+(?:개월|일))(?:으)?로, "
        r"그 밖의 (?P<k>[가-힣]{2}정지)는 그 처분 ?기준의 (?P<f>" + FRAC + r")까지 감경할 수 있다")
def _cut_by_kind_when(m):
    return [_rec("replacement", "may", conditions=_quoted(m["cond"]), mode="exact", value=m["v"], to=m["to"],
                 **{"from": m["from"]}),
            _rec("reduction", "may", conditions=[{"mark": "", "text": f"그 처분이 {m['k']}인 경우", "of": "inline"}]
                 + _quoted(m["cond"]), object="그 처분기준", fraction=_frac(m["f"]), mode="up_to")]


# a warning that was given and not obeyed counts as a repeat
@clause(r"(?P<of>(?:개별 ?기준에|제\d+호(?:[가-하]목)?(?:의 개별 ?기준)?에) 따른 (?:행정 ?처분 ?기준이 경고인 경우|"
        r"(?:경고|업무 ?정지|영업 ?정지|경고 또는 영업 ?정지)(?:를|을)? 할 때에)),? 처분권자가 (?P<in>[^.]{2,45}?)"
        r"(?:개선할 것을 알렸으나|개선을 요구하였으나) 그 위반 ?상태가 개선되지 (?:않았|아니하였)을 때에는 반복하여 위반한 것으로 본다")
def _uncured(m):
    return _rec("repeat_count_basis", conditions=[{"mark": "", "text": m.group(0), "of": "inline"}],
                deemed_repeat="not cured after notice")


_HEAVY = r"(?:가장 )?(?:무거운|중한) (?:[가-힣]{0,8}정지 ?)?(?:행정 ?)?(?:처분 ?)?(?:기간|기준|처분)?"


# ---- several violations: forms read over all annexes. "가중한다"/"가중하되" raises (must), "가중할 수 있다" may
_P = r"(?:\d+(?:개월|년|일))"
_MULTI = r"(?:(?:둘|2) ?(?:개 )?이상|에만 해당)"


def _plain_cond(text: str) -> list[dict]:
    return [{"mark": "", "text": text, "of": "inline"}]


# the longest period plus up to a share of each other one, the total under a fixed period
@clause(r"(?P<lead>[^.]{0,80}?위반 ?행위(?:\([^()]*\))?가 (?:둘|2) ?이상인 경우(?:에는)?),? 가장 긴 (?P<o>[가-힣]{0,12}? ?기간)에 나머지 "
        r"(?:각각의 )?(?P=o)의 (?P<f>" + FRAC + r") 범위에서 가중하되, 합산한 기간은 (?P<v>" + _P + r")(?:을|를) 초과할 수 없다")
def _longest_plus(m):
    scope = "several violations"
    return [_rec("heaviest", scope=scope, by="heaviest standard"),
            _rec("aggravation", "must", scope=scope, object="heaviest standard", fraction=_frac(m["f"]),
                 fraction_of="each other standard", mode="add_within"),
            _rec("cap", scope=scope, object="period", value=m["v"], limit={"kind": "fixed", "value": m["v"]})]


# one surcharge plus a share of the others: which one is the base is not said
@clause(r"(?P<lead>[^.]{0,60}?위반 ?행위가 (?:둘|2) ?이상인 경우)에는 하나의 (?P<o>과징금|과태료)에 다른 (?P=o)의 (?P<f>" + FRAC +
        r")(?:씩)?(?:을|를) (?:각각 )?더하여 (?:(?P=o)(?:을|를) )?(?:부과|처분)한다")
def _one_plus(m):
    return _rec("aggravation", "must", scope="several violations", conditions=_plain_cond(m["lead"]),
                object=f"one {m['o']}, not said which", fraction=_frac(m["f"]), fraction_of="each other standard",
                mode="add")


# the heaviest suspension plus a share of each other one
@clause(r"(?:(?:다만|이 경우),? )?(?P<lead>(?:(?!다른 경우)(?:[^.]|\. 이하)){0,200}?" + _MULTI + r"(?:(?!다른 경우)(?:[^.]|\. 이하)){0,200}?(?:경우|때))에는 "
        r"(?:그 중 )?가장 (?:무거운|중한|긴) (?:(?:영업|업무)? ?정지 ?)?(?:처분 ?)?기간에 나머지 (?:각각의 )?(?:(?:(?:영업|업무)? ?정지 ?)?(?:처분 ?)?기간)의 "
        r"(?P<f>" + FRAC + r")(?:씩)?(?:을|를) (?:각각 )?(?:더하여|합산하여) 처분한다")
def _longest_each(m):
    kind = re.search(r"모두 (" + _STOPS + r")(?:인|에 해당)", m["lead"])
    scope = f"several violations all {_stops(kind[1])}" if kind else "several violations"
    cond = _quoted(m["lead"])
    out = [_rec("heaviest", scope="several violations", conditions=list(cond), by="heaviest standard"),
           _rec("aggravation", "must", scope=scope, conditions=list(cond), object="heaviest standard",
                fraction=_frac(m["f"]), fraction_of="each other standard", mode="add")]
    if RE_ANNOUNCE.search(m["lead"]):
        out[1]["grounds_announced"] = True
    return out


# raised by a share of the heaviest, under the standards added up and under further ceilings
@clause(r"(?:(?:다만|이 경우),? )?(?P<lead>(?:(?!다른 경우)[^.]){0,160}?(?:정지|반입 ?정지|과징금)(?:[^.]){0,20}?(?:인|에 해당하는) 경우)(?:에는)?,? "
        r"(?:(?:처분 ?기간이 긴|무거운) 처분 ?기준에 따르되, )?각 (?:처분 ?기준|처분 ?기간)(?: 또는 과징금 ?부과 ?금액)?(?:을|를) (?:합산한|합한) "
        r"(?:기간|기준|범위)(?: 또는 금액)?(?:을|를)? ?(?:넘지|초과하지) (?:않는|아니하는) (?:범위|범위 ?내)에서,? "
        r"(?:가장 )?(?:(?:무거운|중한) |처분 ?기간이 긴 )(?:(?:정지)?처분 ?(?:기준|기간)|기간)(?: 또는 과징금 ?부과 ?금액)?"
        r"(?:에 (?P<of>그|각각의) (?:정지)?처분 ?기준의|의) (?P<f>" + FRAC + r")(?:의)?(?: 범위에서| 범위까지|까지) ?"
        r"(?:(?:가중|늘려)(?:하여)? ?|(?:늘릴|가중할) )(?P<v>할 수 있다|수 있다|한다|할 수 있되|수 있되|하되)"
        r"(?:(?<=되),? (?:(?P<t>그 가중(?:한|된) (?:처분 ?)?(?:기간|처분)(?: 또는 금액)?(?:(?:을)? ?합산한 기간(?: 또는 금액)?)?(?:은|는) "
        r"(?P<t1>" + _P + r")(?: 또는 (?P<won>" + _WON + r"))?(?:을|를) 초과할 수 없다)|"
        r"그 가중된 처분을 합산한 기간은 (?P<c1>[^.]{5,90}?경우)에는 (?P<v1>" + _P + r")(?:을|를) 초과할 수 없고, "
        r"(?P<c2>[^.]{5,90}?경우)에는 (?P<v2>" + _P + r")(?:을|를) 초과할 수 없다))?")
def _within_sum(m):
    may = "수 있" in m["v"]
    lead = m["lead"]
    one = re.search(r"모두 (" + _STOPS + r")(?:인|에 해당하는) 경우$", lead)
    scope = f"several violations all {_stops(one[1])}" if one else "several violations"
    cond = [] if one else _plain_cond(lead)
    heaviest = [_rec("heaviest", scope=scope, conditions=list(cond), by="heaviest standard")] \
        if "처분기준에 따르되" in m.group(0).replace("처분 기준", "처분기준") else []
    out = heaviest + [_rec("aggravation", "may" if may else "must", scope=scope, conditions=list(cond), object="heaviest standard",
                fraction=_frac(m["f"]), fraction_of="each standard" if m["of"] == "각각의" else "heaviest standard",
                mode="up_to" if may else "add_within"),
           _rec("cap", scope=scope, conditions=list(cond), value="sum of the separate standards",
                limit={"kind": "sum_of_parts"})]
    if m["t"]:
        out += [_rec("cap", scope=scope, conditions=list(cond), object=m["t"].split("은")[0], value=v,
                     limit={"kind": "fixed", "value": v}) for v in (m["t1"], m["won"]) if v]
    elif m["c1"]:
        out += [_rec("cap", scope=scope, conditions=cond + _plain_cond(c), object="period", value=v,
                     limit={"kind": "fixed", "value": v}) for c, v in ((m["c1"], m["v1"]), (m["c2"], m["v2"]))]
    return out


# the longest suspension that may result
@clause(r"이 경우 (?P<obj>[^.]{0,30}?정지)의 최대 ?기간이 (?P<v>" + _P + r")(?:을|를) 초과하는 경우에는 (?P=v)(?:을 (?P=obj)의 기간)?(?:으)?로 한다")
@clause(r"(?:이 경우,? )?(?:그 )?최대 ?기간은 (?P<v>" + _P + r")(?:(?:으)?로 한다|(?:을|를) 초과할 수 없다)")
def _longest_there_is(m):
    return _rec("cap", object=m.groupdict().get("obj") or "period", value=m["v"], limit={"kind": "fixed", "value": m["v"]})


# the item of a list for several violations that ends the licence where the heaviest violation's own standard does
@clause(r"(?P<lead>가장 (?:무거운|중한) 위반 ?행위에 대한 처분 ?기준이 (?P<k>(?:등록|자격|지정) ?(?:말소|취소))인 경우)에는,? "
        r"(?:(?P=k)(?: ?처분)?(?:을)? ?한다|지정을 취소(?:한다|하여야 한다))")
def _heaviest_ends(m):
    return _rec("heaviest", scope="several violations", conditions=_plain_cond(m["lead"]), by="heaviest standard")


# a window counted from the end of the earlier measure, not from its date
@clause(r"(?P<items>제2호[가-하]목(?:\d+\)부터 \d+\)까지)?)의 (?P<s>참여 ?제한) 횟수 누적에 따른 참여 ?제한 ?기간은 "
        r"이전의 참여 ?제한 ?기간이 끝(?:나는|난) 날부터 (?P<n>\d+)년 이내에 같은 참여 ?제한 사유로 적발된 경우에 적용한다")
def _window_after_end(m):
    r = _rec("repeat_window", scope=m["s"], conditions=[{"mark": "", "text": m["items"], "of": "items"}],
             years=m["n"], same="same violation", counted_from="end_of_previous_measure")
    r["items"] = {"only": m["items"]}
    r["unparsed"] = "not read by the calculator: a window counted from the end of the earlier measure"
    return r


# one act that is several violations; several violations otherwise
@clause(r"(?P<lead>(?:하나의 (?:위반 ?)?행위가|하나의 음주운전이) (?:[^.]|Ⅱ\. ){0,60}?(?:둘|두|2) ?(?:개 )?이상의 [^.]{0,30}?(?:해당하는 경우))에는 "
        r"(?:각각의 처리 ?기준 중 )?가장 무거운 (?:(?:행정 ?)?처분|처리) ?기준(?:만)?(?:을)? ?적용한다")
@clause(r"(?P<lead>[가-힣]목 외에 (?:Ⅱ\. 개별 ?기준에 따른 )?위반 ?행위가 (?:둘|2) ?(?:개 )?이상인 경우)에는 그 중 가장 무거운 "
        r"(?:행정 ?)?처분 ?기준(?:만)?(?:을)? ?적용(?:한다|하되|하며)")
def _heaviest_case(m):
    return _rec("heaviest", scope="several violations", conditions=_plain_cond(m["lead"]), by="heaviest standard")


@clause(r"(?:다만, )?(?P<lead>(?:행정 ?처분 ?기준이 같은 [^.]{0,160}?(?:\([^()]*\))?에 해당하는|그 (?:행정 ?)?처분 ?기준이 모두 (?P<all>" + _STOPS + r")인) 경우)에는 "
        r"(?:\d+개월의 범위에서 )?(?:가장 )?무거운 (?:행정 ?)?처분 ?기준에 (?:나머지|가벼운) (?:각각의 )?"
        r"행정 ?처분 ?기준의 (?P<f>" + FRAC + r")(?:까지)?(?:을|를)? ?(?:각각 )?더하여 "
        r"(?P<v>처분한다|처분할 수 있되, 그 (?:합산|상한) 기간은 (?P<c1>" + _P + r")(?:을|를) 초과할 수 없다|"
        r"처분하되, 그 (?:합산|상한) 기간은 (?P<c2>" + _P + r")(?:을|를) 초과할 수 없다)")
def _same_kind_added(m):
    may = "수 있" in m["v"]
    same = m["all"] or ((k := re.fullmatch(r"행정 ?처분 ?기준이 같은 (" + _STOPS + r")에 해당하는 경우", m["lead"])) and k[1])
    scope = f"several violations all {_stops(same)}" if same else "several violations"
    cond = [] if same else _plain_cond(m["lead"])
    out = [_rec("aggravation", "may" if may else "must", scope=scope, conditions=list(cond),
                object="heaviest standard", fraction=_frac(m["f"]), fraction_of="each other standard",
                mode="up_to" if may else "add")]
    if v := m["c1"] or m["c2"]:
        out.append(_rec("cap", scope=scope, conditions=list(cond), object="period", value=v,
                        limit={"kind": "fixed", "value": v}))
    return out


# the standards named by kind, the heavier plus a share of the other
@clause(r"(?P<lead>각 위반 ?행위에 대한 처분(?:의)? ?기준이 [^.]{5,120}?인 경우)에는 그 중 (?:더 )?(?:무거운|중한) 처분 ?기준에 나머지 "
        r"처분 ?기준의 (?P<f>" + FRAC + r")(?:을|를) (?:각각 )?더하여 처분한다")
def _pairs_added(m):
    cond = _plain_cond(m["lead"])
    return [_rec("heaviest", scope="several violations", conditions=list(cond), by="heaviest standard"),
            _rec("aggravation", "must", scope="several violations", conditions=list(cond), object="heaviest standard",
                 fraction=_frac(m["f"]), fraction_of="each other standard", mode="add")]


@clause(r"(?P<lead>각 위반 ?행위에 대한 처분 ?기준이 다른 경우)에는 그 중 (?:무거운|중한) 처분 ?기준에 따른다")
def _differing_each(m):
    return _rec("heaviest", scope="several violations", conditions=_plain_cond(m["lead"]), by="heaviest standard")


# the others are added by a share of each
@clause(r"(?:(?:다만|이 경우),? )?(?P<lead>[^.]{0,60}?(?:(?:처분 ?기준|위반 ?행위)(?:이|가) )(?:모두 )?(?:같은 )?(?P<s>[가-힣 ]{0,20}?정지)(?: 처분)?(?:인|에 해당(?:하는|할)) "
        r"(?:경우|때)(?:에는)?|(?:둘|2) ?이상의 위반 ?행위가 적발된 경우에는) (?:그 중 )?" + _HEAVY + r"(?:\(처분 ?기준이 같을 때에는 그 중 하나의 처분 ?기준을 말한다\))?에 "
        r"나머지 (?P<of>[^.,]{0,45}?(?:처분 ?기준|기간))의 (?:각 )?(?P<f>" + FRAC + r")(?:씩)?(?:을|를)? ?(?:각각 )?"
        r"(?:(?P<plain>(?:더하여|합산하여) 처분한다)|더하여 처분하되, 총 [가-힣 ]{0,10}?기간은 (?P<v1>\d+(?:개월|년|일))을 초과할 수 없다|"
        r"합산(?:한 기간까지 가중하여 처분(?P<may>할 수 있)되|하되), 그 합산한 [^.,]{0,30}?기간이 (?P<v2>\d+(?:개월|년|일))(?:을|를) "
        r"(?:초과하|넘)(?:면|을 때에는) (?P=v2)(?:으)?로 한다)")
def _add_share(m):
    kind = m["s"] or re.search(r"[가-힣]{2} ?정지|$", m.group(0))[0]
    scope = f"several violations all {_stops(kind.strip())}" if kind else "several violations"
    cond = [{"mark": "", "text": m["lead"], "of": "inline"}]
    base = _rec("heaviest", scope="several violations", conditions=list(cond), by="heaviest standard")
    raised = _rec("aggravation", "may" if m["may"] else "must", scope=scope, object="heaviest standard",
                  fraction=_frac(m["f"]), fraction_of="each other standard", mode="up_to" if m["may"] else "add")
    value = m["v1"] or m["v2"]
    if not value:
        return [base, raised]
    cap = _rec("cap", scope=scope, object="period", value=value, limit={"kind": "fixed", "value": value})
    cap["of_raise"] = True
    return [base, raised, cap]


# up to a share of each standard, the heaviest one not set apart: kept as written
@clause(r"(?:(?:다만|이 경우),? )?(?:둘|2) ?이상의 처분 ?기준이 모두 (?P<s>" + _STOPS + r")(?:인|에 해당하는) 경우에는 " + _HEAVY +
        r"에 각각의 (?:[가-힣]{0,8}정지 ?)?(?:처분 ?)?(?:기준|기간)의 (?P<f>" + FRAC + r")(?:의)? ?범위에서 가중할 수 있다")
def _add_of_each(m):
    return _rec("aggravation", "may", scope=f"several violations all {_stops(m['s'])}", object="heaviest standard",
                fraction=_frac(m["f"]), fraction_of="each standard", mode="up_to")


@clause(_GIVEN + SRC + r"(?P<a>(?:(?:업무|영업|자격|사업|운영) ?)?정지 ?기간) 또는 (?P<b>(?:과징금|과태료) ?금액)의 (?P<frac>" + FRAC +
        r")(?:의)? ?범위에서 (?:그 )?(?:기간이나 금액|기간 또는 금액)(?:을|를) " + _VERB2)
def _period_or_amount(m):
    # one record for both: a proviso after the sentence is then an exception of the reduction of either
    return _after(m, f"{m['a']} 또는 {m['b']}")


@clause(r"(?:(?:다만|이 경우),? )?(?P<of>(?:(?!버리|버린)[^.]){5,90}?에 대한 것은) 각각 (?P<v>" + _WON + r")(?:을|를) 초과할 수 없다")
def _cap_each_part(m):
    # a ceiling of each part is no ceiling of the sum: no `limit` is stated
    return _rec("cap", object="each part", each_of=m["of"], part_cap=m["v"],
                conditions=[{"mark": "", "text": m["of"], "of": "inline"}])


@clause(r"(?P<unit>[가-힣ㆍ ]{2,30}?)별로 (?:그 )?위반 ?(?:행위의 )?횟수(?:를|을) (?:적용|산정|계산)한다")
def _counted_per(m):
    return _rec("repeat_count_basis", counted_per=m["unit"].strip())


@clause(r"(?:[^.]{0,80}?)하루에 2회 이상 적발[^.]{0,60}?경우에도 (?:과태료|과징금)는 한 (?:차례|번)만 부과한다")
def _once_a_day(m):
    return _rec("repeat_count_basis", conditions=[{"mark": "", "text": m.group(0), "of": "inline"}], once_per="day")


@clause(r"(?:다만, )?행정 ?처분일 이전의 위반 ?행위가 [^.]{0,30}?(?:발견|적발)된 경우에는 (?P<v>\d+년)의 범위에서 해당 위반 ?행위를 포함하여 "
        r"위반 ?횟수를 산정한다")
def _found_later(m):
    return _rec("repeat_count_basis", conditions=[{"mark": "", "text": m.group(0), "of": "inline"}],
                include_found_later=m["v"])


@clause(r"[가-힣]목에 따라 행정 ?처분을 한 (?:뒤|후)에 새로운 위반 ?행위에 대하여 행정 ?처분을 (?:하게 되는|하는) 경우 [^.]{0,40}?종전의 [가-힣]목에 따른 "
        r"행정 ?처분의 사유가 된 각각의 위반 ?행위에 대하여 각각 행정 ?처분을 했던 것으로 보아 적용한다")
def _each_was_disposed(m):
    return _rec("repeat_count_basis", conditions=[{"mark": "", "text": m.group(0), "of": "inline"}],
                earlier_combined="each counted")


@clause(r"(?P<lead>위반 ?행위의 횟수에 따른 가중처분 ?규정이 없는 경우로서 [^.]{5,60}?처분을 한 날부터 \d+년 이내에 같은 내용의 위반 ?행위를 "
        r"적발한 경우)에는 해당 처분 ?기준 ?일수의 (?P<f>" + FRAC + r")(?:을|를) 늘려서 처분한다")
def _raise_when_no_steps(m):
    return _rec("aggravation", "must", conditions=[{"mark": "", "text": m["lead"], "of": "inline"}], object="처분기준",
                fraction=_frac(m["f"]), mode="add")


@clause(r"(?:이 (?:기준|표)에 )?명시되지 (?:아니한|않은) (?:사항|위반 ?행위)[^.]{0,70}?(?:가장 )?(?:유사한|비슷한) (?:사항|위반 ?행위)"
        r"[^.]{0,30}?(?:에 따라|에 준하여) 처분한다")
def _by_likeness(m):
    like = re.findall(r"(?:이 (?:기준|표) ?중 )?(?:가장 )?(?:유사한|비슷한) (?:사항|위반 ?행위)", m[0])[-1]
    return _rec("reference", scope="not named in the standards", ref=like)


# ---- a sanction set for a numbered violation. The sentence is held: the segment stays partial for a reader that does
# not apply these kinds (`_sentence`)
def _held(rec: dict) -> dict:
    rec["_held"] = True
    return rec


@clause(r"(?:같은 위반 ?행위로 )?최근 (?P<y>\d+)년간 (?P<n>\d+)회 위반인 경우에는 (?P<what>[가-힣]{2} ?(?:취소|폐쇄))(?:한다|를 한다)")
def _at_count(m):
    return _held(_rec("step_sanction", conditions=[{"mark": "", "text": m.group(0), "of": "inline"}], count=m["n"],
                      years=m["y"], sanction=m["what"]))


@clause(r"(?P<y>\d+)년 (?:이)?내에 같은 내용(?:의 위반 ?행위)?(?:을|를) (?P<n>\d+)차 이상 위반하는 경우의 처분 ?기준은 각각 (?P<use>\d+)차 위반 시의 "
        r"처분 ?기준에 따른다(?:\((?P<k>[가-힣]{2}정지)의 경우 각각 (?P=use)차 위반 시 처분 ?기준의 (?P<t>\d+)배로 한다\))?")
def _past_last_step(m):
    return _held(_rec("step_sanction", conditions=[{"mark": "", "text": m.group(0), "of": "inline"}], count=m["n"],
                      or_more="yes", years=m["y"], use_step=m["use"], times=m["t"] or "",
                      times_for=m["k"] or ""))


@clause(r"(?P<from>[가-힣]{2}취소(?: 또는 [가-힣]{2}취소)?)인 경우에는 (?P=from) 전 차수의 행정 ?처분이 (?P<prev>[가-힣]{2}정지(?: 또는 [가-힣]{2}정지)?)"
        r"이면 그 처분 ?기준의 (?P<t>\d+)배 (?P<m>이하|이상)의 (?P<to>[가-힣]{2}정지(?: 또는 [가-힣]{2}정지)?)(?:으)?로 감경"
        r"(?:\((?P<exc>[^()]*?)(?:은|는)? 제외한다\))?할 수 있다")
def _times_previous(m):
    rec = _rec("step_replacement", "may", conditions=[{"mark": "", "text": m.group(0).split("(")[0], "of": "inline"}],
               to=m["to"], times=m["t"], of_step="previous", previous=m["prev"],
               mode="up_to" if m["m"] == "이하" else "at_least", **{"from": m["from"]})
    if m["exc"]:
        _add(rec, "unless", m["exc"])
    return _held(rec)


@clause(r"(?P<lead>(?:개별 ?기준의 )?(?P<n>\d+)차 위반에 대한 행정 ?처분 중 [가-힣]{2} ?정지(?:을|를) 받은 후 다시 위반한 경우)에는 (?P=n)차의 행정 ?처분 ?기준에 "
        r"(?P=n)차 위반 시의 행정 ?처분 ?기준의 (?P<f>" + FRAC + r")까지(?:를)? 가중한다")
def _raise_past_last(m):
    return _rec("aggravation", "must", conditions=[{"mark": "", "text": m["lead"], "of": "inline"}], object="처분기준",
                fraction=_frac(m["f"]), mode="up_to")


@clause(r"(?:다만, )?가중하더라도 그 (?P<what>[가-힣]{2}정지 ?기간)은 (?P<v>\d+(?:개월|년|일))(?:을|를) (?:넘을|초과할) 수 없다")
def _cap_even_raised(m):
    return _rec("cap", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})


# ---- a sanction put beside the heaviest one
@clause(r"(?:(?:다만|이 경우),? )?(?P<cond>(?:위반 ?행위가 (?:둘|2) ?이상인 경우(?:로서)?,? )?(?:그에 (?:해당|따)(?:하|른)는? )?(?:둘|2) ?이상의 (?:행정 ?)?(?:처분 ?)?(?:기준)? ?중(?:에)? "
        r"(?P<inc>경고|시정 ?명령|주의)(?:\(또는 (?P<inc2>경고|시정 ?명령)\))?(?:이|가) 포함되어 있는 (?:경우|때))(?:에는)? (?P<add>경고|시정 ?명령|주의)(?:을|를) (?:함께 |병과하여 )(?:부과|처분)?"
        r"(?P<v>할 수 있다|한다|해야 한다|하여야 한다)")
def _added(m):
    return _rec("added_sanction", "may" if "수 있" in m["v"] else "must", scope="several violations",
                conditions=[{"mark": "", "text": m["cond"], "of": "inline"}], sanction=m["add"],
                included=m["inc"] + (f" 또는 {m['inc2']}" if m["inc2"] else ""))


# ---- violations repeated while the disposition is being made: a fraction of the standard for each
_GROUP = r"\((?:[^()]|\([^()]*\))*\)"
_ATOM = r"(?:" + _GROUP + r"|(?!다만|수 있|하되|마다)[^.()])"


@clause(r"(?:다만,? )?(?:(?P<aside>[" + _HANGUL + r"]목)에도 불구하고 )?(?P<cond>" + _ATOM + r"*?처분" + _ATOM + r"*?절차" + _ATOM + r"*?(?:같은|동일) ?(?:한 )?(?:사항|위반 ?행위)" + _ATOM + r"*?(?:경우|때)(?:에는)?) "
        r"(?:(?P<lim>\d+)개월의 범위에서 )?(?:그 )?위반 ?(?:한 )?횟수마다 (?:해당 )?(?:행정 ?)?처분 ?기준의 (?P<frac>" + FRAC + r")(?:씩)?(?:을|를)? ?"
        r"(?P<v>더하여 (?:행정 ?)?처분하되, 그 상한 기간은 (?P<top>\d+개월)(?:을|를) 초과할 수 없다|(?:더하여|가중하여) (?:행정 ?)?처분(?:한다|할 수 있다)|까지 (?:더하여 처분|가중)(?:한다|할 수 있다)|(?:더|가중)한다)")
def _per_repetition(m):
    rec = _rec("per_repetition", "may" if "수 있" in m["v"] else "must", scope="repeated during the procedure",
               conditions=[{"mark": "", "text": re.sub(r"(경우|때)에는$", r"\1", m["cond"]), "of": "inline"}],
               fraction=_frac(m["frac"]), base="처분기준", mode="up_to" if m["v"].startswith("까지") else "add",
               cap=m["lim"] or (m["top"] or "").removesuffix("개월"), cap_unit="개월" if m["lim"] or m["top"] else "")
    if m["aside"]:
        rec["sets_aside"] = m["aside"]
    return rec


# ---- an amount for each ground, up or down
_DURATION = r"\d+ ?(?:개월|일)"
_AMOUNT = r"(?:\d[\d,]*(?:억|천|백|만)* ?){1,3}원"
_BOTH_WAYS = r"(?:감경 또는 가중|가중 또는 감경)"


def _each_way(value: str, money: str | None, conditions: list) -> list[dict]:
    return [_rec(k, "must", conditions=[dict(c) for c in conditions], mode="per_ground", value=value, money=money)
            for k in ("aggravation", "reduction")]


@clause(r"(?P<cond>감경 또는 가중 사유에 해당하는 경우)(?:에는)? 각 사유마다 (?:영업|업무|사업) ?정지 ?기간에서 (?P<v>" + _DURATION + r")씩 " + _BOTH_WAYS +
        r"(?:\((?:과징금|과태료)의 경우 (?P<m>" + _AMOUNT + r")(?:을|를) " + _BOTH_WAYS + r"\))?한다")
def _per_ground(m):
    return _each_way(m["v"], m["m"], [{"mark": "", "text": m["cond"], "of": "inline"}])


@clause(r"다만,? (?P<cond>(?:영업|업무|사업) ?정지 ?기간이 " + _DURATION + r"인 경우)에는 (?P<v>" + _DURATION + r")(?:\((?:과징금|과태료) (?P<m>" + _AMOUNT + r")\))?(?:을|를) " + _BOTH_WAYS + r"한다")
def _per_ground_short(m):
    got = _each_way(m["v"], m["m"], [{"mark": "", "text": m["cond"], "of": "inline"}])
    for r in got:
        r["instead_of"] = m["cond"]
    return got


# ---- a heavier disposition after dispositions already received
_TAKEN = r"(?P<to>(?:(?:등록|허가|면허)(?:을|를)? ?취소|(?:[가-힣]{2,6} )?지정을 취소))"


@clause(r"(?:비고 ?[:：] ?)?(?:법 [^.]{0,40}?에 따라 )?(?P<cond>최근 \d+년간 \d+회(?: 이상)?(?:의)? (?P<from>(?:영업|업무|사업) ?정지)(?: ?처분)?(?:을)? 받은 (?:사실|적)이 있는 [^.]*?경우)에는 "
        + _TAKEN + r"(?P<v>해야 한다|하여야 한다|한다|할 수 있다)")
def _heavier(m):
    return _rec("replacement", "may" if "수 있" in m["v"] else "must", conditions=[{"mark": "", "text": m["cond"], "of": "inline"}],
                mode="replace", direction="heavier", **{"from": _stops(m["from"]), "to": re.sub(r"(?:을|를) ?", "", m["to"])})


# ---- "…업무정지인 때에는 …줄일 수 있고, 지정취소에 해당하는 때에는 … 업무정지로 줄일 수 있다": the second clause
@clause(r"(?:(?:그 )?(?:행정 ?)?처분 ?기준이 )?(?P<from>(?:해당 )?(?:품목 ?)?" + _CANCEL + r")에 해당(?:하는|할) 때에는 (?:이를 )?"
        r"(?P<a>" + _DUR + r") ?이상(?: ?(?P<b>" + _DUR + r") ?이하)?의 (?P<to>(?:업무|품목|영업|자격) ?정지)로 (?:(?:감경|줄)(?:일 수 있다|할 수 있다)|할 수 있다)")
def _cancel_to_range(m):
    source = re.sub(r"^해당 |(?<=허가)의 | ", "", m["from"])
    p = {"from": source, "to": _stops(m["to"])}
    p.update(mode="range", min=m["a"], max=m["b"]) if m["b"] else p.update(mode="at_least", value=m["a"], upper="not stated")
    return _rec("replacement", "may", conditions=_quoted(m["from"] + "에 해당하는 때"), **p)


# ---- ceilings and a sum said as a sentence of their own, usually a proviso (`qualify` ties it to the sentence before)
_PERIOD_OF = r"\d+ ?(?:개월|년|일)"


@clause(r"(?:다만,? )?(?P<v>" + _PERIOD_OF + r")(?:을|를) (?:초과할|넘을) 수 없다")
def _cap_bare_period(m):
    rec = _rec("cap", object="period", value=m["v"], limit={"kind": "fixed", "value": m["v"]})
    rec["needs"] = "aggravation"     # says nothing of what it limits: read only after a raising it can be tied to
    return rec


@clause(r"(?:다만,? )?(?P<what>(?:과징금|과태료)의 총액)은 (?P<v>(?:\d[\d,]*(?:억|천|백|만)* ?){1,3}원)(?:을|를) (?:초과할|넘을) 수 없다")
def _cap_total(m):
    return _rec("cap", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:이 경우,? )?(?:그 )?합산(?:한)? (?P<what>(?:[가-힣]{1,6} )?(?:[가-힣]{0,6} ?)?기간)(?:은|이) (?P<v>" + _PERIOD_OF
        + r")(?:을|를) (?:초과|넘)(?:할|는|하는) (?:때|경우)(?:에는)? (?P=v)(?:으)?로 한다")
def _cap_summed(m):
    return _rec("cap", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})


@clause(r"(?:다만,? )?(?P<v>" + _PERIOD_OF + r")(?:을|를) (?:넘지|초과하지) (?:않는|아니하는) 범위에서 각 처분 ?기준을 합산하여 처분할 수 있다")
def _sum_up_to(m):
    return [_rec("sum_of_several", "may", scope="several violations", mode="periods summed"),
            _rec("cap", scope="several violations", object="period", value=m["v"],
                 limit={"kind": "fixed", "value": m["v"]})]


@clause(r"(?P<from>(?:[가-힣]{2,6} )?(?:승인|허가|등록|지정) ?취소)인 경우(?:에는)? (?P<a>" + _DUR + r") ?이상 (?P<b>" + _DUR
        + r") ?이하의 (?P<to>(?:운행|영업|업무|자격|사업) ?(?:제한|정지))(?: ?처분)?(?:으)?로 (?:감경할|줄일) 수 있다")
def _cancel_named_to_range(m):
    return _rec("replacement", "may", conditions=_quoted(m["from"] + "인 경우"), mode="range", min=m["a"], max=m["b"],
                **{"from": m["from"], "to": _stops(m["to"])})


# ---- the lighter sanction for a named one, under the reduction of the sentence before
@clause(r"(?:이 경우,? )?(?P<from>견책|경고)(?:을|를) 감경하는 경우에는 (?P<to>경고|주의|훈계)(?:으)?로 감경"
        r"(?:하고, (?P<when>그 처분이 (?P<what>(?:업무|영업|자격) ?정지)인 경우)에는 가중한 (?P=what) ?기간(?:은|이) (?P<v>\d+(?:개월|일|년))(?:을)? (?:초과할|넘을) 수 없다|한다)")
def _lighter_for_named(m):
    out = [_rec("replacement", "may", mode="replace", **{"from": m["from"], "to": m["to"]})]
    if m["v"]:
        out.append(_rec("cap", conditions=_quoted(m["when"]), object="period", value=m["v"],
                        limit={"kind": "fixed", "value": m["v"]}))
    return out


# ---- a lighter sanction in a range, for a cancellation
@clause(r"(?P<from>" + _CANCEL + r"(?:(?:, |ㆍ| 또는 | 및 )" + _CANCEL + r")*)(?: ?처분)?인 경우에는 (?P<what>(?:업무|영업|사업|자격|검사업무) ?정지)(?: ?처분)? (?P<a>" + _DUR + r") ?이상의 범위에서 (?:감경할|줄일) 수 있다")
def _replace_range(m):
    return _rec("replacement", "may", conditions=_quoted(m["from"] + "인 경우"), mode="at_least", value=m["a"],
                upper="not stated", **{"from": m["from"], "to": _stops(m["what"])})


@clause(r"(?:(?P<actor>" + ACTOR + r") )?(?P<items>제\d+호 ?[" + _HANGUL + r"]목(?:(?:ㆍ|, | 및 )[" + _HANGUL + r"]목)*)에 따른 (?:행정 ?)?처분 중 (?P<nth>(?P<n>\d+)차 이상 위반을 이유로 (?P<from>" + _CANCEL + r")(?: ?처분)?(?:을|를) 해야 하는 경우)로서 "
        r"(?P<cond>" + _PRE + r"*?경우)에는 (?P<what>(?:업무|영업|사업|자격) ?정지) ?(?P<v>" + _DUR + r")(?: ?처분)?(?:으)?로 (?:감경|줄)(?:일 수 있다|할 수 있다)")
def _replace_after_count(m):
    return _rec("replacement", "may", conditions=[{"mark": "", "text": m["nth"], "of": "inline"},
                                                 {"mark": "", "text": m["cond"], "of": "inline"}],
                mode="exact", value=m["v"], **{"from": m["from"], "to": _stops(m["what"])})


# read only under a sentence of its item that reduces (`parse`): "N일 이상의 정지를 명할 수 있다" alone says no reduction
RE_ORDERED_INSTEAD = re.compile(r"(?P<from>(?:사업 ?의? ?폐지|" + _CANCEL + r"))의 경우에는 (?P<a>\d+ ?(?:개월|일|년)) ?이상의 (?P<what>(?:업무|영업|사업)? ?정지)(?: ?처분)?(?:을|를) 명할 수 있다\.?")


@clause(RE_ORDERED_INSTEAD.pattern.removesuffix(r"\.?"))
def _ordered_instead(m):
    rec = _rec("replacement", "may", mode="at_least", value=m["a"], upper="not stated",
               **{"from": m["from"], "to": _stops(m["what"])})
    rec["under_reduction"] = True
    return rec


# ---- the items a proviso takes out of the rule before it
@clause(r"다만,? (?P<items>제\d+호 ?[" + _HANGUL + r"]목(?:부터 [" + _HANGUL + r"]목까지|(?:(?:ㆍ|, | 및 )[" + _HANGUL + r"]목)*))(?:에)? ?해당하는 경우(?:는|에는) (?:제외한다|그렇지 않다|그러하지 (?:아니하다|않다))")
def _items_out(m):
    words = re.sub(r"^(제\d+호) ", r"\1", m["items"])
    rec = _rec("exclusion", what="items left out of the rule before", conditions=[{"mark": "", "text": words, "of": "inline"}])
    rec["items_out"] = words
    return rec


# ---- floors and ceilings that were not read: they are on record as partial, so that nothing is computed past them
RE_FLOOR_WORD = re.compile(r"(?<![투지이인저강])하한|최저 ?(?:한도|금액|액)|최소 ?(?:금액|한도)|(?:원|금액) 미만으로 (?:할|줄|감경|낮|부과)|미만으로 (?:할|줄일|감경할|낮출) 수 없")
# words that name a maximum or a minimum and set none: the delegation bracket, and an amount below the actual-cost ceiling
RE_NO_LIMIT = re.compile(r"[(][^()]{0,20}상한ㆍ하한을 정하[^()]*[)]|(?:실비 )?상한액(?:에도 불구하고|보다)")
RE_CAP_WORD = re.compile(r"(?<![배보부수입계이예인감변손담대])상한(?!일수|연령|제|액기준|기준|압력| ?대수)|최고 ?(?:한도|금액|액)|원(?:을|를)? ?(?:초과할|넘을) 수 없|원(?:을|를)? ?(?:초과하지|넘지) 못")


def mark_limits(segments: list[dict], rules: list[dict]) -> int:
    """A record with `unparsed` for each floor or ceiling word of a sentence not fully read that no record states;
    the number of such sentences."""
    marked = 0
    for s in segments:
        if s["status"] not in ("partial", "none"):
            continue
        here = [r for r in rules if r.get("where") == s.get("where") and r.get("path") == s["path"]
                and r["source"] == s["text"]]
        new = []
        for kind, words in (("floor", RE_FLOOR_WORD), ("cap", RE_CAP_WORD)):
            if words.search(RE_NO_LIMIT.sub("", s["text"])) and not any(r["kind"] == kind for r in here):
                r = _rec(kind)
                r.update(source=s["text"], unparsed=s["text"], path=s["path"], where=s.get("where"), origin="mark")
                new.append(r)
        rules += new
        marked += bool(new)
    return marked


# discretion by a share, in the many spellings of "the … may be raised or lowered within F of …"
_CIRC = (r"(?:이 경우,? )?(?:(?P<subject>(?:업무|영업) ?정지)는 )?(?:(?P<actor>" + ACTOR + r") )?"
         r"(?P<lead>(?:(?!다만|다\. |수 있|수 없|하되|하며,|따르|상한|\d분의|범위에서|범위 ?내|무거운|중한|(?:둘|2) ?이상의 (?:처분|위반))[^.])*?"
         r"(?:경우(?:\([^()]*\))?(?:에는|로서|에)?|때에는|때에|고려하여|에 해당하는 사유|다음의 구분에 따라|사람에 대해서는),? )?"
         r"(?P<aside>(?:제\d+호(?:의 개별 ?기준)?(?: ?(?:및|ㆍ) ?제\d+호)?의? ?(?:개별 ?)?기준에도 불구하고) )?")
_AMOUNT = (r"(?:(?:그 |해당 |그 해당 )?(?:(?:업무|영업|자격|사업|효력|지정|운영|조업|운행|사용|공항 ?운영)? ?(?:[가-힣ㆍ]{0,8}(?:정지|제한))? ?(?:처분)? ?기간|"
           r"(?:과태료|과징금)(?: ?부과)?(?: ?금액)?|(?:(?:업무|영업|자격|사업) ?(?:정지|제한) ?)?(?:행정 ?)?처분(?: ?기준)?|금액)|"
           r"(?:(?:그 |해당 )?(?!무거운|중한|가벼운)[가-힣ㆍ]{0,8} ?(?:제한|금지|정지|참여 ?제한|거래 ?정지|지원 ?중단)? ?(?:기간|처분일수|부과액)))")
_OF = r"(?:(?P<src>제\d+호(?:(?! 범위|\d분의)[^.]){0,40}?(?:에 ?따른|에서? ?정한|에 ?따라 산정(?:된|한))) )?"
_ONLY = r"(?P<only>\((?:[^()]*?(?:해당한다|한정한다))\))?"
_WITHIN = r"(?:의)? ?(?:이하의? )?(?:범위(?:에서|내에서| 안에서| 내에서| 내에서)|까지)"
_THEN = r"(?: (?:(?:그 |해당 )?[가-힣]{0,6} ?(?:금액|기간|처분|일수|과태료|과징금)(?:을|를)|이를))?"
_BOTHWAYS = (r"(?:(?:가중 또는 (?:감경|경감)|(?:감경|경감) 또는 가중|(?:가중|늘리)거나 (?:감경|경감)|(?:감경|경감)하거나 가중)(?:하여 (?:부과|처분))?할 수 있다|"
             r"(?:늘리거나 줄여|줄이거나 늘려) ?(?:부과|처분)?할 수 있다|(?:늘리거나 줄일|줄이거나 늘릴) 수 있다)")
_ONEWAY = (r"(?:(?:감경|가중|경감)(?:하여)?(?: ?부과| ?처분)?할 수 있다|(?:줄여서?|늘려서?) ?(?:부과|처분)?할 수 있다|(?:줄일|늘릴) 수 있다)")
_ADJUST = r"(?P<tail>" + _BOTHWAYS + "|" + _ONEWAY + r")"


def _adjusted(m, frac: str, obj: str, **extra) -> list[dict]:
    words = m["tail"]
    kinds = ("aggravation", "reduction") if re.search("거나|또는", words) else \
        ("aggravation",) if re.search(UP, words) else ("reduction",)
    lead = (m["lead"] or "").strip()
    out = []
    for k in kinds:
        subject = m.groupdict().get("subject")             # "업무정지는 …": the rule is of that sanction only
        cond = _quoted(lead) + _quoted((m.groupdict().get("only") or "").strip("()")) + \
            (_quoted(f"그 처분이 {_stops(subject)}인 경우") if subject else [])
        r = _rec(k, "may", scope=m.groupdict().get("src") or "", conditions=cond, object=obj.strip(), fraction=_frac(frac),
                 actor=(m["actor"] or "").rstrip("은는"), mode="up_to" if frac else "unstated", **extra)
        r["grounds_announced"] = "다음" in lead
        out.append(r)
    return out


@clause(_CIRC + SRC + r"(?P<obj>" + _AMOUNT + r")" + _ONLY + r"(?:의)? ?(?P<frac>" + FRAC + r")" + _WITHIN + _THEN + " " + _ADJUST)
@clause(_CIRC + SRC + r"(?P<obj>" + _AMOUNT + r")" + _ONLY + r"(?:을|를) (?:그 처분 ?기준의 )?(?P<frac>" + FRAC + r")" + _WITHIN + _THEN + " " + _ADJUST)
@clause(_CIRC + SRC + r"(?:정한 |따른 )?(?:금액|과태료|과징금)(?:의)? (?P<frac>" + FRAC + r")" + _WITHIN + r" (?P<obj>" + _AMOUNT + r")(?:을|를) " + _ADJUST)
@clause(_CIRC + _OF + r"(?P<obj>" + _AMOUNT + r")" + _ONLY + r"(?:의)? ?(?P<frac>" + FRAC + r")" + _WITHIN + _THEN + " " + _ADJUST)
@clause(_CIRC + _OF + r"(?P<obj>" + _AMOUNT + r")" + _ONLY + r"(?:을|를) (?P<frac>" + FRAC + r")" + _WITHIN + _THEN + " " + _ADJUST)
def _by_share(m):
    return _adjusted(m, m["frac"], m["obj"])


# lowered or waived altogether
@clause(_CIRC + SRC + r"(?P<obj>" + _AMOUNT + r")(?:을|를) (?:(?P<frac>" + FRAC + r")" + _WITHIN + r" )?"
        r"(?P<tail>(?:줄여 부과하거나|줄이거나|감경하거나|감경 또는) ?면제할 수 있다)")
def _or_waive(m):
    out = _adjusted(m, m["frac"] or "", m["obj"], waiver="allowed")
    return [r for r in out if r["kind"] == "reduction"]


# a cancellation a lighter sanction may take the place of
_TO = r"(?:시정 ?명령|시정 ?조치|시정 ?권고|경고|주의|(?:업무|영업|사업) ?정지)"
_FROM = r"(?:[가-힣]{0,8}(?:취소|폐쇄)(?:(?:나|ㆍ| 또는 ) ?[가-힣]{0,8}(?:취소|정지|폐쇄))*|(?:업무|영업|사업) ?정지)"


@clause(_CIRC + SRC + r"(?P<from>" + _FROM + r")(?: ?처분)?(?:을|를) (?P<to>" + _TO + r"(?: 또는 " + _TO + r")?)(?: ?처분| 조치)?(?:으)?로"
        r"(?:, (?P<from2>" + _FROM + r")(?: ?처분)?(?:을|를) (?P<to2>" + _TO + r"(?: 또는 " + _TO + r")?)(?: ?처분| 조치)?(?:으)?로)? (?:감경|경감)할 수 있다")
def _instead(m):
    lead = (m["lead"] or "").strip()
    pairs = [(m["from"], m["to"])] + ([(m["from2"], m["to2"])] if m["from2"] else [])
    out = []
    for source, to in pairs:
        for one in re.split(r"나 |ㆍ| 또는 ", source):
            r = _rec("replacement", "may", scope=m["src"] or "", conditions=_quoted(lead), mode="replace",
                     **{"from": one.strip(), "to": to})
            r["grounds_announced"] = "다음" in lead
            out.append(r)
    return out


# the lighter of two suspensions of one kind added to the heavier, and the sum of the standards as the ceiling
@clause(r"(?:다만, )?(?P<lead>(?:둘|2) ?이상의 처분 ?기준이 (?:동일한|같은) (?P<s>" + _STOPS + r")인 경우)에는 무거운 처분의 (?P=s) ?기간에 "
        r"가벼운 처분의 (?P<f>" + FRAC + r")까지 (?P<v>가중할 수 있다|가중한다)")
def _lighter_added(m):
    return _rec("aggravation", "may" if "있" in m["v"] else "must", scope=f"several violations all {_stops(m['s'])}",
                object="heaviest standard", fraction=_frac(m["f"]), fraction_of="each other standard", mode="up_to")


@clause(r"(?:이 경우,? )(?:그 )?처분의 기간은 각 처분 ?기준을 합산한 기간을 (?:초과할|넘을) 수 없다")
def _not_over_sum(m):
    return _rec("cap", scope="several violations", value="sum of the separate standards", limit={"kind": "sum_of_parts"})


# a window stated for the items it names
@clause(r"(?P<items>제\d+호(?: ?[가-힣]목)(?:(?:ㆍ|, | 및 )[가-힣]목)*)(?:을|를) 적용할 때에는 위반 ?행위의 횟수에 따른 [^.]{0,30}?(?:부과|처분) ?기준은 "
        r"최근 (?P<n>\d+)년간 같은 위반 ?행위로 [^.]{0,30}?(?:처분|부과)(?:을|를) 받은 경우에 적용한다")
def _window_for(m):
    r = _rec("repeat_window", years=m["n"], same="same violation",
             conditions=[{"mark": "", "text": m["items"], "of": "items"}])
    r["items"] = {"only": m["items"]}
    return r


# a window that counts in periods of its own, for the items it names
@clause(r"(?P<items>제\d+호[가-힣]목)의 위반 ?행위의 횟수에 따른 [^.]{0,30}?(?:부과|처분) ?기준은 [^.]{5,90}?\d+년 단위로 그 위반 ?행위에 해당할 때마다 적용한다")
def _window_units(m):
    r = _rec("repeat_window", scope=m["items"], conditions=[{"mark": "", "text": m["items"], "of": "items"}])
    r["items"] = {"only": m["items"]}
    return _held(r)



# ---- sentences --------------------------------------------------------------------------------------------------
# endings that join two clauses -> the final form the clause patterns also accept (they list "-고/-며/-되" themselves)
RE_JOIN = re.compile(r"(?<=따르고), |(?<=따르며),? |(?<=따르되), |(?<=있되), |(?<=있고), |(?<=있으며), |(?<=적용하고), |(?<=적용하며), |"
                     r"(?<=처분하되), |(?<=한다\)), |(?<=부과하며), |(?<=처분하며), |(?<=수 있고), |(?<=수 있으며), |(?<=말하며), |(?<=수 없으며), |"
                     r"(?<=수 있되), |(?<=도록 하되), |(?<=에서 늘리고), |(?<=더하여 처분하되), |(?<=까지 가중하되), |(?<=수 있으나), |(?<=로 보며), |(?<=의하고), |(?<=의하며), |(?<=의하되), |(?<=가중하며), |(?<=가중하고), |(?<=으로 하고), |(?<=부과하되), |(?<=적용하되), |(?<=버리며), ")
_FINAL = (("수 있도록 하되", "수 있다"), ("에 따르고", "에 따른다"), ("에 따르며", "에 따른다"), ("할 수 있고", "할 수 있다"), ("수 있고", "수 있다"), ("수 있되", "수 있다"), ("처분하되", "처분한다"), ("가중하되", "가중한다"), ("수 있으나", "수 있다"), ("로 보며", "로 본다"), ("으로 하고", "으로 한다"), ("부과하되", "부과한다"), ("적용하되", "적용한다"), ("버리며", "버린다"), ("에 의하고", "에 의한다"), ("에 의하며", "에 의한다"), ("에 의하되", "에 의한다"), ("가중하며", "가중한다"), ("가중하고", "가중한다"), ("수 없으며", "수 없다"), ("수 있으며", "수 있다"), ("늘리고", "늘린다"))


def _clean(s: str) -> str:
    """Spacing and dots unified, and brackets that only name a short form removed (they change no number)."""
    s = re.sub(r"[․·‧∙•]", "ㆍ", " ".join(s.split()))
    s = s.replace("그중", "그 중")
    s = re.sub(r"\((?:이하 )(?:(?!다만|제외|한정|포함|아니)[^()])*?(?:라 한다|이라 한다|같다)\)", "", s)
    return s.strip()


# ---- qualifiers: exceptions and ceilings in brackets, and the items a sentence is about --------------------------
RE_EXCEPT = re.compile(r"[(\[](?P<x>(?:[^()\[\]]|\([^()]*\))*?)(?:은|는|을|를)? ?(?:각각 )?제외(?:한다|하며|하고|함)?\.?[)\]]")
RE_PAREN_CAP = re.compile(r"\((?:(?:가중|늘)[가-힣]* (?:(?:[가-힣]{0,6} ?정지 ?)?(?:처분 ?)?기간(?:은|는)|경우에(?:도|는)|경우라도) ?"
                          r"(?P<v>\d+(?:개월|년|일))(?:을|를) (?:초과할|넘을) 수 없다|최대 (?P<v2>\d+(?:개월|년|일))(?:으로|로)? (?:한정한다|한다)|"
                          r"(?P<v3>\d+(?:개월|년))(?:을|를) 초과하는 경우에는 (?P=v3)(?:을|로|으로) (?:말한다|한다))"
                          r"(?:\. 이하(?: 이 [호목]에서)? 같다)?\)")
_QUALIFIABLE = {"reduction", "aggravation", "replacement", "heaviest", "sum_of_several", "cap", "floor", "exclusion"}
_ITEM = r"(?:[가-하]목(?:\d+\))*|\d+\))"
_HO = r"(?:제\d+호(?:의)?(?: ?개별 ?기준)?(?:의)? ?)"
ITEMS = (_HO + r"?[가-하]목(?:\d+\))*(?:(?:ㆍ|, | 및 | 또는 |부터 |까지의 |까지 및 |까지, )(?:(?:같은 호|제\d+호) ?)?" + _ITEM +
         r")*(?:까지)?")
RE_ITEM_LIMIT = re.compile(r"(?P<items>" + ITEMS + r")(?:의 개별 ?기준)?(?:에 ?따른|에서 정한|에 ?의한|의) "
                           r"(?:행정)?(?:처분|과태료|과징금|(?:업무|영업|자격|사업|효력)? ?정지|참여 ?제한|입찰참가)")
RE_NAMES_ITEM = re.compile(r"[가-하]목")
_LIMITABLE = ("reduction", "aggravation", "replacement")


def exceptions(text: str) -> tuple[str, list[str]]:
    """(text without its bracketed "…는 제외한다", what each of them excepts)."""
    found = [re.sub(r"(경우)에는$", r"\1", m["x"].strip()) for m in RE_EXCEPT.finditer(text) if m["x"].strip()]
    return (" ".join(RE_EXCEPT.sub("", text).split()), found) if found else (text, [])


def _add(rec: dict, key: str, text: str, of: str = "inline") -> None:
    have = rec.setdefault(key, [])
    if not any(c.get("text") == text for c in have):
        have.append({"mark": "", "text": text, "of": of})


def _numbered(words: str) -> str:
    """"제2호의 개별기준 가목" -> "제2호가목"."""
    return re.sub(r"^(제\d+호)(?:의)?(?: ?개별 ?기준)?(?:의)? ?", r"\1", words)


def _sibling(segments: list[dict], s: dict, mok: str) -> bool:
    """Is there a general rule with this mark beside the sentence's own item?"""
    path = s["path"]
    return bool(path) and any(
        x.get("where") == s.get("where") and len(x["path"]) >= len(path) and x["path"][:len(path) - 1] == path[:-1]
        and x["path"][len(path) - 1].rstrip(".)") == mok for x in segments)


def _own_number(path: list) -> str:
    return f"제{path[0].rstrip('.')}호" if len(path) > 1 and re.fullmatch(r"\d+\.", path[0]) else ""


def qualify(segments: list[dict], rules: list[dict]) -> None:
    """Puts what limits a record into fields of its own; running it twice changes nothing.

    An exception written inside a condition moves to `unless`, so denying it cannot deny the condition. A sentence
    about certain items of the individual standards ("제2호나목에 따른 처분") gives its records `items` and a condition
    of kind "items" with the same words, and a following "이 경우" sentence takes them over. A mark without the number
    of its 호 ("가목 및 나목에 따른 처분") names the general rules beside the sentence, under which every disposition
    is made, and limits nothing. A "이 경우" sentence of a reduction also takes the conditions of the one before it."""
    for r in rules:
        for c in [c for c in r["conditions"] if c.get("of") == "inline"]:
            text, found = exceptions(c["text"])
            if found:
                c["text"] = text
                for x in found:
                    _add(r, "unless", x)
    before: dict = {}                                # (where, path) -> (items, reduction conditions) of the sentence
    for s in segments:
        here = [r for r in rules if r.get("where") == s.get("where") and r.get("path") == s["path"]
                and r["source"] == s["text"]]
        if not here:
            continue
        for r in here:
            for c in r.get("unless") or []:
                if not (RE_NAMES_ITEM.search(c["text"]) and re.fullmatch(ITEMS, c["text"])):
                    continue
                if not c["text"].startswith("제"):
                    m = re.search(r"(제\d+호)(?:의)?(?: ?개별 ?기준)? ?[(\[]\s*" + re.escape(c["text"]), s["text"])
                    number = m[1] if m else \
                        _own_number(s["path"]) if _sibling(segments, s, c["text"][0]) else ""
                    c["text"] = number + c["text"]
                c["text"] = _numbered(c["text"])
                have = r.get("items", {}).get("except", "")
                r.setdefault("items", {})["except"] = have if c["text"] in have else \
                    f"{have}, {c['text']}" if have else c["text"]
        m = RE_ITEM_LIMIT.search(exceptions(s["text"])[0])
        words, unsure = _numbered(m["items"]) if m else "", ""
        if words and not words.startswith("제"):
            words, unsure = "", "" if _sibling(segments, s, words[0]) else words
        follows = s["text"].startswith("이 경우")
        earlier = None
        if follows:
            earlier = before.get((s.get("where"), tuple(s["path"]))) or next(
                (v for (w, p), v in reversed(list(before.items()))
                 if w == s.get("where") and tuple(s["path"][:len(p)]) == p), None)
        if not words and earlier:
            words = earlier[0]
        for r in here:
            if r["kind"] in _LIMITABLE:
                if words:
                    r.setdefault("items", {})["only"] = words
                    _add(r, "conditions", words, "items")
                elif unsure:
                    _add(r, "conditions", unsure)
            if earlier and r["kind"] in ("reduction", "replacement"):
                for text in earlier[1]:
                    _add(r, "conditions", text, "carried")
        stated = [c["text"] for r in here if r["kind"] == "reduction" for c in r["conditions"]
                  if c.get("of") == "inline" and c.get("text")]
        if not follows:
            before.pop((s.get("where"), tuple(s["path"])), None)
            before[s.get("where"), tuple(s["path"])] = (words, stated)


# ---- round 8: forms that were left partly read
@clause(r"그 (?:구체적인|세부(?:적인)?) ?(?:(?:감경|가중) ?)?기준(?:은|는) [^.,]{2,40}?(?:이|가) (?P<by>규칙|고시|조례)(?:으)?로 정할 수 있다")
def _delegated(m):
    return []                                   # a power to make criteria: it states no rule and refers to no provision


# which period a surcharge is counted from: the one of the table, as raised or lowered
@clause(r"(?:[가-힣ㆍ0-9)“”\" ]{0,30}?)(?:기간|일수)[”\"]?(?:은|는|이란) (?:(?!다만|수 있|하며)[^.]){0,110}?(?:에 따(?:라|른)|로 정하는) "
        r"(?:(?!다만|수 있|하며)[^.()]){0,40}?(?:기간|일수)"
        r"(?:\((?:그 (?:기간|일수)을 )?[^()]{0,6}?(?:늘|줄|가중|감경)[^()]{0,60}?(?:기간|일수)(?:을 말한다|를 말한다)?\))?을 말(?:한다|하며)")
def _which_period(m):
    # `ref` is the source the period is taken from, `scope` the term being said: never the whole sentence
    said = re.match(r"(?P<term>.*?(?:기간|일수))[”\"]?(?:은|는|이란) (?P<source>.*)(?:에 따(?:라|른)|로 정하는) ",
                    re.sub(r"\([^()]*\)", "", m[0]))
    if not said:
        return None
    return _rec("reference", scope=said["term"].lstrip("“\""), ref=re.sub(r"^.*(?:고려하여|이후) |으$", "", said["source"]))


_ACT = (r"(?P<ref>(?:법|영) 제\d+조(?:의\d+)?(?:(?:의)?제\d+항)?(?:제\d+호)?(?:부터 제\d+항까지| 및 제\d+항| 및 같은 조 제\d+항)?"
        r"(?: 각 호 외의 부분)?)(?:의 규정)?")


@clause(r"(?:다만,? )?(?:(?:(?:가중하|늘리|늘려 부과하|업무 ?정지 ?기간을 합하)는 경우(?:에도|라도)?,?|각 업무 ?정지를 합산한 기간이) )?"
        + _ACT + r"(?:에 ?따른|에서 (?:정한|규정한)) (?P<what>(?:(?:행정 ?처분|업무 ?정지|영업 ?정지|등록 ?제한|과태료|과징금)(?: 금액)?(?:의)? ?)?"
        r"(?:기간|상한(?:액| 금액)?))(?:을|를) (?:넘을|초과할) 수 없다")
def _cap_act(m):
    return _rec("cap", object=m["what"], ref=m["ref"], limit={"kind": "statutory_maximum", "ref": m["ref"]})


@clause(r"(?:이 경우,? )?(?P<what>과태료(?:의)? ?총액)은 " + _ACT + r"에 ?따른 (?:해당 위반행위의 )?(?:과태료 )?금액을 (?:넘을|초과할) 수 없다")
def _cap_act_total(m):
    return _rec("cap", object=m["what"], ref=m["ref"], limit={"kind": "statutory_maximum", "ref": m["ref"]})


@clause(r"(?:다만,? )?" + _ACT + r"에 따라 (?P<v>\d+(?:개월|년|일))(?:을|를) (?:넘을|초과할) 수 없다")
def _cap_by_act(m):
    return _rec("cap", object="period", value=m["v"], limit={"kind": "fixed", "value": m["v"]})


@clause(r"다만,? (?P<cond>(?:(?!다만|다음|수 |하며,|하고,)[^.])+?)(?:에 대(?:해서|하여)(?:는)?|의 경우에(?: 대(?:해서|하여))?는|인 경우에는|에게는|에는) "
        r"(?:(?:(?:그 )?금액|해당 처분|과태료 금액|[가-힣 ]{0,12}제한 ?기간|제재 ?기간)(?:을|를) )?(?:줄일 수 없다|감경할 수 없다|"
        r"줄여서는 (?:안|아니) ?된다|감경(?:해서|하여서)는 (?:안|아니) ?된다|감경하지 (?:아니한다|않는다))")
def _no_reduction(m):
    cond = m["cond"].strip()
    if i := re.fullmatch(r"(?P<items>" + ITEMS + r")(?: ?\d\)(?:ㆍ\d\))*)?의 위반 ?행위", cond):
        conditions = [{"mark": "", "text": i["items"], "of": "items"}] if i.end("items") + 4 >= len(cond) else \
            [{"mark": "", "text": cond, "of": "inline"}]
    else:
        conditions = _quoted(cond)
    return _rec("exclusion", what="no reduction", conditions=conditions)


@clause(r"(?P<what>(?:(?!다만|30일)[^.])*?(?:감경|가중|경감|줄여|줄이|늘여|늘려|늘이|늘리)(?:(?!다만|30일)[^.])*?(?:경우(?:의)?|때)(?:(?!다만|30일)[^.])*?"
        r"(?:(?:산정|계산)할 때|기간을 산정할 때)?),? 1일 미만은 (?:처분 ?기간|처분 ?기준 산정|(?:영업|업무) ?정지 ?기간)에서 (?:이를 )?제외한다")
def _round_adjusted(m):
    return _rec("rounding", scope=m["what"], below="1일", mode="down")


@clause(r"(?:다만,? )?위반 ?행위가 (?:둘|2) ?이상인 경우(?:로서)?,? (?:그에 (?:해당|따)(?:하|른)는? )?"
        r"(?P<cond>(?:각각의 |각 )?처분 ?(?:기준|내용)이 모두 과징금(?: ?부과 ?처분)?인 경우|과징금 금액이 다른 경우)(?:에는)? "
        r"각 (?:(?:처분 ?기준(?:에 따른|에 갈음하는) )?과징금(?: 금액)?을|처분 ?기준을) (?:합산한|합한) 금액을 넘지 (?:않는|아니하는) 범위에서 "
        r"(?:가장 )?(?:무거운|중한) (?:처분 ?기준에 (?:해당|갈음)하는 )?과징금(?: 금액)?의 (?P<frac>" + FRAC + r")(?:의)? ?"
        r"(?:범위(?:에서|까지)|까지) (?P<tail>가중할 수 있다|가중한다|늘릴 수 있다)")
def _money_heaviest(m):
    may = "must" if m["tail"].endswith("가중한다") else "may"
    cond = _quoted(m["cond"]) if "모두" in m["cond"] else []          # a surcharge standing in for a period is not read
    out = [_rec("heaviest", scope="several violations", by="heaviest standard"),
           _rec("aggravation", may, scope="several violations", object="heaviest standard", fraction=_frac(m["frac"]),
                fraction_of="heaviest standard", mode="up_to", conditions=cond),
           _rec("cap", scope="several violations", value="sum of the separate standards",
                limit={"kind": "sum_of_parts"})]
    return out


# the dates the repeat window is counted between, in wordings `_basis` does not list
_NOT_WINDOW = r"(?:(?!다만|이내|\d+ ?(?:년|개월)|기간이)[^.,()])"


@clause(r"(?:이 경우,? )?(?:(?:기간의 계산|위반 ?(?:행위의 )?횟수(?:의)?(?: ?(?:적용|산정|계산))?|(?:행정처분 개별기준의 )?위반 횟수 적용|"
        r"(?:기준(?:의)? ?)?적용 ?일)(?:은|는) )?(?:(?:(?:같은|동일한) )?위반 ?(?:행위|사항)에 (?:대하여|대해서|대해|대한) )?"
        r"(?P<start>(?P<first>최초로 |최초의 |처음으로 )?" + _NOT_WINDOW + r"{0,40}?(?:받은 ?날|한 ?날|처분일|통보한 날|통보받은 날|"
        r"효력이 발생한 날))(?:\((?P<m1>(?:[^()]|\([^()]*\))*)\))?(?:과|부터) "
        r"(?:그 (?:(?:행정 ?)?처분(?:등)? |효력이 발생한 날 |통보 )?(?:후|이후)(?:에|의)? |처분 ?후 )?(?:한 )?(?:다시 )?(?:그 처분 후의 )?"
        r"(?:(?:같은|동일한)(?P<kind> 유형의)? )?(?:위반 ?(?:행위|사항)(?P<only>\([^()]*(?:후|이후)[^()]*\))?(?:를|을|로|가)? ?)?"
        r"(?:하여 |해서 )?(?:다시 )?(?:적발된|적발한) 날(?:\((?P<m2>(?:[^()]|\([^()]*\))*)\))?"
        r"(?:(?:을)? ?(?:각각 )?기준으로 (?:(?:하여 )?(?:위반 ?(?:행위의 )?(?:횟수를 )?|위반행위를 )?(?:계산|산정|적용)한다|한다)|로 한다)")
def _basis_dates(m):
    w = m["start"]
    start = "disposition_effective" if "효력" in w else "notice" if "통보" in w else \
        "disposition_received" if "받은" in w else "disposition"
    return _rec("repeat_count_basis", start=("first_" if m["first"] else "") + start, end="detected_again",
                only_after_disposition="yes" if m["only"] else "",
                same="same type of violation" if m["kind"] else "", start_words=w, day_means=m["m1"],
                detected_means=m["m2"])


@clause(r"(?:위반 ?행위(?:의|와)? ?(?:횟수|차수)에 따른 )(?:가중(?:된)? ?)?(?P<s>" + SANCTION + r"|부과)? ?(?:의 )?(?:가중(?:된|처분)? ?)?"
        r"(?:(?:부과|처분|행정 ?처분)?(?:의)? ?기준)(?:은|는) (?P<a>[^.]{2,80}?)(?:의 위반 ?행위에 대해서는|의 위반 ?행위의 경우에는|를 위반한 경우에는) "
        r"최근 ?(?P<n>\d+)년 ?간, 그 밖의 위반 ?행위(?:에 대해서는|의 경우에는) 최근 ?(?P<n2>\d+)년 ?간 (?P<same>(?:같은|동일한)(?: 유형의)?) 위반 ?행위로 "
        r"(?:" + SANCTION + r")(?:을|를)? ?(?:받은|받는) 경우에 적용한다")
def _window_split(m):
    same = "same type of violation" if "유형" in m["same"] else "same violation"
    named = m["a"].strip()
    mine = _rec("repeat_window", scope=m["s"] or "", years=m["n"], same=same)
    other = _rec("repeat_window", scope=m["s"] or "", years=m["n2"], same=same)
    if re.fullmatch(ITEMS + r"(?: 및 같은 호 " + ITEMS + r")?(?:\d\)(?:ㆍ\d\))*)?", named):
        mine["items"], mine["conditions"] = {"only": named}, [{"mark": "", "text": named, "of": "items"}]
        other["items"] = {"except": named}
    else:
        mine["conditions"] = [{"mark": "", "text": named, "of": "inline"}]
    other["unless"] = [{"mark": "", "text": named, "of": "inline"}]
    return [mine, other]


# one disposition put in the place of another, for the kind of sanction named
_TO = (r"(?P<%s>(?:\d+(?:일|개월) 이상의 )?[^.,\d]{2,60}?(?:명령|취소|정지(?: 또는 (?:사업 ?)?(?:일부 ?)?정지)?|조치))")


def _put(source: str, to: str, heavier: bool = False, cond: str = "") -> dict:
    p = {"mode": "replace", "from": source.strip(), "to": to}
    if a := re.fullmatch(r"(\d+(?:일|개월)) 이상의 (.+)", to):
        p.update(mode="at_least", value=a[1], to=a[2], upper="not stated")
    if heavier:
        p["direction"] = "heavier"
    return _rec("replacement", "may", conditions=_quoted(cond), **p)


@clause(r"(?P<from>[^.,]{2,80}?(?:명령|취소|조치))(?:을|를) (?:감경|경감)하(?:는|려는) 경우(?:에)?에는 " + _TO % "to" + r"(?:으)?로 (?:할 것|한다)")
def _put_lighter(m):
    return _put(m["from"], m["to"])


@clause(r"(?P<from>[^.,]{2,80}?(?:명령|취소|조치))(?:을|를) (?:감경|경감)하(?:는|려는) 경우(?:에)?에는 " + _TO % "to" + r"(?:으)?로 할 것\. "
        r"다만,? (?P<who>[^.,]{2,40}?)의 (?P<from2>(?:사업 ?)?(?:면허|등록|허가) ?취소)(?:을|를) (?:감경|경감)하는 경우에는 "
        + _TO % "to2" + r"(?:으)?로 (?:한다|할 것)")
def _put_but(m):
    first = _put(m["from"], m["to"])
    first["unless"] = [{"mark": "", "text": m["who"], "of": "inline"}]
    return [first, _put(m["from2"], m["to2"], cond=m["who"])]


@clause(r"(?P<from>[^.,]{2,80}?(?:명령|취소|조치))(?:을|를) 가중하는 경우에는 " + _TO % "up" + r"(?:으)?로 하고, (?:감경|경감)하는 경우에는 "
        + _TO % "to" + r"(?:으)?로 (?:할 것|한다)")
def _put_both(m):
    return [_put(m["from"], m["up"], heavier=True), _put(m["from"], m["to"])]


@clause(r"다만,? (?P<who>[^.,]{2,40}?)의 (?P<from>(?:사업 ?)?(?:면허|등록|허가) ?취소)(?:을|를) (?:감경|경감)하는 경우에는 " + _TO % "to" +
        r"(?:으)?로 한다")
def _put_instead(m):
    r = _put(m["from"], m["to"], cond=m["who"])
    r["instead_of"] = m["who"]
    return r


@clause(r"(?:[가-힣ㆍ]{2,20}(?:은|는) )?[가-힣]목에 따라 (?:그 )?처분을 (?:가중하거나 감경|감경하거나 가중|가중 또는 감경|감경 또는 가중)(?:할 때|하는 경우)에는 다음의 구분에 따른다")
def _by_kind_below(m):
    return _rec("reference", ref="다음의 구분")


# the period of the table named twice: "… 제한기간의 2분의 1의 범위에서 입찰참가자격 제한기간을 늘릴 수 있다"
_PERIOD = r"(?:해당 )?(?:제재|(?:(?:입찰 ?참가 ?)?자격 ?)?제한|업무 ?정지|영업 ?정지) ?기간"
@clause(_GIVEN + SRC + r"(?P<obj>" + _PERIOD + r")의 (?P<frac>" + FRAC + r")(?:의)? ?범위에서 (?:그 )?(?P<obj2>" + _PERIOD + r")(?:을|를) "
        + _VERB2)
def _named_twice(m):
    return _after(m, m["obj2"])


@clause(r"(?:이 경우,? )?감경(?:한)? ?후의 (?P<what>(?:입찰 ?참가 ?자격 )?(?:제한|업무 ?정지|영업 ?정지) ?기간)은 (?P<v>\d+(?:개월|년|일)) 이상이어야 한다")
def _floor_left(m):
    return _rec("floor", object=m["what"], value=m["v"], limit={"kind": "fixed", "value": m["v"]})


def _match(part: str):
    """The records of one clause; a bracketed exception or ceiling is read off first and put on them."""
    plain, excepted = exceptions(part)
    if any(m["v3"] and not plain[:m.start()].rstrip().endswith("합산한 기간") for m in RE_PAREN_CAP.finditer(plain)):
        return _match_clause(part)                     # "over N" replaces only the sum of the standards
    ceilings = [m["v"] or m["v2"] or m["v3"] for m in RE_PAREN_CAP.finditer(plain)]
    plain = RE_PAREN_CAP.sub("", plain)
    if plain != part:
        got = _match_clause(plain)
        if got and all(r["kind"] in _QUALIFIABLE for r in got):
            for x, at in zip(excepted, RE_EXCEPT.finditer(part)):
                before = part[:at.start()].rstrip()
                kind = "reduction" if before.endswith(("감경", "경감")) else \
                    "aggravation" if before.endswith("가중") else ""
                for r in [r for r in got if r["kind"] == kind] or got:
                    _add(r, "unless", x)
            if ceilings and not any(r["kind"] == "aggravation" for r in got):
                return None
            for v in ceilings:
                cap = _rec("cap", object="period", value=v, limit={"kind": "fixed", "value": v})
                cap["of_raise"] = True
                got.append(cap)
            return got
    return _match_clause(part)


RE_ITEM_REFS = (r"제\d+호(?:[가-하]목)?\d{0,2}\)?(?:(?:, | 및 |ㆍ| 또는 )(?:(?:제\d+호(?:[가-하]목)?|[가-하]목)\d{0,2}\)?))*")
RE_WINDOW_ADDED = re.compile(r"(?P<who>[^.]{4,60}?받은 경우)에는 그 기간을 (?:합한|더한|합산한) 기간(?:으로 한다|을 말한다)")
RE_WINDOW_HEAD = re.compile(r"최근 ?(?P<n>\d+) ?(?P<u>년|개월) ?(?:간|동안)? ?(?=[\(\[])")
RE_WINDOW_AFTER = re.compile(r"(?:간| 동안)? ?(?=(?:같은|동일한))")
RE_WINDOW_ENTRY = re.compile(r"(?P<who>(?:(?!다만|하되|최근)[^.])+?)(?:에는|의 경우에는|인 경우에는|의 경우|은|는) (?:최근 )?"
                             r"(?P<n>\d+) ?(?P<u>년|개월) ?(?:간| 동안)?(?:으로 한다)?")


def _bracket(text: str, at: int) -> int:
    """The end (after it) of the bracket that opens at `at`; "1)" of an item does not close one. -1: none."""
    close = {"(": ")", "[": "]"}[text[at]]
    depth = 0
    for i in range(at, len(text)):
        if text[i] == text[at]:
            depth += 1
        elif text[i] == close:
            if close == ")" and depth == 1 and text[i - 1].isdigit():
                continue
            depth -= 1
            if not depth:
                return i + 1
    return -1


def _window_excepted(part: str) -> list | None:
    """"최근 1년(제2호가목의 경우에는 2년)간": the window of the sentence, and one for each case the bracket names."""
    head = RE_WINDOW_HEAD.search(part)
    end = _bracket(part, head.end()) if head else -1
    after = RE_WINDOW_AFTER.match(part, end) if end > 0 else None
    if not after:
        return None
    inner = part[head.end() + 1:end - 1]
    entries = [RE_WINDOW_ENTRY.fullmatch(x.strip()) for x in re.split(r"(?<=[년월]), |(?<=한다), ", inner)]
    if not all(entries) and not RE_WINDOW_ADDED.fullmatch(inner):
        return None
    added = RE_WINDOW_ADDED.fullmatch(inner)
    base = _match_clause(part[:head.start()] + f"최근 {head['n']}{head['u']}간 " + part[after.end():])
    if added and base and len(base) == 1 and base[0]["kind"] == "repeat_window":   # a suspension does not run the window
        other, longer = base[0], deepcopy(base[0])
        longer["params"]["plus"] = "period of the suspension"
        _add(longer, "conditions", added["who"])
        _add(other, "unless", added["who"])
        return [longer, other]
    if not base or base[0]["kind"] != "repeat_window" or any(r["kind"] != "repeat_window" for r in base):
        return None
    if len(base) != 1:
        return None
    out, items = [], []
    for e in entries:
        r = deepcopy(base[0])
        r["params"] = {k: v for k, v in r["params"].items() if k not in ("years", "months")}
        r["params"]["years" if e["u"] == "년" else "months"] = e["n"]
        who = e["who"].strip()
        if re.fullmatch(RE_ITEM_REFS + r"(?:의 위반(?: ?행위)?)?", who):
            who = re.sub(r"의 위반(?: ?행위)?$", "", who)
            r["items"] = {"only": who}
            items.append(who)
            _add(r, "conditions", who, "items")
        else:
            _add(r, "conditions", who)
        out.append(r)
    other = base[0]
    for e in entries:
        _add(other, "unless", e["who"].strip())
    if len(items) == len(entries):
        other["items"] = {"except": ", ".join(items)}
    return [*out, other]


def _match_clause(part: str):
    if m := RE_BY_GROUND.search(part):
        return _by_ground(part, m)
    for pat, fn in PATTERNS:
        m = pat.fullmatch(part)
        if m:
            got = fn(m)
            if got is not None:
                return got if isinstance(got, list) else [got]
    if "최근" in part and ("(" in part or "[" in part):
        return _window_excepted(part)
    return None


RE_BY_GROUND = re.compile(r"(?P<f>\d+분의 ?\d+)\[(?P<marks>\d+\)(?:(?:ㆍ|, | 및 )\d+\))*)의 경우(?:에는)? (?P<g>\d+분의 ?\d+)\]")


def _by_ground(part: str, m) -> list | None:
    """"2분의 1[1) 및 2)의 경우에는 4분의 3]": one record for the listed grounds named and one for the others."""
    got = _match_clause(part[:m.start()] + m["f"] + part[m.end():])
    if not got or any(r["kind"] not in ("reduction", "aggravation") or r["params"].get("fraction") != _frac(m["f"])
                      for r in got):
        return None
    marks = re.findall(r"\d+\)", m["marks"])
    out = []
    for r in got:
        named = {**r, "params": {**r["params"], "fraction": _frac(m["g"])}, "conditions": list(r["conditions"]),
                 "of_grounds": (marks, True)}
        r["of_grounds"] = (marks, False)
        out += [r, named]
    return out


# "다음의 사유를 고려하여": the items are what is weighed, each a ground though it is no case
RE_CONSIDERED = re.compile(r"다음의 (?:각 )?(?:사유|사항)[을를] 고려하여")


RE_CASE_LEAD = re.compile(r"^(?P<case>(?:(?!다만|다\. |수 있)[^.])*?(?:판단|인정)되는 경우)로서 (?=그 (?:행정 ?)?처분(?: ?기준)?이 [^.]*?수 있고, )")


RE_LEAD = re.compile(r"^(?P<lead>(?:(?!다만|다\. |수 있)[^.])*?(?:인정되는 경우(?:에는)?|(?:판단|인정)되는 경우로서)) (?=그 (?:행정 ?)?처분(?: ?기준)?이 )")


RE_BY_NOTICE = re.compile(r"(?:[가-힣ㆍ]+의 )?고시로 정하는 바에 따라 (?=그 처분을 가중)")


def parse_sentence(sentence: str) -> tuple[str, list[dict], str]:
    """(status full|partial|none, records, unparsed text) of one sentence."""
    status, got, rest = _sentence(sentence)
    if status == "full" and (m := RE_CASE_LEAD.match(_clean(sentence))):
        for r in got:                       # "X 경우로서 …감경할 수 있고, Y인 경우에는 …": X holds for every clause
            if not any(m["case"] in c["text"] for c in r["conditions"]):
                r["conditions"].insert(0, {"mark": "", "text": m["case"], "of": "inline"})
    if status != "full" and (m := RE_LEAD.match(_clean(sentence))):
        again = _sentence(_clean(sentence)[m.end():])
        if again[0] == "full":
            for r in again[1]:
                r["conditions"].insert(0, {"mark": "", "text": re.sub(r"(경우)(?:에는|로서)$", r"\1", m["lead"]), "of": "inline"})
                r["source"] = sentence
            return again
    if status != "full" and RE_BY_NOTICE.search(sentence):
        # "…고시로 정하는 바에 따라 그 처분을 가중하거나 감경할 수 있다": the powers stand; a notice says how
        again = parse_sentence(RE_BY_NOTICE.sub("", sentence, count=1))
        if again[0] == "full":
            for r in again[1]:
                r["source"] = sentence
            return again
    _beside_warnings(got)
    return status, got, rest


def _beside_warnings(got: list[dict]) -> None:
    """Where the sentence adds a warning beside the rest, its "둘 이상의 기준이 동일한 업무정지" speaks of the standards
    of that kind among several, not of all the violations: the kind goes to params.among."""
    if not any(r["kind"] == "added_sanction" and r["params"].get("included") == "경고" for r in got):
        return
    for r in got:
        if (r.get("scope") or "").startswith("several violations all "):
            r["params"]["among"] = r["scope"].removeprefix("several violations all ")
            r["scope"] = "several violations"


def _join(parts: list[str], longest: bool) -> tuple[list[dict], list[str]]:
    """(records, unread clauses) of the clauses of a cut sentence; with `longest`, neighbours are read together where
    that is one clause."""
    done, left, i = [], [], 0
    while i < len(parts):
        for j in range(len(parts) if longest else i + 1, i, -1):
            p = ", ".join(parts[i:j])
            for old, new in _FINAL:
                p = p[:-len(old)] + new if p.endswith(old) else p
            r = _match(p)
            if r is not None:
                done.extend(r)
                i = j
                break
        else:
            left.append(p)
            i += 1
    return done, left


_EXC = r"\((?:[^()]|\([^()]*\))*\)"
RE_SHARED = re.compile(r"로, (?=[^.]{2,60}?인 경우에는 (?:[^.()]|" + _EXC + r")*?로 (?:각각 )?감경(?P<exc>" + _EXC +
                       r")?할 수 있다\.$)")


def _spread(s: str) -> str:
    """A verb two alternatives share is written for each: "A로, B로 (각각) 감경할 수 있다"; "줄이고 … 줄인다" of a
    "이 경우" sentence says how far the reduction of the sentence before goes."""
    s = re.sub(r"\(예: [^()]*\)", "", s)             # "(예: 1,950원→1,900원)" only illustrates
    s = re.sub(r"(감경|경감)할(" + _EXC + r") 수 (?=있)", r"\1\2할 수 ", s)
    s = re.sub(r"(?<=수 있으며) (?=그 구체적인)", ", ", s)
    if s.startswith("이 경우") and "범위에서 줄이고, " in s and s.endswith("로 줄인다."):
        s = s.replace("범위에서 줄이고, ", "범위에서 줄일 수 있고, ").removesuffix("줄인다.") + "줄일 수 있다."
    if m := RE_SHARED.search(s):
        s = s[:m.start()] + "로 감경" + (m["exc"] or "") + "할 수 있고, " + s[m.end():].replace("로 각각 감경", "로 감경")
    s = re.sub(r"(정지|취소) 인 (?=경우)", r"\1인 ", s)
    # "감경[그 처분이 … 인 경우에는 …로의 감경을 말한다]할 수 있다" is two reductions
    s = re.sub(r"감경\[(?P<c>[^\[\]]*?)(?:으)?로의 감경을 말한다\]할 수 있다", r"감경할 수 있고, \g<c>으로 감경할 수 있다", s)

    s = s.replace("경감", "감경").replace("인 경우는 ", "인 경우에는 ").replace("횟수에 따라 가중", "횟수에 따른 가중")
    if "합산" in s:                                     # "the longest period" is the heaviest standard
        s = s.replace("가장 긴 기간의 ", "무거운 처분기준의 ")
    if "무거운 처분 내용" in s:                 # the same thing as "처분기준", where the heaviest is named
        s = s.replace("처분 내용", "처분기준")
    return s


def _sentence(sentence: str) -> tuple[str, list[dict], str]:
    status, got, rest = _read_sentence(sentence)
    held = [r for r in got if r.pop("_held", False)]
    if held:                            # read into a record a reader may not know: the sentence counts as not all read
        clause_ = held[0]["conditions"][0]["text"] if held[0]["conditions"] else sentence
        rest = " / ".join(x for x in (rest, clause_) if x)
        for r in got:
            r["unparsed"] = "" if r in held else rest
        status = "partial"
    _share_condition(got)
    return status, got, rest


_DIFFER = re.compile(r"(?:다른|다를) ?(?:경우|때)")
_EQUAL = re.compile(r"같은|동일")


def _differ_cases(records: list[dict]) -> list[dict]:
    return [c for r in records if r["kind"] == "heaviest" for c in r["conditions"] if _DIFFER.search(c["text"])]


def _is_raise(r: dict) -> bool:
    return r["kind"] == "aggravation" and r["params"].get("object") == "heaviest standard"


# "둘 이상의 처분기준이 모두 조종면허의 효력정지인 경우": standards of one kind, so not the case of those that differ
_ALL_OF_A_KIND = re.compile(r"(?:기준|처분)이 (?:모두|같은|동일한) [가-힣 ]*?(?:인|일) ?(?:경우|때)")


def _share_condition(got: list[dict]) -> None:
    """"각각의 처분기준이 다른 경우에는 … 따르고, … 2분의 1까지 늘릴 수 있다": the case named first is the case of the raise
    too, unless the raise names standards that are equal."""
    differ = _differ_cases(got)
    for r in got:
        if differ and _is_raise(r) and re.search(r"따르(?:고|며|되)", r["source"]) \
                and not any(_EQUAL.search(c["text"]) or _DIFFER.search(c["text"]) or _ALL_OF_A_KIND.search(c["text"])
                            for c in r["conditions"]):
            r["conditions"] = [dict(differ[0]), *r["conditions"]]


def _mark_standards(got: list[dict]) -> None:
    """A rule for standards that differ and one for equal standards are different rules: the record says which."""
    for r in got:
        said = " ".join(c["text"] for c in r["conditions"])
        if r["kind"] not in ("heaviest", "aggravation", "cap", "sum_of_several"):
            continue
        if _DIFFER.search(said) and re.search(r"처분|제한|부과|기준", said):
            r["params"]["standards"] = "differ"
        elif re.search(r"기준이 (?:서로 )?(?:같은|동일한) ?(?:경우|때)", said):
            r["params"]["standards"] = "equal"


def _carry_differ(got: list[dict], before: list[dict], sentence: str) -> None:
    """A "다만" that raises within a rule for standards that differ, and names no kind or case of its own."""
    differ = _differ_cases(before)
    for r in got:
        if differ and sentence.startswith("다만") and _is_raise(r) and r.get("scope") == "several violations" \
                and not r["conditions"]:
            r["conditions"] = [{**differ[0], "of": "carried"}]


def _read_sentence(sentence: str) -> tuple[str, list[dict], str]:
    s = _spread(_clean(sentence))
    if s.endswith("할 것"):
        s += "."
    if s.endswith("다"):                      # the last sentence of an item often has no full stop
        s += "."
    if not s.endswith("."):
        return "none", [], sentence
    body = s[:-1].rstrip()
    got = _match(body)
    if got is None:
        parts = [p.strip() for p in RE_JOIN.split(body) if p and p.strip()]
        if len(parts) > 1:
            done, left = _join(parts, longest=False)
            if left:
                again = _join(parts, longest=True)
                if len(" ".join(again[1])) < len(" ".join(left)):
                    done, left = again
            if done:
                got, rest = done, " / ".join(left)
                for r in got:
                    r["source"], r["unparsed"] = sentence, rest
                return ("partial" if left else "full"), got, rest
        return "none", [], sentence
    for r in got:
        r["source"] = sentence
    return "full", got, ""


RE_ANNOUNCE = re.compile(r"다음(?: 각 [호목])?(?:의|에)? ?(?:(?:가중|감경)(?: ?(?:또는|및|ㆍ) ?감경)? ?)?(?:어느 ?하나|사유|사항|경우|기준|해당 ?하는)|"
                         r"다음과 같|다음(?: 각)? ?구분에 따른 규정에 해당하는 사유|"
                         r"다음(?: 각 (?:[호목]|세목))?(?:의)? ?(?:해당 ?사유|구분에 따른 사유)|다음 각 세목에 해당|"
                         r"다음 \d\)부터 \d\)까지|다음 (?:중|세목의) 어느 ?하나|"
                         # "다음 1) 및 2)의 사유", "1)부터 3)까지에 해당하는 사유", "(가)부터 (라)까지의 규정", "아래에 해당하는 사유"
                         r"(?:\d\)|\([가-힣]\))(?:부터| ?(?:및|과|와|ㆍ|,)) ?(?:\d\)|\([가-힣]\))(?:까지)?(?:의 규정)?(?:의|에 해당하는) ?(?:사유|사항)|"
                         r"아래(?:의|에 해당하는) ?(?:사유|사항)")
RE_GROUND = re.compile(r"(?:경우|때|여부|사항|사유|정도|결과|능력|상태|자)(?:\([^()]*\))?\.?$")


# a proviso that excepts persons, items or cases is a rule of its own and stays unread
RE_OWN_EXCEPTION = re.compile(r"(?<=경우)\. ?다만,[^.]{0,120}?(?:경력|공적|실적)(?:은|는) 제외한다\.?$")


def _is_ground(text: str) -> bool:
    """A listed item that only names a case: no statement and no exception of its own, apart from a closing
    proviso that only says which record of the person does not count (the item's text, quoted as the ground, keeps that proviso)."""
    t = re.sub(r"\([^()]*말한다\. 이하 같다\)", "", _clean(text))   # a definition in brackets states no rule of its own
    t = RE_OWN_EXCEPTION.sub(".", t)
    return bool(RE_GROUND.search(t)) and "다만" not in t and not RE_SPLIT.search(t + " ") \
        and not re.search(r"다\.|(?:줄일|늘릴|감경할|가중할|부과할) 수", t)


def _ordinal(mark: str) -> tuple[str, int] | None:
    """(list type, place) of a numbered mark: 3) -> ("n)", 3), 다. -> ("h.", 3), ③ -> ("c", 3)."""
    core = mark.strip("().")
    shape = ("(" if mark.startswith("(") else "") + (mark[-1] if mark[-1] in ".)" else "")
    if re.match(r"\d", core):
        return "n" + shape, int(re.match(r"\d+", core).group())
    if len(core) == 1 and core in _HANGUL:
        return "h" + shape, _HANGUL.index(core) + 1
    if len(core) == 1 and "①" <= core <= "⑳":
        return "c", ord(core) - ord("①") + 1
    return None


def missing_marks(marks: list[str]) -> list[int]:
    """Places skipped in the numbering of one list, counted from 1 (a list type at a time)."""
    seen: dict[str, set[int]] = {}
    for m in marks:
        got = _ordinal(m) if m else None
        if got:
            seen.setdefault(got[0], set()).add(got[1])
    return [n for places in seen.values() for n in range(1, max(places)) if n not in places]


# "… 감경할 필요가 있다고 인정되는 경우에는 … 그 처분을 다음의 구분에 따라 감경할 수 있다." and an item per kind of sanction
RE_KIND_LEAD = re.compile(r"(?:(?P<actor>" + ACTOR + r") )?(?P<cond>[^.]*?(?:경우|때|고려하여))(?:에는)? "
                          r"(?:(?P<src>제\d+호의 개별 ?기준)에도 불구하고 )?(?:(?:그 )?처분(?: ?기준)?을 다음의 구분에 따라|"
                          r"다음과 같이 (?:그 )?처분을) 감경할 수 있다\.")
_KIND_OF = r"(?:(?:그 )?(?:행정)?처분(?: ?기준)?이 )?"
RE_KIND_FRACTION = re.compile(_KIND_OF + r"(?P<kind>[가-힣 ]{0,12}?정지(?: 또는 [가-힣]{0,6}정지)?)(?:인 경우)? ?: ?(?:그 )?처분 ?기준(?: ?일수)?의 "
                              r"(?P<f>" + FRAC + r")(?:의)? ?범위(?:에서)? ?감경\.?")
RE_KIND_PUT = re.compile(_KIND_OF + r"(?P<kind>[가-힣 ]{0,12}?(?:취소|말소|폐쇄))(?:인 경우)? ?: ?(?:(?P<to>(?:업무|영업|사업|자격|면허) ?정지) )?"
                         r"(?P<v>\d+(?:개월|일))(?P<b> 이상)?의 (?:(?P<to2>(?:업무|영업|사업|자격|면허) ?정지) ?)?(?:처분)?(?:으)?로 감경"
                         r"(?:\((?P<exc>[^()]*(?:\([^()]*\))?[^()]*?)(?:은|는)? 제외한다\))?\.?")


def _by_listed_kind(its: list[dict], i: int, sentence: str) -> tuple[list[dict], list[int]]:
    """The records of a lead-in and its items, one for each kind of sanction; none unless every item is read."""
    m = RE_KIND_LEAD.fullmatch(_clean(sentence))
    kids = [j for j, x in enumerate(its) if x["parent"] == i]
    if not m or not kids:
        return [], []
    got = []
    for j in kids:
        text = _clean(its[j]["text"]).replace("경감", "감경")
        lead = {"mark": "", "text": m["cond"], "of": "inline"}
        if x := RE_KIND_FRACTION.fullmatch(text):
            r = _rec("reduction", "may", scope=m["src"] or "", object="그 처분기준", fraction=_frac(x["f"]), mode="up_to",
                     actor=(m["actor"] or "").rstrip("은는"),
                     conditions=[{"mark": "", "text": f"그 처분이 {x['kind']}인 경우", "of": "inline"}, lead])
        elif (x := RE_KIND_PUT.fullmatch(text)) and bool(x["to"]) != bool(x["to2"]):
            p = {"from": x["kind"], "to": _stops(x["to"] or x["to2"]), "value": x["v"], "mode": "at_least" if x["b"] else "exact"}
            if x["b"]:
                p["upper"] = "not stated"
            r = _rec("replacement", "may", scope=m["src"] or "", conditions=[lead], **p)
            if x["exc"]:
                _add(r, "unless", x["exc"])
        else:
            return [], []
        r["path"], r["source"], r["unparsed"], r["origin"] = its[j]["path"], f"{sentence} {its[j]['text']}", "", "pattern"
        got.append(r)
    return got, kids


def _own_ceiling(sentence: str, got: list[dict]) -> bool:
    """"다만, 늘리는 경우에도 … 상한을 넘을 수 없다" says what it limits: it needs no sentence before it."""
    if any(r["params"].get("part_cap") for r in got) and all(r["kind"] in ("cap", "rounding") for r in got):
        return True                     # "… 심사에 대한 것은 각각 190만원": it names what it limits
    return bool(re.match(r"(?:(?:다만|이 경우),? )?" + _RAISED, _clean(sentence))) \
        and all(r["kind"] == "cap" and r.get("limit") for r in got)


# the disposition a clause begins with: "지정취소인 경우에는", "그 처분이 업무정지일 때"
RE_OWN_CASE = re.compile(r"(?:(?:다만|이 경우),? )?(?:그 )?(?:처분(?: ?기준)?이 )?[가-힣 ]{0,10}(?:취소|정지|경고|폐쇄|말소|과태료|과징금)"
                         r"(?: 처분)?(?:인|일|에 해당하는|에 해당할) (?:경우|때)")


def _unread_when(rest: str) -> list[dict]:
    """The unread clauses of a sentence, each with the case it begins with; empty if one of them names none."""
    found = [(p.strip(), RE_OWN_CASE.match(p.strip())) for p in rest.split(" / ")]
    return [{"text": p, "when": m.group(0)} for p, m in found] if all(m for _, m in found) else []


def parse(lines: list[str]) -> dict:
    """{"segments": [{path, text, status, rules, unparsed}], "rules": [...]} of the paragraph lines of one list."""
    its = items(lines)
    segments: list[dict] = []
    rules: list[dict] = []
    owner: dict[int, list[dict]] = {}                  # item -> the records of its sentences that announce grounds
    announced: dict[int, str] = {}                     # item -> status of its announcing sentence
    last: list[dict] = []                              # records of the sentence before (for 다만 / limits)
    lost: dict[int, list[str]] = {}                    # announcing item -> what of its list was not read
    announcer: dict[int, int] = {}                     # item -> its announcing segment
    taken: set[int] = set()                            # items read together with their lead-in
    for i, it in enumerate(its):
        if i in taken:
            continue
        text = it["text"]
        label = len(text) <= 20 and not text.endswith(".") and not _is_ground(text) and i + 1 < len(its) \
            and its[i + 1]["parent"] == i                                           # a title over its own items
        above = it["parent"]
        if above is not None and owner.get(above) and text.startswith("삭제"):
            for r in owner[above]:
                r["conditions"].append({"mark": it["mark"], "text": text, "of": "deleted"})
            continue
        if not text or label or RE_HEAD.fullmatch(text):
            if it["parent"] is not None and it["parent"] in announced:      # "가중 사유" / "감경 사유" group labels
                announced[i] = announced[it["parent"]]
                announcer[i] = announcer.get(it["parent"])
                owner[i] = [r for r in owner.get(it["parent"], [])
                            if not (text.startswith("가중") and r["kind"] == "reduction")
                            and not (text.startswith("감경") and r["kind"] == "aggravation")]
            continue
        p = it["parent"]
        if p is not None and p in announced and (_is_ground(text) or RE_CONSIDERED.search(its[p]["text"])
                                                 and not text.endswith(".")):
            cond = {"mark": it["mark"], "text": text, "of": "listed"}
            for r in owner.get(p, []):
                marks, named = r.get("of_grounds") or ([], None)
                if named is None or (it["mark"] in marks) == named:
                    r["conditions"].append(cond)
            status = "ground" if announced[p] == "full" else "none"
            segments.append({"path": it["path"], "text": text, "status": status, "rules": [],
                             "unparsed": "" if status == "ground" else text})
            announced[i], owner[i] = announced[p], owner.get(p, [])          # sub-items of a ground
            announcer[i] = announcer.get(p)
            continue
        if p is not None and p in announced and re.search(r"위반행위를 동시에 한 경우에는 각 [^.]*병과할 수 있다", text):
            segments.append({"path": it["path"], "text": text, "status": "none", "rules": [], "unparsed": text})
            continue
        first = len(segments)
        for s in sentences(text):
            listed_kinds, kids = _by_listed_kind(its, i, s)
            if listed_kinds:
                rules.extend(listed_kinds)
                last = listed_kinds
                taken.update(kids)
                segments.append({"path": it["path"], "text": s, "status": "full",
                                 "rules": [r["kind"] for r in listed_kinds], "unparsed": ""})
                segments.extend({"path": its[j]["path"], "text": its[j]["text"], "status": "full",
                                 "rules": [r["kind"]], "unparsed": ""} for j, r in zip(kids, listed_kinds))
                continue
            status, got, rest = parse_sentence(s)
            if RE_ORDERED_INSTEAD.fullmatch(_clean(s)):
                status, got, rest = _under_reduction(its, it, s)
            for r in got:
                r["path"] = it["path"]
                need = r.pop("needs", None)
                if need:
                    target = next((x for x in reversed(rules[-6:]) if x["kind"] == need), None)
                    if target is None:
                        status, rest = "partial", s
                        r["unparsed"] = "the rule it limits was not read"
                    else:
                        r["applies_to"] = rules.index(target)
            for r in got:
                if r["kind"] == "cap":
                    for x in reversed(last + got):
                        if x["kind"] == "aggravation" and x.get("limit") is None:
                            x["limit"] = r["limit"]
                            r["applies_to"] = rules.index(x) if x in rules else None
                            break
                if r["kind"] == "exclusion" and r["applies_to"] is not None:
                    target = rules[r["applies_to"]]
                    for x in rules:                 # a sentence read as two fractions is excepted as a whole
                        if x is target or ("of_grounds" in x and x["source"] == target["source"]
                                           and x["kind"] == target["kind"]):
                            x.setdefault("unless", []).extend(r["conditions"])
            listed = [r for r in got if r.pop("grounds_announced", False)]
            if RE_ANNOUNCE.search(s):
                announced[i] = "full" if status == "full" else status
                announcer[i] = len(segments)
                # a lighter sanction said beside the reduction, in the same sentence, is under the same grounds
                beside = any(r["kind"] == "reduction" for r in got)
                lighter = [r for r in got if r["kind"] == "replacement" and r["modality"] == "may"
                           and r["params"].get("direction") != "heavier"
                           and (beside or not any(x["kind"] == "aggravation" for x in got))]
                owner[i] = [*listed, *(r for r in lighter if r not in listed)] if listed else \
                    [r for r in got if r["kind"] in ("reduction", "aggravation") or r in lighter]
                if status == "full" and not any(x["parent"] == i for x in its):
                    status, rest = "partial", "the listed grounds were not found"
                    for r in got:
                        r["unparsed"] = rest
            # a proviso, or a limit, on a sentence of the same item that was not read has nothing to apply to
            if got and len(segments) > first and segments[-1]["status"] == "none" and not _own_ceiling(s, got) and (
                    s.startswith("다만") or (s.startswith("이 경우") and any(r["kind"] in ("cap", "exclusion") for r in got))):
                status, rest = "partial", "the sentence it qualifies was not read"
                for r in got:
                    r["unparsed"] = rest
            status, rest = _around(got, rules, last_at=last, path=it["path"], sentence=s, state=(status, rest))
            _carry_differ(got, [x for x in last if x["path"] == it["path"]], s)
            _mark_standards(got)
            rules.extend(got)
            for r in got:
                if r.pop("of_raise", False):
                    raised = next(x for x in got if x["kind"] == "aggravation")
                    raised["limit"], r["applies_to"] = r["limit"], rules.index(raised)
            last = got
            for r in got:
                if r["kind"] == "cap" and re.match(r"(?:다만|이 경우)", s):
                    _cap_of_repetition(r, rules, it["path"])
            if status != "full" and re.match(r"(?:다만|이 경우)", s):     # it qualifies the rule just read
                for r in rules[:len(rules) - len(got)]:
                    if r["path"] == it["path"]:
                        r["unparsed"] = f"{r['unparsed']} / {s}" if r["unparsed"] else s
            segments.append({"path": it["path"], "text": s, "status": status, "rules": [r["kind"] for r in got],
                             "unparsed": rest})
            when = _unread_when(rest) if status == "partial" and got else []
            if when:                        # the reader of the records may refuse only where such a case applies
                segments[-1]["unread_when"] = when
                for r in got:
                    r["unread_when"] = when
        # an item of an announced list that is more than the name of a case, and not a rule of its own
        if p is not None and owner.get(p) and any(x["status"] != "full" for x in segments[first:]):
            for r in owner[p]:
                r["conditions"].append({"mark": it["mark"], "text": text, "of": "unread"})
            lost.setdefault(p, []).append(text)
    for i, records in owner.items():
        kids = {x["mark"] for x in its if x["parent"] == i}
        for r in records:
            if "of_grounds" in r and kids:
                marks = r["of_grounds"][0]
                if not set(marks) <= kids:
                    lost.setdefault(i, []).append("the grounds named in brackets are not listed")
    for i, records in owner.items():
        gaps = missing_marks([x["mark"] for x in its if x["parent"] == i])
        if gaps and records:
            lost.setdefault(i, []).append("listed item missing: " + ", ".join(map(str, gaps)))
    for i, texts in lost.items():
        note = " / ".join(texts)
        for r in owner[i]:
            r["unparsed"] = f"{r['unparsed']} / {note}" if r["unparsed"] else note
        at = announcer.get(i)
        if at is not None:
            segments[at]["lost"] = note
            if segments[at]["status"] == "full":
                segments[at].update(status="partial", unparsed=note)
    for r in rules:
        if "of_grounds" in r:
            marks = r.pop("of_grounds")[0]
            if not any(c.get("of") == "listed" for c in r["conditions"]):
                r["unparsed"] = r["unparsed"] or "the grounds named in brackets are not listed"
            r["params"]["ground_marks"] = " ".join(marks)
    _other_items(rules)
    for r in rules:
        r.pop("grounds_announced", None)
        r["origin"] = "pattern"
    qualify(segments, rules)
    return {"segments": segments, "rules": rules}


def _under_reduction(its: list, it: dict, s: str) -> tuple[str, list[dict], str]:
    """"지정취소의 경우에는 N개월 이상의 정지를 명할 수 있다" is read where the item above says that it reduces."""
    above = its[it["parent"]]["text"] if it["parent"] is not None else ""
    if not re.search(r"(?:감경|경감)할 수 있다", above):
        return "none", [], s
    status, got, rest = parse_sentence(s if s.endswith(".") else s + ".")
    for r in got:
        r.pop("under_reduction", None)
        r["source"] = s
        r["conditions"].append({"mark": "", "text": above, "of": "carried"})
    return status, got, rest


def _around(got: list, rules: list, last_at: list, path: list, sentence: str, state: tuple) -> tuple[str, str]:
    """Records that take something from, or give something to, the records of the sentence before. The status and
    unread text of the sentence."""
    status, rest = state
    for r in got:
        if r.pop("under_reduction", False):
            status, rest = "partial", "the sentence that reduces was not found"
            r["unparsed"] = rest
        out = r.pop("items_out", None)
        short = r.pop("instead_of", None)
        if not (out or short):
            continue
        before = [x for x in last_at if x["path"] == path and x["source"] != sentence and x in rules
                  and x["kind"] in ("reduction", "aggravation", "replacement")]
        if not before:
            status, rest = "partial", "the rule it limits was not read"
            r["unparsed"] = rest
            continue
        for x in before:
            if out:
                _add(x, "unless", out)
                x.setdefault("items", {})["except"] = out
            elif x["kind"] == r["kind"]:
                _add(x, "unless", short)
        if out:
            r["applies_to"] = rules.index(before[0])
    return status, rest


def _cap_of_repetition(cap: dict, rules: list, path: list) -> None:
    """"이 경우 처분을 합산한 기간이 6개월을 초과할 수 없다" after a per_repetition sentence is its total."""
    value = re.fullmatch(r"(\d+)(개월|년|일)", cap["params"].get("value", ""))
    before = [x for x in rules if x["path"] == path and x["kind"] != "cap"]
    if value and before and before[-1]["kind"] == "per_repetition" and not before[-1]["params"].get("cap"):
        before[-1]["params"].update(cap=value[1], cap_unit=value[2])


def _other_items(rules: list) -> None:
    """"그 밖의 경우" of a list of windows: every item the windows beside it name is left out."""
    for r in rules:
        if r["params"].get("other_items") != "yes":
            continue
        named = [x["items"]["only"] for x in rules if x["kind"] == "repeat_window" and x.get("items", {}).get("only")
                 and x["path"][:-1] == r["path"][:-1]]
        if named:
            r["conditions"] = [c for c in r["conditions"] if c["text"] != "그 밖의 경우"]
            for x in named:
                _add(r, "unless", x)


# ---- the annex ----------------------------------------------------------------------------------------------------
def _cell_lines(block: dict | None, row, text: str) -> list[str] | None:
    """The paragraph lines of a general-rule entry, from the multi-paragraph cell it was cut from."""
    if not block or row is None:
        return None
    for key, lines in (block.get("paras") or {}).items():
        if int(key.split(",")[0]) != row:
            continue
        for a in range(len(lines)):
            joined = ""
            for b in range(a, len(lines)):
                joined = f"{joined} {lines[b]}" if joined else lines[b]
                if joined == text:
                    return lines[a:b + 1]
                if len(joined) > len(text):
                    break
    return None


def entry_lines(entry: dict, blocks: list[dict] | None) -> list[str]:
    block = blocks[entry["block"]] if blocks and entry.get("block") is not None and entry["block"] < len(blocks) else None
    return _cell_lines(block, entry.get("row"), entry["text"]) or [entry["text"]]


def prose_only(record: dict) -> dict:
    """An annex of a sanction with no table ("1일당 과징금의 금액은 …, 2분의 1 범위에서 가중") keeps its rules in the
    running text: that text is read as its general rules."""
    if record.get("general_rules") or record.get("notes") or record.get("class") != "no_table" \
            or not RE_PROSE_TITLE.search(record.get("title", "")) \
            or not any(RE_PROSE_ADJUSTS.search(e.get("text", "")) for e in record.get("other_text") or []):
        return record
    return {**record, "general_rules": record["other_text"]}


RE_PROSE_TITLE = re.compile(r"과징금|과태료|처분|범칙금")
RE_PROSE_ADJUSTS = re.compile(r"가중|감경|늘리|늘릴|줄이|줄일")


def parse_annex(record: dict, blocks: list[dict] | None = None) -> dict:
    """`record` of annex_tables.jsonl (general_rules, notes), `blocks` of its annexes.jsonl record when at hand."""
    out: dict = {"segments": [], "rules": []}
    for where in ("general_rules", "notes"):
        lines = [x for e in record.get(where) or [] for x in entry_lines(e, blocks)]
        got = parse(lines)
        base = len(out["rules"])
        for r in got["rules"]:
            if r["applies_to"] is not None:
                r["applies_to"] += base
            r["where"] = where
        qualify(got["segments"], got["rules"])
        out["segments"] += [dict(s, where=where) for s in got["segments"]]
        out["rules"] += got["rules"]
    return out


def status_of(segments: list[dict]) -> str:
    """full: every sentence read; partial: some; none: none; empty: no sentence at all."""
    if not segments:
        return "empty"
    read = sum(s["status"] in ("full", "ground") for s in segments)
    if read == len(segments):
        return "full"
    return "partial" if read or any(s["rules"] for s in segments) else "none"


# ---- the effect slot ----------------------------------------------------------------------------------------------
def slot_term(rule: dict, number: int) -> str | None:
    """The `GenRule` of the effect slot (Lean) that states this record, or None when the slot's table rules cannot.

    Only a discretion by a fraction of the listed amount, a ceiling stated in won and a cut to a unit map directly.
    The flag names the grounds of this record; whether they hold is a fact someone has to supply."""
    kind, p = rule["kind"], rule["params"]
    if kind in ("reduction", "aggravation") and p.get("fraction") and p.get("mode") == "up_to" \
            and p.get("object") != "heaviest standard":
        return f'.{"mitigate" if kind == "reduction" else "aggravate"} "{kind}_ground_{number}" ({p["fraction"]} : Rat)'
    if kind == "cap":
        won = _won(p.get("value", ""))
        return f".cap {won}" if won else None
    if kind == "rounding" and p.get("mode") == "down":
        unit = 1 if p.get("below") == "decimal point" and not p.get("position") else _won(p.get("below", ""))
        return f".cutDown {unit}" if unit else None
    return None


def _won(text: str) -> int | None:
    m = re.fullmatch(r"(?:(\d[\d,]*) ?억)? ?(?:(\d[\d,]*) ?천 ?만|(\d[\d,]*) ?백 ?만|(\d[\d,]*) ?만|(\d[\d,]*) ?천)? ?(\d[\d,]*)? ?원", text)
    if not m or not any(m.groups()):
        return None
    scales = (10**8, 10**7, 10**6, 10**4, 10**3, 1)
    return sum(int(g.replace(",", "")) * k for g, k in zip(m.groups(), scales) if g)
