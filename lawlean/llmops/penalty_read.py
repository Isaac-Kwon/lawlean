# SPDX-License-Identifier: Apache-2.0
"""Penalties of a sanction slot read by code from its sentence, or from the lead sentence of the list it stands in
(sym/p6): shown in the request and compared with the answer. The wording of penalties is regular, so only fixed forms are
read: what is not read is never asked for, and a value that was read is asked again when the answer lacks it.

Reader version penalty/3: keeps what an amount is per (`per`: 1일당, 매달, 매회 …) and the number of times (`times`),
reads "…의 범위에서" as a ceiling and a ceiling given without a number (`formula`), alternatives in brackets (`alt`), the
condition of a proviso or fallback amount (`when`), a part added without a number (`added`) and the base of a rate or
multiple as the whole source phrase (`base`) or not at all (`base_unread`). penalty/1 (commit 4aa0bd12) is the reader of
the frozen sym/p6 check, penalty/2 (af01a3a0) that of the second reader sample."""
from __future__ import annotations

import re

from lawlean.annot import irscore
from lawlean.corpus import slots as slots_mod
from lawlean.extract import money

VERSION = "penalty/3"
_M = money.AMOUNT.pattern.removesuffix(r"\s*원").replace(rf"(?<![\d,])", "") + r"\s*원"
_TERM = re.compile(r"(?:(\d+)\s*(년|개월|일)\s*이상\s*(?:의\s*)?)?(?:(\d+)\s*(년|개월|일)\s*(이하)\s*)?의?\s*(?:유기\s*)?"
                   r"(징역|금고|구류|자격정지)")
# "1천만원 이상 5천만원 이하의 벌금", "5억원 이하의 범위에서 …과징금", "10억원을 초과하지 아니하는 범위에서 …과징금"
_BOUND = r"\s*(이상|이하|미만|이내|의\s*범위|을\s*초과하지\s*(?:아니|않)\S*|을\s*넘지\s*(?:아니|않)\S*)"
_AMOUNT = re.compile(rf"({_M}){_BOUND}")
_TIMES = re.compile(r"(\d+)\s*배(?:\s*(이상|이하))?")
_DEN = {"100분": 100, "1천분": 1000, "1000분": 1000, "1만분": 10000, "1만": 10000, "10000분": 10000}
_RATIO = re.compile(r"(100분|1천분|1000분|1만분|10000분)의\s*(\d+(?:\.\d+)?)")
_PER = re.compile(r"(1일|하루|1건|1명|1회|1대|1개|1톤|1제곱미터|1킬로그램)\s*당")
_PER_NAME = {"하루": "일", "1일": "일", "1건": "건", "1명": "명", "1회": "회", "1대": "대", "1개": "개", "1톤": "톤",
             "1제곱미터": "제곱미터", "1킬로그램": "킬로그램"}
_EVERY = re.compile(r"(?<![가-힣])매\s*(일|달|월|년|회)(?![가-힣])")
_EVERY_NAME = {"일": "일", "달": "월", "월": "월", "년": "년", "회": "회"}
# how often it may be imposed, kept apart from the amount
_COUNT = re.compile(r"(?:매년|\d+년에|연간)\s*\d+\s*(?:회|차례)(?!\s*이상)")
_ADDED = re.compile(r"(?:을|를)\s*(?:더한|합한|합산한|가산한)\s*(?:금액|액)"
                    r"|에\s*(?:해당|상당)하는\s*(?:금액|액)(?:과|와)\s+[^.]{0,60}?(?:비용|금액|액)(?:을|를|\s*이하)")
# the condition under which a proviso or fallback amount applies
_PROVISO = re.compile(r"^다만,?\s*(.*?(?:경우|때)(?:\s*등)?)(?:에는|에|는)(?![가-힣])")
_FALLBACK = re.compile(r"([^.]*?(?:매출|영업|이익|손실액|수입)[^.]{0,40}?(?:없거나|없는|곤란한|어려운)[^.]*?(?:경우|때)(?:\s*등)?)"
                       r"(?:에는|에)(?![가-힣])")
_FORMULA = (re.compile(r"([^,.]+?)에\s*(?:상당|상응|해당)하는\s*(?:금액|액)(?:의\s*범위|\s*이하|을\s*(?:초과하지|넘지)\s*(?:아니|않)\S*\s*범위)"),
            re.compile(r"([^,.]+?)(?:을|를)\s*(?:초과하지|넘지)\s*(?:아니|않)\S*\s*범위"))
# The base of "…의 N분의 M" or "…의 N배": the whole phrase of the source, or nothing. It is walked leftwards from its head
# noun over the forms known to belong to it until a word that closes another part of the sentence; anything else there
# means the phrase may go on, and then it is not read.
_HEAD = re.compile(r"(?:액|가격|지가|이익|자본|임금|보험료|비용|총액|대금|수수료|임대료|사용료|점용료|보증금|부담금|보상금|예치가맹금|금액)$")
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
        for m in _TIMES.finditer(s):
            if re.search(r"(벌금|과태료|과징금|이행강제금)|에\s*(?:상당|해당)하는", s[m.end():m.end() + 45]):
                found.append((m.start(), "times", "min" if m.group(2) == "이상" else "max", int(m.group(1))))
        for m in _RATIO.finditer(s):
            if re.match(r"\s*이상", s[m.end():]):               # a lower bound: the form has no place for it
                continue
            if re.search(r"벌금|과태료|과징금|이행강제금", s[m.end():m.end() + 90]):
                num = float(m.group(2))
                found.append((m.start(), "ratio", "max", [int(num) if num.is_integer() else num, _DEN[m.group(1)]]))
        per = [(m.end(), _PER_NAME[m.group(1)], 60) for m in _PER.finditer(s)]
        per += [(m.end(), _EVERY_NAME[m.group(1)], 30) for m in _EVERY.finditer(s)]
        count = _COUNT.search(s)
        added = bool(_ADDED.search(s))
        proviso = _PROVISO.match(s)
        for at, what, bound, value in sorted(found, key=lambda x: x[0]):
            kind, extra = noun_at(at), {}
            basis = next((n for end, n, far in per if 0 <= at - end <= far), None)
            if count and kind == "이행강제금":
                extra["times"] = count.group(0)
                basis = "회" if basis in (None, "년") else basis
            if basis:
                extra["per"] = basis
            when = proviso or next((m for m in _FALLBACK.finditer(s) if m.end() <= at), None)
            if when:
                extra["when"] = when.group(1).strip()[-80:]
            elif s.startswith("다만"):
                extra["when"] = "다만 (조건을 못 읽음)"
            if what != "won":
                base = _base(s[:at])
                extra.update({"base": base} if base else {"base_unread": True})
            if added:
                extra["added"] = True
            if what == "ratio":
                add({"kind": kind, "ratio": value, **extra})
                continue
            unit = "원" if what == "won" else "배"
            # one item for "2배 이상 5배 이하", and for a number named twice (in a condition and as the ceiling)
            same = next((p for p in out if p["kind"] == kind and p.get("unit") == unit and p.get(bound, value) == value
                         and all(p.get(k) == extra.get(k) for k in ("per", "times", "added", "alt", "when"))
                         and (p.get("base") == extra.get("base") or p.get("base_unread") or extra.get("base_unread"))), None)
            if same:
                same[bound] = value
                if extra.get("base"):
                    same["base"] = extra["base"]
                    same.pop("base_unread", None)
            else:
                add({"kind": kind, bound: value, "unit": unit, **extra})
        # "2억원(… 관리업자는 1억원) 이하": another amount for another case, given without "경우"
        for at, part in parts:
            m = money.AMOUNT.search(part)
            if (m and "경우" not in part and re.search(r"(?:원|배|\d)$", s[:at].rstrip())
                    and re.search(r"(?:은|는)$", part[:m.start()].strip()) and re.match(r"\s*(?:이하|이내)?\s*$", part[m.end():])):
                add({"kind": noun_at(at), "alt": part[:m.start()].strip()[-60:], "max": _won(m.group(0)), "unit": "원"})
        # a ceiling given by a formula without a number: the base, or that it was not read
        if not any(set(p) - {"kind"} for p in out):
            for form in _FORMULA:
                m = form.search(s)
                if m:
                    base = _base(m.group(1))
                    add({"kind": noun_at(m.start()), "formula": True, **({"base": base} if base else {"base_unread": True})})
                    break
        # alternatives in brackets: "(제5호의 경우에는 5억원)", "(… 3배에 해당하는 금액이 … 초과하는 경우에는 그 이익의 3배 …)"
        for at, part in parts:
            cut = list(re.finditer(r"경우(?:에는|는|에)?", part))
            if not cut:
                continue
            cond, rest = part[:cut[-1].end()].strip(), part[cut[-1].end():]
            alt = {"kind": noun_at(at), "alt": cond[-40:]}
            bound = "min" if re.match(r"\s*이상", s[at:]) else "max"
            for m in money.AMOUNT.finditer(rest):
                add({**alt, bound: _won(m.group(0)), "unit": "원"})
            for m in _TIMES.finditer(rest):
                base = _base(rest[:m.start()])
                add({**alt, bound: int(m.group(1)), "unit": "배", **({"base": base} if base else {"base_unread": True})})
            for m in _RATIO.finditer(rest):
                num = float(m.group(2))
                add({**alt, "ratio": [int(num) if num.is_integer() else num, _DEN[m.group(1)]]})
    if re.search(r"사형(?:\s*(?:,|또는|이나)|에\s*처)", s):
        add({"kind": "사형"})
    for m in re.finditer(r"무기(징역|금고)|무기\s*(?:또는|,|나)\s*[^.]{0,20}?(징역|금고)", s):
        add({"kind": "무기" + (m.group(1) or m.group(2))})
    if re.search(r"몰수(?:한다|하고|할 수 있다|하여야)", s):
        add({"kind": "몰수"})
    if re.search(r"추징(?:한다|하고|할 수 있다|하여야)", s):
        add({"kind": "추징"})
    return out


def read(sentence: str) -> dict:
    """{"penalties": [...], "combine": "or"|"may_both"|"both"|None} or {"levy": {"by": …}} for a sentence about how a
    fine already named is levied."""
    # 무기(無期) 또는 …, 2천만원(제5호에 해당하는 자는 …) 이하의 벌금: brackets out, their amounts read as alternatives
    s, parts = _brackets(sentence.strip())
    items = _sentence_penalties(s, parts)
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


def slot_readings(law: str, art: dict, spans: list[dict]) -> dict[str, dict]:
    """{slot: reading} of the sanction slots; `spans` as slot_notes takes them (slot_spans plus "hint"). A reading taken
    from the lead of a list has "lead": True."""
    texts = dict(irscore._nodes(law, art))
    out = {}
    for sp in spans:
        text = sp.get("text") or ""
        clause = text[sp["start"]:sp["end"]].strip(" ,")
        if sp["hint"] != "sanction" and not (sp["hint"] == "permission|power" and _MAY_IMPOSE.search(clause)):
            continue
        lead = _lead(sp["uid"], texts)
        r = read(lead or clause)
        if not lead and not r.get("levy") and not r.get("penalties"):     # a cut clause: the whole sentence
            r = read(next((s for s in slots_mod.sentences(text) if clause in s), clause))
        if r.get("levy") or r.get("penalties"):
            out[sp["slot"]] = dict(r, lead=True) if lead else r
    return out


def _show(p: dict) -> str:
    u = p.get("unit", "")
    bound = " ".join(f"{v}{u} {w}" for w, v in (("이상", p.get("min")), ("이하", p.get("max"))) if v is not None)
    if "ratio" in p:
        bound = f"{p['ratio'][1]}분의 {p['ratio'][0]} 이하"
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
    return f"{p['kind']} {bound}".strip()


def note_of(r: dict) -> str:
    """The line the packet shows under a sanction slot."""
    if r.get("levy"):
        return f"(코드가 읽음: 부과 절차 문장, 근거 {r['levy']['by']} — 액수 없음)"
    word = {"or": " · 또는", "may_both": " · 병과할 수 있음", "both": " · 병과"}.get(r.get("combine"), "")
    head = "머리 문장에서 이어받은 제재" if r.get("lead") else "읽은 제재"
    return f"(코드가 읽음 — {head}: " + " / ".join(map(_show, r["penalties"])) + word + ")"


_MONTHS = {"년": 12, "개월": 1}


def _norm(value, unit):
    return (value * _MONTHS[unit], "개월") if unit in _MONTHS and isinstance(value, (int, float)) else (value, unit)


def _has(want: dict, got: list[dict]) -> bool:
    for p in got:
        if p.get("kind") != want["kind"]:
            continue
        if "ratio" in want:
            r = p.get("ratio")
            if isinstance(r, list) and len(r) == 2 and r[1] and abs(r[0] / r[1] - want["ratio"][0] / want["ratio"][1]) < 1e-12:
                return True
            continue
        if all(k not in want or _norm(p.get(k), p.get("unit")) == _norm(want[k], want["unit"]) for k in ("min", "max")):
            return True
    return False


# what the reading says about an amount → the key the item then needs
_NEEDS = {"per": "per", "times": "times", "added": "plus", "when": "when", "alt": "when"}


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
        lack = [p for p in r["penalties"] if not _has(p, items)]
        if lack:
            out.append(f"{slot}: 원문의 제재가 penalties 에 없거나 다르다 — " + " / ".join(map(_show, lack)))
        for p in r["penalties"]:
            same = [i for i in items if _has(p, [i])]
            if _needs(p) and same and all(_missing(i, p) for i in same):
                out.append(f"{slot}: {_show(p)} — 항목에 {'·'.join(_missing(same[0], p))} 칸이 있어야 한다 (조건 없는 총액 상한이 아니다)")
        if r.get("combine") and not any(e.get("combine") == r["combine"] for e in mine):
            out.append(f"{slot}: combine 은 {r['combine']}")
    return out


def mark_review(ans: dict | None, art: dict) -> int:
    """Mark for review what still says less than the text after it was asked once, so that no cap is made of it
    (`symir.cap_of_penalties`). Returns how many items or entries were marked."""
    n = 0
    for _, r, mine in _mine(ans, art):
        special = [p for p in r.get("penalties") or [] if _needs(p)]
        for e in mine if special else []:
            if not e.get("penalties"):                    # a cap the model wrote itself
                if e.get("cap"):
                    e.update(cap=[], review="원문은 " + " / ".join(map(_show, special)))
                    n += 1
                continue
            for p in special:
                plain = [q for q in r["penalties"] if q["kind"] == p["kind"] and not _needs(q)]
                for i in _items(e):
                    if (i.get("kind") != p["kind"] or not any(k in i for k in ("max", "ratio")) or not _missing(i, p)
                            or i.get("review") or _has_any(plain, i)):
                        continue
                    if _has(p, [i]) or not plain:
                        i["review"] = "원문은 " + _show(p)
                        n += 1
    return n


def _has_any(wants: list[dict], item: dict) -> bool:
    return any(_has(q, [item]) for q in wants)
