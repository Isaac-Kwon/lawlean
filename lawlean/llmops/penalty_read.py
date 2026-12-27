# SPDX-License-Identifier: Apache-2.0
"""Penalties of a sanction slot read by code from its sentence, or from the lead sentence of the list it stands in
(sym/p6): shown in the request and compared with the answer. The wording of penalties is regular, so only fixed forms are
read: what is not read is never asked for, and a value that was read is asked again when the answer lacks it.

Reader version penalty/4: says when it has not understood a sentence (`unread`) or only part of it (`sure`), reads
decimals, amounts that are fixed rather than ceilings (`exact`), "A와 B 중 높은 금액" (`higher_of`), a reference to
another provision's fine (`by_ref`), the condition of any narrowing clause, and a proviso as an exception to its base
slot (`except_of`); keeps what an amount is per (`per`: 1일당, 매달, 매회 …) and the number of times (`times`),
reads "…의 범위에서" as a ceiling and a ceiling given without a number (`formula`), alternatives in brackets (`alt`), the
condition of a proviso or fallback amount (`when`), a part added without a number (`added`) and the base of a rate or
multiple as the whole source phrase (`base`) or not at all (`base_unread`). penalty/1 (commit 4aa0bd12) is the reader of
the frozen sym/p6 check, penalty/2 (af01a3a0) and penalty/3 (019c2072) those of the second and third reader samples."""
from __future__ import annotations

import re

from lawlean.annot import irscore
from lawlean.corpus import slots as slots_mod
from lawlean.extract import money

VERSION = "penalty/7"
_M = money.AMOUNT.pattern.removesuffix(r"\s*원").replace(rf"(?<![\d,.])", "") + r"\s*원"
_M = r"(?<![\d.])" + _M          # never from the middle of a number
_TERM = re.compile(r"(?:(\d+)\s*(년|개월|일)\s*이상\s*(?:의\s*)?)?(?:(\d+)\s*(년|개월|일)\s*(이하)\s*)?의?\s*(?:유기\s*)?"
                   r"(징역|금고|구류|자격정지)")
# "1천만원 이상 5천만원 이하의 벌금", "5억원 이하의 범위에서 …과징금", "10억원을 초과하지 아니하는 범위에서 …과징금"
_BOUND = r"\s*(이상|이하|미만|이내|의\s*범위|을\s*초과하지\s*(?:아니|않)\S*|을\s*넘지\s*(?:아니|않)\S*)"
_AMOUNT = re.compile(rf"({_M}){_BOUND}")
_TIMES = re.compile(r"(?<![\d.])(\d+(?:\.\d+)?)\s*배(?:\s*(이상|이하))?")
_DEN = {"100분": 100, "1천분": 1000, "1000분": 1000, "1만분": 10000, "1만": 10000, "10000분": 10000}
_RATIO = re.compile(r"(100분|1천분|1000분|1만분|10000분)의\s*(\d+(?:\.\d+)?)")
_LOWER_RATE = re.compile(_RATIO.pattern + r"\s*이상\s*$")
_PER = re.compile(r"(1일|하루|1건|1명|1회|1대|1개|1톤|1제곱미터|1킬로그램)\s*당")
_PER_NAME = {"하루": "일", "1일": "일", "1건": "건", "1명": "명", "1회": "회", "1대": "대", "1개": "개", "1톤": "톤",
             "1제곱미터": "제곱미터", "1킬로그램": "킬로그램"}
_EVERY = re.compile(r"(?<![가-힣])매\s*(일|달|월|년|회)(?![가-힣])")
_EVERY_NAME = {"일": "일", "달": "월", "월": "월", "년": "년", "회": "회"}
# how often it may be imposed, kept apart from the amount
_COUNT = re.compile(r"(?:매년|\d+년에|연간)\s*\d+\s*(?:회|차례)(?!\s*이상)")
_ADDED = re.compile(r"(?:을|를)\s*(?:더한|합한|합산한|가산한)\s*(?:금액|액)"
                    r"|에\s*(?:해당|상당)하는\s*(?:금액|액)(?:과|와)\s+[^.]{0,60}?(?:비용|금액|액)(?:을|를|\s*이하)")
# "1천만원의 과태료를 부과한다", "100분의 20에 해당하는 금액의 이행강제금": the amount itself, not a ceiling
_EXACT = re.compile(rf"({_M})의\s*(벌금|과태료|과징금|과료|이행강제금)(?:을|를)\s*(?:각각\s*)?(?:부과|과)(?:ㆍ징수)?(?:한다|할\s*수\s*있다)")
_FIXED_TAIL = re.compile(r"\s*에\s*(?:해당|상당)하는\s*(?:(?:금액|액)(?:의\s*(?:벌금|과태료|과징금|과료|이행강제금)|을\s*(?:벌금|과태료|과징금|이행강제금)으로)"
                         r"|(?:벌금|과태료)에|(?:벌금|과태료|과징금|이행강제금)(?:을|를))")
# patterns the reader does not understand: a sentence with one is not read at all rather than in part
_UNSURE = (("뺀 값이 든 계산식", re.compile(r"[을를]\s*뺀")), ("더한 금액", re.compile(r"더한|합한|합산한|가산한")),
           ("중 낮은 금액", re.compile(r"중\s*(?:더\s*)?(?:낮은|적은)")), ("곱셈이 둘 이상인 계산식", re.compile(r"곱[^.]*곱")),
           ("겹친 괄호의 조건", re.compile(r"\([^()]*\([^()]*경우[^()]*\)[^()]*경우")))
_NUMBER = re.compile(rf"{_M}|\d\s*배|분의\s*\d")
_HIGHER = re.compile(r"중\s*(?:더\s*)?(?:높은|많은|큰)\s*(?:금액|액|가액)")
_CONDITION = re.compile(r"((?:경우|때)(?:\s*등)?)(?:에는|에(?![가-힣])|는(?![가-힣]))")
_TESTED = re.compile(r"[^,]{0,60}?(?:금액|액)이\s*[^,.]{0,30}?(?:초과|이상|이하|미만)")
_IF_CUSTODY = re.compile(r"(?:징역|금고)(?:형)?에\s*처(?:하는|할|한)\s*(?:때|경우)")
# "다음 각 호의 구분에 따른 금액 이하의 과징금": the ceiling is in the list, by reference
_BY_LIST = re.compile(r"(다음\s*각\s*[호목]의\s*(?:구분에\s*따(?:른|라)\s*)?(?:정한\s*)?(?:금액|범위))(?:\s*(?:이하|이내)|\s*에서|의\s*범위)")
# a floor or a limit on a total is not a ceiling of this sentence: named, not read
_LIMIT = re.compile(r"(?:하한액|상한액)(?:은|는|을|를)?[^.]*(?:한다|본다)\.?\s*$|초과(?:할\s*수\s*없다|하지\s*못한다)\.?\s*$"
                    r"|이내로\s*하되")
# "…의 벌금을 병과할 수 있다": the slot hint takes it for a power
_MAY_ADD = re.compile(r"(벌금|과태료|과징금)(?:형)?(?:을|를)?\s*(?:각각\s*)?병과(?:\([^)]*\))?\s*(?:한다|할\s*수\s*있다)\.?\s*$")
# "징역과 벌금은 병과할 수 있다": a sentence of its own that lets both kinds of an "A 또는 B" sentence be imposed. A fine
# added to a term ("…의 벌금을 병과할 수 있다") names one kind and is an entry of its own.
_CUSTODY_WORD = r"(?:징역|금고|구류|자격정지)(?:형)?"
_JOINT = re.compile(rf"(?:{_CUSTODY_WORD}\s*(?:과|와|및|또는|,|ㆍ)\s*벌금|벌금(?:형)?\s*(?:과|와|및|또는|,|ㆍ)\s*{_CUSTODY_WORD}"
                    rf"|(?:이를|그를)\s*(?:각각\s*)?(?=병과))[^.]*?병과\s*(?:\([^)]*\))?\s*(?P<how>할\s*수|한다|하여야)")
# a bracket that puts another base in the place of the one before it: "그 이익(… 산정할 수 없는 경우에는 공여액)"
_OTHER_BASE = re.compile(r"(?:경우|때)(?:\s*등)?(?:에는|에|는)\s*(?![^.]*(?:원|배|분의|제외|포함|말한다|한다))[^\s.]")
_REFERRED = re.compile(r"해당\s*(?:조문|조)의\s*(벌금|과태료)")
# the condition under which a proviso or fallback amount applies
_PROVISO = re.compile(r"^다만,?\s*(.*?(?:경우|때)(?:\s*등)?)(?:에는|에|는)(?![가-힣])")
_FALLBACK = re.compile(r"([^.]*?(?:매출|영업|이익|손실액|수입)[^.]{0,40}?(?:없거나|없는|곤란한|어려운)[^.]*?(?:경우|때)(?:\s*등)?)"
                       r"(?:에는|에)(?![가-힣])")
_FORMULA = (re.compile(r"([^,.]+?)에\s*(?:상당|상응|해당)하는\s*(?:금액|액)(?:의\s*범위|\s*이하|을\s*(?:초과하지|넘지)\s*(?:아니|않)\S*\s*범위)"),
            re.compile(r"([^,.]+?)(?:을|를)\s*(?:초과하지|넘지)\s*(?:아니|않)\S*\s*범위"))
# The base of "…의 N분의 M" or "…의 N배": the whole phrase of the source, or nothing. It is walked leftwards from its head
# noun over the forms known to belong to it until a word that closes another part of the sentence; anything else there
# means the phrase may go on, and then it is not read.
_HEAD = re.compile(r"(?:액|가격|지가|이익|자본|임금|보험료|비용|총액|대금|수수료|임대료|사용료|점용료|보증금|부담금|보상금|예치가맹금|원가|금액)$")
_MODIFIER = re.compile(
    r"(?:^|\s)(?:(?:다음\s+각\s+[호목]의\s+)?(?:구분에\s+)?따른|\S+에\s+따른|\S+(?:와|과)\s*관련(?:한|된)|\S+\s+관련"
    r"|\S*(?:령|규칙|조례)(?:으로|로)\s+정하는|\S+(?:로|써)\s+(?:얻은|얻는)|(?:\S+로\s+인하여\s+)?회피한)$")
_DETERMINER = ("그", "해당", "같은", "각", "당해", "연간", "총", "직전", "전체")
# a penalty named before: what stands left of it belongs to the other penalty
_OTHER = re.compile(r"징역|금고|구류|벌금|자격정지|과료")
_BOUNDARY = re.compile(r"(?:에게|에게는|에는|에서|부터|까지|하여|하여는|위해|대해|대신|따라|당|면|며|되|고|을|를|경우|때"
                       r"|(?:자|장|관|회|원|청|등|사|부)(?:은|는))$")
_OPEN = re.compile(r"(?:한|된|은|는|던|할|될|인|에|로|써|서|이|가|도|만|른|운|온|킨|쓴|긴|진|친|린|받을|받는)$")


def _base(before: str) -> str | None:
    words = re.sub(r"(?:의|에)$", "", before.rstrip()).split()
    if not words or not _HEAD.search(words[-1]):
        return None
    i = len(words) - 1
    while i > 0:
        w = words[i - 1]
        if w.endswith((",", ".", ")")) or _OTHER.search(w):
            break
        if w in ("또는", "및", "ㆍ", "이나") and i > 1:
            if _OTHER.search(words[i - 2]):
                break
            i -= 2
            continue
        m = _MODIFIER.search(" ".join(words[:i]))
        if m:
            i -= len(m.group(0).split())
            continue
        if w in _DETERMINER or w.endswith(("의", "이나")) or (w.endswith(("와", "과")) and len(w) > 2):
            i -= 1
            continue
        if _BOUNDARY.search(w):
            break
        if _OPEN.search(w):
            return None
        i -= 1                                      # a bare noun: part of a compound
    phrase = words[i:]
    rest = [w for w in phrase if w not in _DETERMINER]
    text = " ".join(phrase)
    return None if rest in (["금액"], ["액"]) or len(text) > 90 else text


def _brackets(text: str) -> tuple[str, list[tuple[int, str]]]:
    """The text without its bracketed parts, and each outermost part with the place it stood at."""
    out, parts, depth, inner = [], [], 0, []
    for ch in text:
        if ch == "(":
            depth += 1
            if depth == 1:
                inner = []
                continue
        elif ch == ")" and depth:
            depth -= 1
            if depth == 0:
                parts.append((len(out), "".join(inner)))
                continue
        (inner if depth else out).append(ch)
    return "".join(out), parts
_NOUN = re.compile(r"벌금|과태료|과징금|과료|이행강제금")
_LEVY = re.compile(r"(과태료|과징금|이행강제금)(?:은|는)\b[^.]*?(?:부과|징수)[^.]*(?:한다|할 수 있다)\.?\s*$")
_INSTRUMENT = re.compile(r"([가-힣]*(?:대통령령|총리령|부령|규칙|조례))(?:으?로)\s*정하는")
# the lead of a list of penalised acts
_PENALTY_END = re.compile(r"(처한다|부과한다|과한다|부과ㆍ징수한다|부과할\s*수\s*있다|몰수한다|추징한다)\.?\s*(?:<[^>]*>)?\s*$")


# "…과징금을 부과할 수 있다": the slot hint takes it for a power, the kind rules for a sanction
_MAY_IMPOSE = re.compile(r"(과태료|과징금|이행강제금)[^.]*?(?:부과|징수)(?:ㆍ징수)?할\s*수\s*있다\.?\s*$")


def _won(text: str) -> int:
    return money.won(text.strip()[:-1])


def _number(text: str):
    n = float(text)
    return int(n) if n.is_integer() else n


def _part(text: str) -> dict | None:
    """One side of "A와 B 중 높은 금액": a sum of won, a multiple or rate of a base, or the base itself; None if not read."""
    t = re.sub(r"\s*의?\s*(?:벌금|과태료|과징금)$", "", text.strip())
    t = re.sub(r"에\s*(?:해당|상당)하는\s*(?:금액|액)$", "", t)
    m = re.fullmatch(rf"(?:({_M})\s*이상\s*)?({_M})(?:\s*이하)?", t)
    if m:
        return {"max": _won(m.group(2)), "unit": "원", **({"min": _won(m.group(1))} if m.group(1) else {})}
    m = re.fullmatch(r"(.*?)\s*(?<![\d.])(\d+(?:\.\d+)?)\s*배(?:\s*이하)?", t)
    if m:
        base = _base(m.group(1))
        return {"max": _number(m.group(2)), "unit": "배", "base": base} if base and base == _bare(m.group(1)) else None
    base = _base(t)
    return {"base": base} if base and base == t else None


def _bare(text: str) -> str:
    return re.sub(r"(?:의|에)$", "", text.rstrip())


def _higher(s: str) -> tuple[dict | None, int] | None:
    """(the parts, where the ceiling stands) of a higher-of ceiling; (None, …) when a part is not read."""
    m = _HIGHER.search(s)
    if not m:
        return None
    seg = re.split(r"(?:징역|금고)\s*(?:또는|이나)\s+|에게(?:는)?\s+|자는\s+|(?:때|경우)에(?:는)?\s+|,\s+", s[:m.start()].strip())[-1]
    cut = re.match(r"(.*?(?:배|원)(?:\s*(?:이상|이하))?(?:의\s*벌금)?)(?:와|과)\s+(.+)$", seg)
    parts = [_part(cut.group(1)), _part(cut.group(2))] if cut else [None]
    others = s[:m.start() - len(seg) - 1] + s[m.end():]
    if not all(parts) or _NUMBER.search(others):
        return None, m.start()
    return {"higher_of": parts}, m.start()


def _condition(s: str, at: int) -> str | None:
    """The condition a narrowing clause puts before the amount at `at`: a proviso, "이 경우 …때에는", "제2항의 경우 …", or a
    threshold ("…을 초과하는 때에는")."""
    head = s[:at]
    if not (s.startswith(("다만", "이 경우")) or re.match(r"제\d+[항조호][^,]{0,40}?의\s*경우", s)
            or re.search(r"초과(?:하는|할)\s*(?:때|경우)", head) or _IF_CUSTODY.search(head)):
        return None
    marks = list(_CONDITION.finditer(head))
    if marks:
        return re.sub(r"^다만,?\s*", "", head[:marks[-1].end(1)]).strip()[-120:]
    return "다만 (조건을 못 읽음)" if s.startswith("다만") else None


def _sentence_penalties(s: str, parts: list[tuple[int, str]] = ()) -> list[dict]:
    out: list[dict] = []

    def add(item):
        if item not in out:
            out.append(item)
    for m in _TERM.finditer(s):
        lo, lu, hi, hu, _, kind = m.groups()
        if lo is None and hi is None:
            continue
        item = {"kind": kind}
        if hi is not None:
            item.update(max=int(hi), unit=hu)
        if lo is not None and (hu is None or lu == hu):
            item.update(min=int(lo), unit=lu)
        elif lo is not None:
            item.update(min=int(lo), min_unit=lu)
        add(item)
    # money, multiples and ratios belong to the next money noun after them (else the last one before them)
    nouns = [(m.start(), m.group(0)) for m in _NOUN.finditer(s)]
    if nouns:
        noun_at = lambda i: next((n for at, n in nouns if at >= i), nouns[-1][1])
        found: list[tuple[int, str, str, object]] = []          # position, "won"|"times"|"ratio", bound, value
        for m in _AMOUNT.finditer(s):
            tail = s[m.end():m.end() + 40]
            if not re.match(r"\s*(?:의\s*(?:범위|벌금|과태료|과징금|과료)|에\s*(?:상당|해당)하는|\S{0,3}\s*(?:범위|이하|벌금|과태료|과징금|과료|이행강제금)"
                            r"|[^.]{0,30}?(?:벌금|과태료|과징금|과료|이행강제금))", tail):
                continue                                          # an amount of the condition, not of the penalty
            found.append((m.start(), "won", "min" if m.group(2) == "이상" else "max", _won(m.group(1))))
        fixed: set[int] = set()
        floors: dict[int, list] = {}
        for m in _TIMES.finditer(s):
            if re.search(r"(벌금|과태료|과징금|이행강제금)|에\s*(?:상당|해당)하는", s[m.end():m.end() + 45]):
                found.append((m.start(), "times", "min" if m.group(2) == "이상" else "max", _number(m.group(1))))
                if not m.group(2) and _FIXED_TAIL.match(s, m.end()):
                    fixed.add(m.start())
        for m in _RATIO.finditer(s):
            if re.match(r"\s*이상", s[m.end():]):               # a lower bound: taken with the ceiling after it
                continue
            if re.search(r"벌금|과태료|과징금|이행강제금", s[m.end():m.end() + 90]):
                num = float(m.group(2))
                found.append((m.start(), "ratio", "max", [int(num) if num.is_integer() else num, _DEN[m.group(1)]]))
                low = _LOWER_RATE.search(s[:m.start()])
                if low:
                    n2 = float(low.group(2))
                    floors[m.start()] = [int(n2) if n2.is_integer() else n2, _DEN[low.group(1)]]
                if _FIXED_TAIL.match(s, m.end()):
                    fixed.add(m.start())
        per = [(m.end(), _PER_NAME[m.group(1)], 60) for m in _PER.finditer(s)]
        per += [(m.end(), _EVERY_NAME[m.group(1)], 30) for m in _EVERY.finditer(s)]
        count = _COUNT.search(s)
        added = bool(_ADDED.search(s))
        for at, what, bound, value in sorted(found, key=lambda x: x[0]):
            rest = s[at:]                                 # "…3배에 상당하는 금액이 1억원을 초과하는 때에는": the condition
            then, tested = _CONDITION.search(rest), _TESTED.match(rest)
            if then and tested and tested.end() <= then.start():
                continue
            kind, extra = noun_at(at), {}
            basis = next((n for end, n, far in per if 0 <= at - end <= far), None)
            if count and kind == "이행강제금":
                extra["times"] = count.group(0)
                basis = "회" if basis in (None, "년") else basis
            if basis:
                extra["per"] = basis
            when = _condition(s, at)
            if not when:
                fall = next((m for m in _FALLBACK.finditer(s) if m.end() <= at), None)
                when = fall.group(1).strip()[-120:] if fall else None
            if when:
                extra["when"] = when
            elif s.startswith("다만"):
                extra["when"] = "다만 (조건을 못 읽음)"
            if at in fixed:
                extra["exact"] = True
            if what != "won":
                base = _base(s[:at])
                extra.update({"base": base} if base else {"base_unread": True})
            if added:
                extra["added"] = True
            if what == "ratio":
                add({"kind": kind, "ratio": value, **({"min_ratio": floors[at]} if at in floors else {}), **extra})
                continue
            unit = "원" if what == "won" else "배"
            # one item for "2배 이상 5배 이하", and for a number named twice (in a condition and as the ceiling)
            same = next((p for p in out if p["kind"] == kind and p.get("unit") == unit and p.get(bound, value) == value
                         and all(p.get(k) == extra.get(k) for k in ("per", "times", "added", "alt", "when", "exact"))
                         and (p.get("base") == extra.get("base") or p.get("base_unread") or extra.get("base_unread"))), None)
            if same:
                same[bound] = value
                if extra.get("base"):
                    same["base"] = extra["base"]
                    same.pop("base_unread", None)
            else:
                add({"kind": kind, bound: value, "unit": unit, **extra})
        for m in _EXACT.finditer(s):
            item = {"kind": m.group(2), "max": _won(m.group(1)), "unit": "원", "exact": True}
            out[:] = [p for p in out if not (p.get("kind") == item["kind"] and p.get("max") == item["max"])]
            add(item)
        # "2억원(… 관리업자는 1억원) 이하": another amount for another case, given without "경우"
        for at, part in parts:
            m = money.AMOUNT.search(part)
            if (m and "경우" not in part and re.search(r"(?:원|배|\d)$", s[:at].rstrip())
                    and re.search(r"(?:은|는)$", part[:m.start()].strip()) and re.match(r"\s*(?:이하|이내)?\s*$", part[m.end():])):
                add({"kind": noun_at(at), "alt": part[:m.start()].strip()[-60:], "max": _won(m.group(0)), "unit": "원"})
        # a ceiling given by a formula without a number: the base, or that it was not read
        if not any(set(p) - {"kind"} for p in out if p["kind"] not in _CUSTODY_KINDS):
            for form in _FORMULA:
                m = form.search(s)
                if m:
                    base = _base(m.group(1))
                    add({"kind": noun_at(m.start()), "formula": True, **({"base": base} if base else {"base_unread": True})})
                    break
        m = _BY_LIST.search(s)
        if m and not any(set(p) - {"kind"} for p in out):
            add({"kind": noun_at(m.start()), "formula": True, "base": " ".join(m.group(1).split())})
        # alternatives in brackets: "(제5호의 경우에는 5억원)", "(… 3배에 해당하는 금액이 … 초과하는 경우에는 그 이익의 3배 …)"
        for at, part in parts:
            cut = list(re.finditer(r"경우(?:에는|는|에)?", part))
            if not cut:
                continue
            cond, rest = part[:cut[-1].end()].strip(), part[cut[-1].end():]
            alt = {"kind": noun_at(at), "alt": cond[-40:]}
            outer = _condition(s, at)                  # a case inside a proviso keeps the proviso's condition
            if outer:
                alt["when"] = outer
            bound = "min" if re.match(r"\s*이상", s[at:]) else "max"
            for m in money.AMOUNT.finditer(rest):
                add({**alt, bound: _won(m.group(0)), "unit": "원"})
            for m in _TIMES.finditer(rest):
                base = _base(rest[:m.start()])
                add({**alt, bound: int(m.group(1)), "unit": "배", **({"base": base} if base else {"base_unread": True})})
            for m in _RATIO.finditer(rest):
                num = float(m.group(2))
                add({**alt, "ratio": [int(num) if num.is_integer() else num, _DEN[m.group(1)]]})
    if any(_OTHER_BASE.search(part) and _HEAD.search(s[:at].rstrip().rsplit(" ", 1)[-1]) for at, part in parts):
        for p in out:
            if p.pop("base", None):
                p["base_unread"] = True
    for m in _REFERRED.finditer(s):
        add({"kind": m.group(1), "by_ref": True})
    if re.search(r"사형(?:\s*(?:,|또는|이나)|에\s*처)", s):
        add({"kind": "사형"})
    for m in re.finditer(r"무기(징역|금고)|무기\s*(?:또는|,|나)\s*[^.]{0,20}?(징역|금고)", s):
        add({"kind": "무기" + (m.group(1) or m.group(2))})
    if re.search(r"몰수(?:한다|하고|할 수 있다|하여야)", s):
        add({"kind": "몰수"})
    if re.search(r"추징(?:한다|하고|할 수 있다|하여야)", s) and not slots_mod.recovery(s):
        add({"kind": "추징"})
    return out


_CUSTODY_KINDS = ("징역", "금고", "구류", "자격정지")
_FINES = ("벌금", "과태료", "과징금", "과료", "이행강제금")


def sure(r: dict) -> bool:
    """Whether the code understood the whole of the sentence's penalty: only then is the answer asked about it."""
    return not r.get("unread") and not any(p.get("base_unread") for p in r.get("penalties") or [])


def read(sentence: str) -> dict:
    """{"penalties": [...], "combine": "or"|"may_both"|"both"|None} or {"levy": {"by": …}} for a sentence about how a
    fine already named is levied."""
    # 무기(無期) 또는 …, 2천만원(제5호에 해당하는 자는 …) 이하의 벌금: brackets out, their amounts read as alternatives
    s, parts = _brackets(sentence.strip())
    whole = sentence.strip()
    noun = _NOUN.search(s)
    higher = _higher(s) if noun else None
    why = next((name for name, rx in _UNSURE if noun and _NUMBER.search(whole) and rx.search(whole)), None)
    if higher and higher[0] is None:
        why = why or "중 높은 금액의 한쪽을 못 읽음"
    items = [] if why else _sentence_penalties(s, parts)
    if higher and not why:                             # the two sides are one ceiling, not alternatives
        items = [p for p in items if not any(k in p for k in ("max", "ratio", "formula")) or p["kind"] in _CUSTODY_KINDS]
        items.append({"kind": "벌금" if "벌금" in s else noun.group(0), **higher[0]})
    if not why and noun and _NUMBER.search(s) and _LIMIT.search(s):
        why = "하한액이나 총액의 한도"
        items = []
    if not why and noun and _NUMBER.search(s) and not any(set(p) - {"kind"} for p in items) and not _LEVY.search(s):
        why = "금액이 있으나 형식을 못 읽음"
    # "… 징역에 처하되, …에 상당하는 벌금을 병과한다": the term alone would be a part given as the whole
    if not why and noun and items and not any(p["kind"] in _FINES for p in items) and not _LEVY.search(s):
        why = "벌금·과태료의 액수를 못 읽음"
    if why:
        return {"unread": why, "penalties": [], "combine": None,
                **({"per_words": True} if _PER.search(whole) or _EVERY.search(whole) else {})}
    if _LEVY.search(s) and not any(set(p) - {"kind"} for p in items):
        m = _INSTRUMENT.search(s)
        return {"levy": {"by": m.group(1) if m else "unstated"}}
    combine = None
    if len(items) > 1:
        if re.search(r"병과할\s*수|병과할\s*수\s*있|이를\s*병과할", s):
            combine = "may_both"
        elif re.search(r"병과(?:한다|하여야)", s):
            combine = "both"
        elif re.search(r"(?:징역|금고|구류|자격정지)\s*(?:또는|이나|,)", s):
            combine = "or"
    return {"penalties": items, "combine": combine}


def _lead(uid: str, texts: dict[str, str]) -> str:
    while "." in uid:
        uid = uid.rsplit(".", 1)[0]
        for s in slots_mod.sentences(texts.get(uid, "")):
            if _PENALTY_END.search(s) and re.search(r"다음\s*각\s*[호목]", s):
                return s
    return ""


def _paragraph(uid: str) -> str:
    m = re.match(r"(.*?\.P\d+(?:_\d+)?)(?:\.|$)", uid)
    return m.group(1) if m else re.split(r"\.[IS]\d", uid)[0]


def _named(sentence: str, article: str, paragraph: str) -> list[str]:
    """The paragraphs and items of this article a sentence names: "제1항", "제1항부터 제3항까지", "제1항제2호", "제1호 및
    제6호" (items of the paragraph the sentence stands in)."""
    for unit in "항호":
        sentence = re.sub(rf"제(\d+){unit}부터\s*제(\d+){unit}까지",
                          lambda m: ", ".join(f"제{n}{unit}" for n in range(int(m[1]), int(m[2]) + 1)), sentence)
    out: list[str] = []
    base, bare = paragraph, None
    for m in re.finditer(r"제(\d+)항|제(\d+)호(?:의(\d+))?", sentence):
        if m[1]:
            out += [bare] if bare else []
            base = bare = f"{article}.P{m[1]}"
        else:
            out.append(f"{base}.I{m[2]}" + (f"_{m[3]}" if m[3] else ""))
            bare = None
    return out + ([bare] if bare else [])


def joint(texts: dict[str, str]) -> list[tuple[str, str]]:
    """[(scope, "may_both"|"both")] of the sentences that let a term and a fine be imposed together. The scope is a unit id
    whose own units are reached: the paragraphs the sentence names ("제1항의 …"), else the paragraph it stands in, else
    (a paragraph that says nothing but this) the article."""
    out = []
    for uid, text in texts.items():
        sentences = slots_mod.sentences(text)
        for s in sentences:
            plain = _brackets(s)[0]
            m = _JOINT.search(plain)
            if not m:
                continue
            how = "may_both" if re.match(r"할\s*수", m.group("how")) else "both"
            article = re.match(r"[^.]*\.[^.]+", uid).group(0)
            if "제외" in plain:                                        # an exception to 병과 itself: not read
                continue
            if re.search(r"처(?:한다|하거나|하며|하고)|과한다", plain):     # the penalty sentence itself: its own unit
                out.append((uid, how))
                continue
            here = article if uid == article or len(sentences) == 1 and not s.startswith("이 경우") else _paragraph(uid)
            scopes = _named(re.sub(r"제\d+조(?:의\d+)?(?:제\d+항)?(?:제\d+호(?:의\d+)?)?", "", plain), article, _paragraph(uid))
            out += [(x, how) for x in scopes or [here]]
    return out


def slot_readings(law: str, art: dict, spans: list[dict]) -> dict[str, dict]:
    """{slot: reading} of the sanction slots; `spans` as slot_notes takes them (slot_spans plus "hint"). A reading taken
    from the lead of a list has "lead": True."""
    texts = dict(irscore._nodes(law, art))
    together = joint(texts)
    out = {}
    for sp in spans:
        text = sp.get("text") or ""
        clause = text[sp["start"]:sp["end"]].strip(" ,")
        base = sp.get("except_of")                                  # sym/p7: a penalty proviso
        if not (base or sp["hint"] == "sanction" or (sp["hint"] == "permission|power" and _MAY_IMPOSE.search(clause))
                or _MAY_ADD.search(clause)
                or (_NOUN.search(clause) and _LIMIT.search(_brackets(clause)[0]) and _NUMBER.search(clause))):
            continue
        lead = "" if base else _lead(sp["uid"], texts)
        r = read(lead or clause)
        if not lead and not r.get("levy") and not r.get("penalties") and not r.get("unread"):   # a cut clause: all of it
            r = read(next((s for s in slots_mod.sentences(text) if clause in s), clause))
        kinds = {p.get("kind") for p in r.get("penalties") or []}
        if r.get("combine") in (None, "or") and "벌금" in kinds and kinds & set(_CUSTODY_KINDS):
            for scope, how in together:
                if sp["uid"] == scope or sp["uid"].startswith(scope + "."):
                    r = dict(r, combine=how)
        if r.get("levy") or r.get("penalties") or r.get("unread"):
            out[sp["slot"]] = dict(r, lead=True) if lead else dict(r, except_of=base) if base else r
    return out


def _show(p: dict) -> str:
    u = p.get("unit", "")
    bound = " ".join(f"{v}{q} {w}" for w, v, q in (("이상", p.get("min"), p.get("min_unit", u)), ("이하", p.get("max"), u))
                     if v is not None)
    if "higher_of" in p:
        bound = "[" + "] 와 [".join(_show(dict(q, kind="")) or q.get("base", "") for q in p["higher_of"]) + "] 중 높은 금액 이하"
    if p.get("by_ref"):
        bound = "다른 조문의 벌금형 (액수 없음)"
    if "ratio" in p:
        floor = p.get("min_ratio")
        bound = (f"{floor[1]}분의 {floor[0]} 이상 " if floor else "") + f"{p['ratio'][1]}분의 {p['ratio'][0]} 이하"
    if p.get("formula"):
        bound = "까지 (숫자 없는 상한)" if p.get("base") else "숫자 없는 상한"
    if p.get("per"):
        bound = f"1{ {'월': '개월'}.get(p['per'], p['per'])}당 {bound}"
    if p.get("base"):
        bound = f"{p['base']}{'' if p.get('formula') else '의 '}{bound}"
    elif p.get("base_unread"):
        bound += " (기준은 코드가 못 읽음)"
    if p.get("times"):
        bound += f" (횟수: {p['times']})"
    if p.get("added"):
        bound += " + 숫자 없는 금액을 더함"
    if p.get("alt"):
        bound += f" (다른 경우: {p['alt']})"
    if p.get("when"):
        bound += f" (이 경우에만: {p['when']})"
    if p.get("exact"):
        bound = bound.replace(" 이하", "") + " (정액)"
    return f"{p['kind']} {bound}".strip()


def note_of(r: dict) -> str:
    """The line the packet shows under a sanction slot."""
    if r.get("unread"):
        return f"(코드가 못 읽음: {r['unread']} — 원문대로 쓴다)"
    if r.get("levy"):
        return f"(코드가 읽음: 부과 절차 문장, 근거 {r['levy']['by']} — 액수 없음)"
    word = {"or": " · 또는", "may_both": " · 병과할 수 있음", "both": " · 병과"}.get(r.get("combine"), "")
    head = "머리 문장에서 이어받은 제재" if r.get("lead") else f"{r['except_of']} 의 예외" if r.get("except_of") else "읽은 제재"
    head = head if sure(r) else f"일부만 읽음, {head}"
    return f"(코드가 읽음 — {head}: " + " / ".join(map(_show, r["penalties"])) + word + ")"


_MONTHS = {"년": 12, "개월": 1}


def _norm(value, unit):
    return (value * _MONTHS[unit], "개월") if unit in _MONTHS and isinstance(value, (int, float)) else (value, unit)


def _has(want: dict, got: list[dict]) -> bool:
    for p in got:
        if want.get("by_ref"):                  # the other provision's fine: nothing to compare
            return True
        if p.get("kind") != want["kind"]:
            continue
        if "higher_of" in want:
            key = lambda qs: sorted((q.get("max") or 0, q.get("min") or 0) for q in qs if isinstance(q, dict))
            if isinstance(p.get("higher_of"), list) and key(p["higher_of"]) == key(want["higher_of"]):
                return True
            continue
        if "ratio" in want:
            r = p.get("ratio")
            if isinstance(r, list) and len(r) == 2 and r[1] and abs(r[0] / r[1] - want["ratio"][0] / want["ratio"][1]) < 1e-12:
                low, mine = want.get("min_ratio"), p.get("min_ratio")
                if not low or (isinstance(mine, list) and len(mine) == 2 and mine[1] and abs(mine[0] / mine[1] - low[0] / low[1]) < 1e-12):
                    return True
            continue
        at = lambda q, k: _norm(q.get(k), q.get("min_unit", q.get("unit")) if k == "min" else q.get("unit"))
        if all(k not in want or at(p, k) == at(want, k) for k in ("min", "max")):
            return True
    return False


# what the reading says about an amount → the key the item then needs
_NEEDS = {"per": "per", "times": "times", "added": "plus", "when": "when", "alt": "when", "exact": "exact"}


def _needs(p: dict) -> list[str]:
    return sorted({key for k, key in _NEEDS.items() if p.get(k)})


def _missing(item: dict, p: dict) -> list[str]:
    return [k for k in _needs(p) if not item.get(k) or item[k] == "⊤"]


def _mine(ans: dict | None, art: dict):
    """(slot, reading, the answer's sanction entries of that slot's unit)."""
    units = {s["slot"]: s["unit"] for s in art["slots"]}
    entries = []
    for e in (ans or {}).get("sanctions") or []:
        if not isinstance(e, dict):
            continue
        refs = [v if v.startswith(art["law"] + ".") else f"{art['law']}.{v}"
                for v in (e.get("src"), e.get("id")) if isinstance(v, str)]
        entries.append(([r for r in refs if ".A" in r], e))
    for slot, r in (art.get("penalties") or {}).items():
        u = units.get(slot, "")
        yield slot, r, [e for refs, e in entries
                        if any(x == u or x.startswith(u + ".") or u.startswith(x + ".") for x in refs)]


def _items(entry: dict) -> list[dict]:
    return [p for p in entry.get("penalties") or [] if isinstance(p, dict)]


def _apart(r: dict, art: dict, mine: list[dict]) -> list[tuple[dict, str]]:
    """(entry, kind) where an amount of a penalty proviso stands outside the entry that holds the base slot's amount of
    that kind: two entries would be two ceilings side by side, not a ceiling and its exception."""
    base = (art.get("penalties") or {}).get(r.get("except_of")) or {}
    out = []
    for p in r.get("penalties") or []:
        main = [q for q in base.get("penalties") or [] if q["kind"] == p["kind"] and not _needs(q)]
        holds = lambda e: any(_has(q, _items(e)) for q in main)
        if main and any(_has(p, _items(e)) and not holds(e) for e in mine):
            out += [(e, p["kind"]) for e in mine if (_has(p, _items(e)) or holds(e))]
    return out


def apply_joint(ans: dict | None, art: dict) -> int:
    """Set by code what a 병과 sentence says, on every entry it reaches: the lead of a list, a later sentence or another
    paragraph states it, and the entry of one item need not repeat it. Only "or" or nothing is replaced. Returns the
    number of entries set."""
    n = 0
    for _, r, mine in _mine(ans, art):
        if r.get("combine") not in ("may_both", "both") or r.get("except_of"):
            continue
        for e in mine:
            kinds = {p.get("kind") for p in _items(e)}
            if "벌금" in kinds and kinds & set(_CUSTODY_KINDS) and e.get("combine") in (None, "or"):
                e["combine"] = r["combine"]
                n += 1
    return n


def _multiple(ratio) -> int | float | None:
    """n/d of a ratio as a number of at most four decimals, or None."""
    if not (isinstance(ratio, list) and len(ratio) == 2 and all(isinstance(x, (int, float)) for x in ratio) and ratio[1]):
        return None
    v = round(ratio[0] / ratio[1], 4)
    if abs(v * ratio[1] - ratio[0]) > 1e-9:
        return None
    return int(v) if v == int(v) else v


def _as_multiple(item: dict) -> bool:
    """`ratio` [n, d] (and `min_ratio`) written as `max` (and `min`) in 배, where nothing stated is lost."""
    top, low = _multiple(item.get("ratio")), _multiple(item.get("min_ratio"))
    if top is None or ("min_ratio" in item and low is None):
        return False
    if ("max" in item and item["max"] != top) or ("min_ratio" in item and "min" in item and item["min"] != low) \
            or item.get("min_unit", "배") != "배":
        return False
    item.pop("ratio")
    item.pop("min_unit", None)
    item.update(max=top, unit="배")
    if "min_ratio" in item:
        item.pop("min_ratio")
        item["min"] = low
    return True


def multiples(ans: dict | None, art: dict) -> int:
    """A multiple is written `max` with unit 배, not as a `ratio`. Set by code where the meaning is certain: the item says
    both `ratio` and 배, or it says `ratio` n/d and the code read the same number of 배 for that kind. A fraction with no
    exact decimal keeps its `ratio` and loses the unit. Returns the number of items changed."""
    n = 0
    for e in (ans or {}).get("sanctions") or []:
        for i in _items(e) if isinstance(e, dict) else []:
            if i.get("unit") == "배" and "ratio" in i:
                if _as_multiple(i):
                    n += 1
                elif _multiple(i["ratio"]) is None and not any(k in i for k in ("max", "min", "min_ratio")):
                    del i["unit"]
                    n += 1
    for _, r, mine in _mine(ans, art):
        read = {(p.get("kind"), p.get("max")) for p in r.get("penalties") or [] if p.get("unit") == "배"}
        for i in (i for e in mine for i in _items(e)):
            if "ratio" in i and "unit" not in i and (i.get("kind"), _multiple(i["ratio"])) in read:
                n += _as_multiple(i)
    return n


def problems(ans: dict | None, art: dict) -> list[str]:
    """What the code read in the text and the entries of that slot's unit lack or state otherwise."""
    out = []
    for slot, r, mine in _mine(ans, art):
        if not mine:
            continue                                      # sanction_problems asks for the entry
        items = [p for e in mine for p in _items(e)]
        if r.get("levy"):
            if not any(e.get("levy") for e in mine):
                out.append(f'{slot}: 부과 절차 문장이다 — 항목을 "levy":{{"by":"{r["levy"]["by"]}"}} 형식으로 쓴다 (액수를 만들지 않는다)')
            continue
        if not sure(r):                                   # the code is not sure: nothing is asked
            continue
        lack = [p for p in r["penalties"] if not _has(p, items)]
        if lack:
            out.append(f"{slot}: 원문의 제재가 penalties 에 없거나 다르다 — " + " / ".join(map(_show, lack)))
        for p in r["penalties"]:
            same = [i for i in items if _has(p, [i])]
            if _needs(p) and same and all(_missing(i, p) for i in same):
                out.append(f"{slot}: {_show(p)} — 항목에 {'·'.join(_missing(same[0], p))} 칸이 있어야 한다 (조건 없는 총액 상한이 아니다)")
        if r.get("except_of") and _apart(r, art, mine):
            out.append(f"{slot}: 단서의 액수는 {r['except_of']} 의 제재 항목 penalties 에 \"when\" 을 붙여 함께 쓴다 (따로 항목을 만들지 않는다)")
        if r.get("combine") and not r.get("except_of") and not any(e.get("combine") == r["combine"] for e in mine):
            out.append(f"{slot}: combine 은 {r['combine']}")
    return out


def mark_review(ans: dict | None, art: dict, asked: bool = True) -> int:
    """Mark for review what still says less than the text after it was asked once, so that no cap is made of it
    (`symir.cap_of_penalties`). A slot the code is not sure of is never asked about, so it is marked at once (`asked`
    False) where its sentence says per day or per occasion, or its part that was read needs a key. Returns how many items
    or entries were marked."""
    n = 0
    for _, r, mine in _mine(ans, art):
        if sure(r) and not asked:
            continue
        for e in mine if r.get("per_words") else []:
            for i in _items(e):
                if any(k in i for k in ("max", "ratio", "higher_of")) and not (i.get("per") or i.get("times") or i.get("review")):
                    i["review"] = "원문에 기간·횟수마다의 액수가 있는데 코드가 문장을 못 읽음"
                    n += 1
        for e, kind in _apart(r, art, mine) if r.get("except_of") else []:
            for i in _items(e):
                if i.get("kind") == kind and not i.get("review"):
                    i["review"] = f"{r['except_of']} 의 상한과 단서의 액수가 다른 항목에 있다"
                    n += 1
        special = [p for p in r.get("penalties") or [] if _needs(p)]
        for e in mine if special else []:
            if not e.get("penalties"):                    # a cap the model wrote itself
                if e.get("cap"):
                    e.update(cap=[], review="원문은 " + " / ".join(map(_show, special)))
                    n += 1
                continue
            for p in special:
                base = (art.get("penalties") or {}).get(r.get("except_of")) or {}      # the main amount of an exception
                plain = [q for q in [*r["penalties"], *(base.get("penalties") or [])] if q["kind"] == p["kind"] and not _needs(q)]
                for i in _items(e):
                    if (i.get("kind") != p["kind"] or not any(k in i for k in ("max", "ratio", "higher_of")) or not _missing(i, p)
                            or i.get("review") or _has_any(plain, i)):
                        continue
                    if _has(p, [i]) or not plain:
                        i["review"] = "원문은 " + _show(p)
                        n += 1
    return n


def _has_any(wants: list[dict], item: dict) -> bool:
    return any(_has(q, [item]) for q in wants)
