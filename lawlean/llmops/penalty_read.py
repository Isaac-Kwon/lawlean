# SPDX-License-Identifier: Apache-2.0
"""Penalties of a sanction slot read by code from its sentence, or from the lead sentence of the list it stands in
(sym/p6): shown in the request and compared with the answer. The wording of penalties is regular, so only fixed forms are
read: what is not read is never asked for, and a value that was read is asked again when the answer lacks it.

Reader version penalty/2: keeps the per-day basis (`per`), reads "…의 범위에서" as a ceiling, reads alternatives given in
brackets (`alt`), keeps the base of a rate or multiple (`base`, or `base_unread`) and marks a part added without a number
(`added`). penalty/1 (commit 4aa0bd12) is the reader of the frozen sym/p6 check."""
from __future__ import annotations

import re

from lawlean.annot import irscore
from lawlean.corpus import slots as slots_mod
from lawlean.extract import money

VERSION = "penalty/2"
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
_ADDED = re.compile(r"(?:을|를)\s*(?:더한|합한|합산한|가산한)\s*(?:금액|액)")
# the words before "…의 N분의 M" or "…의 N배" that name what is multiplied
_BASE = re.compile(r"((?:[^\s,.]+\s)?[^\s,.]*(?:액|가격|지가|이익|자본|임금|보험료|비용|총액|대금|수수료|예치가맹금))\s*(?:의|에)?\s*$")


def _base(before: str) -> str | None:
    both = re.search(r"(이익\s*또는\s*(?:회피한\s*)?손실액)\s*(?:의|에)?\s*$", before)
    if both:
        return both.group(1)
    m = _BASE.search(before)
    if not m:
        return None
    words = m.group(1).split()
    words = words[1:] if len(words) > 1 and words[0].endswith("당") else words          # "1일당 장부가액"
    if len(words) > 1 and (words[0] in ("그", "해당", "같은", "각", "또는", "및") or re.search(r"(는|은|한|인|할|에게|에|을|를|의|로|서|과|와)$", words[0])):
        words = words[1:]
    return None if words == ["금액"] or words[-1] in ("금액", "액") and len(words) == 1 else " ".join(words)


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
        per = [(m.end(), _PER_NAME[m.group(1)]) for m in _PER.finditer(s)]
        added = bool(_ADDED.search(s))
        for at, what, bound, value in sorted(found, key=lambda x: x[0]):
            kind, extra = noun_at(at), {}
            basis = next((n for end, n in per if 0 <= at - end <= 60), None)
            if basis:
                extra["per"] = basis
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
                         and all(p.get(k) == extra.get(k) for k in ("per", "added", "alt"))
                         and (p.get("base") == extra.get("base") or p.get("base_unread") or extra.get("base_unread"))), None)
            if same:
                same[bound] = value
                if extra.get("base"):
                    same["base"] = extra["base"]
                    same.pop("base_unread", None)
            else:
                add({"kind": kind, bound: value, "unit": unit, **extra})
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
    if p.get("per"):
        bound = f"1{p['per']}당 {bound}"
    if p.get("base"):
        bound = f"{p['base']}의 {bound}"
    elif p.get("base_unread"):
        bound += " (기준은 코드가 못 읽음)"
    if p.get("added"):
        bound += " + 숫자 없는 금액을 더함"
    if p.get("alt"):
        bound += f" (다른 경우: {p['alt']})"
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


def problems(ans: dict | None, art: dict) -> list[str]:
    """What the code read in the text and the entries of that slot's unit lack or state otherwise."""
    units = {s["slot"]: s["unit"] for s in art["slots"]}
    entries = []
    for e in (ans or {}).get("sanctions") or []:
        if not isinstance(e, dict):
            continue
        refs = [v if v.startswith(art["law"] + ".") else f"{art['law']}.{v}"
                for v in (e.get("src"), e.get("id")) if isinstance(v, str)]
        entries.append(([r for r in refs if ".A" in r], e))
    out = []
    for slot, r in (art.get("penalties") or {}).items():
        u = units.get(slot, "")
        mine = [e for refs, e in entries if any(x == u or x.startswith(u + ".") or u.startswith(x + ".") for x in refs)]
        if not mine:
            continue                                      # sanction_problems asks for the entry
        items = [p for e in mine for p in e.get("penalties") or [] if isinstance(p, dict)]
        if r.get("levy"):
            if not any(e.get("levy") for e in mine):
                out.append(f'{slot}: 부과 절차 문장이다 — 항목을 "levy":{{"by":"{r["levy"]["by"]}"}} 형식으로 쓴다 (액수를 만들지 않는다)')
            continue
        lack = [p for p in r["penalties"] if not p.get("per") and not _has(p, items)]
        if lack:
            out.append(f"{slot}: 원문의 제재가 penalties 에 없거나 다르다 — " + " / ".join(map(_show, lack)))
        if r.get("combine") and not any(e.get("combine") == r["combine"] for e in mine):
            out.append(f"{slot}: combine 은 {r['combine']}")
    return out
