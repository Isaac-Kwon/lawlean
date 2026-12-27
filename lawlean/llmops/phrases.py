# SPDX-License-Identifier: Apache-2.0
"""sym/p11: every source phrase states where it went.

Code cuts the text of every unit of an article into phrases whose character spans cover it without gap or overlap, and
numbers them. The answer says for every number the place of its formula that carries the phrase ("N1.cond:name") or
that nothing does ("-:reason"). Code then checks what it can: every number answered, the place exists, a connective
agrees with an operator of the place, numbers agree. A phrase that is not carried, or whose claim does not pass, is
quoted beside the formula as an open qualifier (`formalised: false`, `state: "open"`).

A check that passes says only that the named place exists and holds what code can compare. It does not say that the
place means what the phrase means, nor that the variables are linked as the text links the parties. Review candidates."""
from __future__ import annotations

import json
import re
from fractions import Fraction

from lawlean.annot.irscore import _nodes
from lawlean.llmops import carried, second_ask

CONNECTIVE = "connective"
# ── cutting ──────────────────────────────────────────────────────────────────────────────────────────
_OPEN, _CLOSE = "(「“[<", ")」”]>"
_SENTENCE = re.compile(r"(?<=[^\d\s]\.)\s+(?=[^\d\s])")
_FORMAL = re.compile(r"^\s*(?:<[^>]*>|\[[^\]]*\]|\(\s*(?:이하|이라)[^()]*(?:\([^()]*\))?[^()]*\)|이 경우,?|삭제.*|[.,ㆍ·:;\s]*)\s*$")
_LIMIT_WORD = re.compile(r"한정|제외|포함")
_DELEGATION = re.compile(r"(?:[^\s,()]+(?:령|규칙|조례|고시|규정|규약|정관|장관|청장|처장|위원회))(?:으?로|이|가|에서)\s*"
                         r"(?:따로\s*)?정(?:하여\s*고시)?(?:하는|한)(?:\s*(?:바|절차|방법|기준)(?:\s*및\s*(?:절차|방법|기준))?"
                         r"(?:에\s*(?:따라|따른|의하여))?)?")
_AMOUNT = r"\d[\d,]*(?:\.\d+)?(?:\s*(?:천|백|십)(?![가-힣]*항))?(?:\s*[만억조])?(?:\s*\d*\s*(?:천|백|십)?만)?"
_UNITS = r"(?:분의\s*\d[\d,]*|개월|년간|년|일간|일|주일|주|시간|원|명|인|회|배|세|퍼센트|％|%|제곱미터|킬로미터|미터|톤|개|건|분)"
_BOUND = r"(?:\s*(?:이상|이하|이내|미만|초과|이전|이후|까지|부터|마다))*"
_NUMBER = re.compile(rf"(?<![\d제.,]){_AMOUNT}\s*{_UNITS}{_BOUND}(?:의)?")
_CONNECT_WORD = re.compile(r"(?<=\s)(?:및|또는|혹은|내지)(?=\s)")
_CONNECT_ENDING = re.compile(r"(?<![^\s])[^\s(),]*(?:거나|이나)(?=[\s,])")
_CONNECT_WA = re.compile(r"(?<![^\s])[^\s(),]*[가-힣)」](?<!초)(?<!결)(?<!효)(?<!부)(?<!경)(?<!통)(?<!성)(?:와|과)(?=\s)")
_CONDITION = re.compile(r"(?:경우(?:에는|에도|로서|에)?|때(?:에는|에도|에)?|[하되이으]면|불구하고|제외하고는?|아니하고는?|없이)(?=[\s,])")
_HOLDER = re.compile(r"(?:(?:자|장|관|원|청|처|회|부|단|인|체|사|수|령|국가|단체|시장|군수|구청장|법원|검사|사람|\))(?:은|는|께서는?)"
                     r"|에게(?:는|도)?)(?=[\s,])")
_FINAL = re.compile(r"(?:[^\s,()]+(?:하여야|해야|어야|여야|아야)\s*(?:한다|하며|하고)|[^\s,()]+서는\s*아니\s*(?:된다|되며)"
                    r"|[^\s,()]+\s+수\s*(?:있다|없다|있으며|없으며|있고|없고)|[^\s,()]+지\s*(?:아니한다|아니하며|못한다)"
                    r"|[^\s,()]*[가-힣]다)(?=[.,\s]*$)")
_COMMA = re.compile(r",(?=\s)")
_HANGUL = re.compile(r"[0-9A-Za-z가-힣一-龥]")
ITEM_UNIT = re.compile(r"\.[IS]\d+(?:_\d+)?$")


def _depths(text: str) -> list[int]:
    """The bracket depth before each character; an opening bracket counts from itself, a closing one up to itself."""
    out, depth = [], 0
    for c in text:
        if c in _OPEN:
            out.append(depth)
            depth += 1
        elif c in _CLOSE and depth:
            depth -= 1
            out.append(depth)
        else:
            out.append(depth)
    return out


def _outer(text: str, open_: str, close: str) -> list[tuple[int, int]]:
    out, depth, start = [], 0, 0
    for i, c in enumerate(text):
        if c == open_:
            if not depth:
                start = i
            depth += 1
        elif c == close and depth:
            depth -= 1
            if not depth:
                out.append((start, i + 1))
    return out


def cut_unit(text: str, item: bool = False) -> list[tuple[int, int, str]]:
    """[(start, end, kind)] covering `text` exactly. Kinds: proviso, condition, limit (a parenthetical), holder,
    verb, number, connective, delegation, item, phrase, formal (nothing to carry: tags, naming clauses, punctuation)."""
    if not text:
        return []
    depth = _depths(text)
    cuts: set[int] = {0, len(text)}
    spans: list[tuple[int, int, str, int]] = []          # (start, end, kind, priority)

    def take(a: int, b: int, kind: str, pri: int) -> None:
        cuts.update((a, b))
        spans.append((a, b, kind, pri))

    for o, c in (("(", ")"), ("<", ">"), ("[", "]")):
        for a, b in _outer(text, o, c):
            if not depth[a]:
                inner = text[a:b]
                formal = _FORMAL.match(inner) and not _LIMIT_WORD.search(inner)
                take(a, b, "formal" if formal else "limit", 9)

    def free(a: int) -> bool:
        return not depth[a]

    ends = [m.start() for m in _SENTENCE.finditer(text) if free(m.start())]
    cuts.update(m.end() for m in _SENTENCE.finditer(text) if free(m.start()))
    for rx, kind, pri in ((_DELEGATION, "delegation", 8), (_NUMBER, "number", 7), (_CONNECT_WORD, CONNECTIVE, 6),
                          (_CONNECT_ENDING, CONNECTIVE, 5), (_CONNECT_WA, CONNECTIVE, 5)):
        for m in rx.finditer(text):
            if free(m.start()) and not any(m.start() < b and a < m.end() for a, b, _, p in spans if p >= pri):
                take(m.start(), m.end(), kind, pri)
    for rx, kind, pri in ((_CONDITION, "condition", 3), (_HOLDER, "holder", 2)):
        for m in rx.finditer(text):
            if free(m.start()):
                cuts.add(m.end())
                spans.append((m.start(), m.end(), kind, pri))
    start = 0
    for end in [*ends, len(text)]:
        sentence = text[start:end]
        m = _FINAL.search(sentence)
        if m and free(start + m.start()):
            cuts.add(start + m.start())
            spans.append((start + m.start(), start + m.end(), "verb", 4))
        lead = re.match(r"\s*다만,?", sentence)
        if lead:
            take(start + lead.start(), start + lead.end(), "proviso", 8)
        start = end
    cuts.update(m.end() for m in _COMMA.finditer(text) if free(m.start()))
    inside = [(a, b) for a, b, _, p in spans if p >= 6]          # nothing is cut inside these
    points = sorted(c for c in cuts if not any(a < c < b for a, b in inside))
    pieces = []
    for a, b in zip(points, points[1:]):
        over = [(p, k) for x, y, k, p in spans if (x >= a and y <= b) or (x <= a and y >= b)]
        kind = max(over)[1] if over else "item" if item else "phrase"
        if not over and _FORMAL.match(text[a:b]):
            kind = "formal"
        pieces.append([a, b, kind])
    # tiny leftovers (a particle after a bracket, a lone noun) go with a neighbour, so the list does not balloon
    out: list[list] = []
    carry = None
    for a, b, kind in pieces:
        if carry is not None:
            a, carry = carry, None
        small = len(_HANGUL.findall(text[a:b]))
        if not small:                                      # spaces and punctuation
            if out:
                out[-1][1] = b
            else:
                carry = a
        elif kind in ("phrase", "item") and small <= 2:
            if out and out[-1][2] in ("phrase", "item", "limit", "number", "holder"):
                out[-1][1] = b
            else:
                carry = a
        else:
            out.append([a, b, kind])
    if carry is not None:
        if out:
            out[-1][1] = len(text)
        else:
            out.append([carry, len(text), "formal"])
    return [(a, b, k) for a, b, k in out]


def _slot_ends(text: str, slots: list[dict]) -> list[tuple[int, str]]:
    """(end of the clause in the unit's text, slot id), in order."""
    out, at = [], 0
    for s in slots:
        tail = (s.get("tail") or "").lstrip("…")
        found = text.find(tail, at) if tail else -1
        if found < 0:
            found = text.find(tail) if tail else -1
        end = found + len(tail) if found >= 0 else len(text)
        out.append((end, s["slot"]))
        at = max(at, end)
    return out


def cut(law: str, art: dict, slots: list[dict]) -> list[dict]:
    """The phrases of an article in the order of the text: {"n" (None for formal ones), "unit", "start", "end", "kind",
    "text", "slot" ("" for a lead whose slots are below it), "slots" (the slots it speaks of)}."""
    mine: dict[str, list[dict]] = {}
    for s in slots:
        mine.setdefault(s["unit"], []).append(s)
    out, n = [], 0
    for unit, text in _nodes(law, art):
        if not text.strip() or text.strip().startswith("삭제"):
            continue
        ends = _slot_ends(text, mine.get(unit) or [])
        up = unit
        while up not in mine and re.search(r"\.[PIS]\d+(?:_\d+)?$", up):
            up = up.rsplit(".", 1)[0]
        above = [mine[up][-1]["slot"]] if up in mine else []
        below = [s["slot"] for s in slots if s["unit"].startswith(unit + ".")]
        for a, b, kind in cut_unit(text, bool(ITEM_UNIT.search(unit))):
            if ends:
                slot = next((s for end, s in ends if a < end), ends[-1][1])
                of = [slot]
            elif above:
                slot, of = above[0], above
            else:
                slot, of = "", below
            number = None
            if kind != "formal":
                n += 1
                number = n
            out.append({"n": number, "unit": unit, "start": a, "end": b, "kind": kind, "text": text[a:b], "slot": slot,
                        "slots": of})
    return out


KIND_KO = {"proviso": "단서", "condition": "조건", "limit": "괄호", "holder": "주체", "verb": "서술어", "number": "수",
           "connective": "접속", "delegation": "위임", "item": "호목", "phrase": "말"}


def block(phrases: list[dict]) -> str:
    """The list shown under the article in the request."""
    lines = ["[말 조각] 코드가 원문을 순서대로 자른 것. map 에 번호마다 하나씩 답한다 (번호 (슬롯) 종류: 조각)."]
    for p in phrases:
        if p["n"] is not None:
            lines.append(f"{p['n']} ({p['slot'] or '-'}) {KIND_KO[p['kind']]}: {' '.join(p['text'].split())}")
    return "\n".join(lines)


# ── numbers ──────────────────────────────────────────────────────────────────────────────────────────
_SMALL = {"십": 10, "백": 100, "천": 1000}
_BIG = {"만": 10 ** 4, "억": 10 ** 8, "조": 10 ** 12}
_KNUM = re.compile(r"(?:\d[\d,]*(?:\.\d+)?|(?<![가-힣])[일이삼사오]?(?=[십백천]?[만억]))(?:\s*[십백천만억조](?:\s*\d*)?)*")
_FRACTION = re.compile(r"(\d[\d,]*)\s*분의\s*(\d[\d,]*(?:\.\d+)?)")


def _value(word: str) -> Fraction:
    total, part, digit = Fraction(0), Fraction(0), Fraction(0)
    for tok in re.findall(r"\d[\d,]*(?:\.\d+)?|[십백천만억조]", word):
        if tok in _SMALL:
            part += (digit or 1) * _SMALL[tok]
            digit = Fraction(0)
        elif tok in _BIG:
            total += ((part + digit) or 1) * _BIG[tok]
            part = digit = Fraction(0)
        else:
            digit = Fraction(tok.replace(",", ""))
    return total + part + digit


def numbers(text: str) -> set[Fraction]:
    """The amounts, counts and fractions a text states; "1천만" is 10000000, "100분의 3" is 3/100."""
    out = set()
    for den, num in _FRACTION.findall(text):
        d, x = Fraction(den.replace(",", "")), Fraction(num.replace(",", ""))
        if d:
            out.add(x / d)
    for word in _KNUM.findall(_FRACTION.sub(" ", text)):
        if re.search(r"\d", word):
            out.add(_value(word))
    return out


def _numbers_in(x) -> set[Fraction]:
    if isinstance(x, bool) or x is None:
        return set()
    if isinstance(x, (int, float)):
        return {Fraction(str(x))}
    if isinstance(x, str):
        got = numbers(x)
        if re.fullmatch(r"\s*\d+/\d+\s*", x):
            got.add(Fraction(x.strip()))
        return got
    if isinstance(x, list):
        out = set().union(*map(_numbers_in, x)) if x else set()
        if len(x) == 2 and all(isinstance(v, (int, float)) for v in x) and x[1]:
            out.add(Fraction(str(x[0])) / Fraction(str(x[1])))
        return out
    if isinstance(x, dict):
        return set().union(*(_numbers_in(v) for k, v in x.items() if k not in ("slot", "id", "src", "note", "gloss",
                                                                               "span"))) if x else set()
    return set()


# ── the places of an answer ──────────────────────────────────────────────────────────────────────────
FORMULAS = ("subject", "cond", "act", "exempt", "alt", "trigger", "who", "when", "to", "def")
FIELDS = FORMULAS + ("vars", "kind", "tgt", "obj", "tgt_class", "obj_class", "overrides", "effect", "penalties",
                     "aggravate", "imposer", "combine", "scope", "as", "levy", "vocab", "sort", "mandatory")
OPERATORS = "∧∨¬→↔∀∃"
_PLACE = re.compile(r"^\s*(N\d+[a-z]?)\.([a-z_]+)\s*(?::\s*(.*))?$", re.S)
_DOTS = re.compile("[ㆍ·ᆞ‧・･•∙⋅]")


def parse_place(value) -> tuple[str, str, str] | tuple[str, str] | None:
    """("-", reason), (slot, field, ref) or None when it is neither."""
    if not isinstance(value, str) or not value.strip():
        return None
    v = value.strip()
    if v.startswith("-"):
        return ("-", v[1:].lstrip(" :"))
    m = _PLACE.match(v)
    return (m.group(1), m.group(2), (m.group(3) or "").strip()) if m else None


def _squash(s: str) -> str:
    return _DOTS.sub("·", re.sub(r"\s+", "", s))


def field_values(ans: dict, req: dict, slot: str, field: str) -> list:
    """What the answer holds at a place of a slot: the field of its norm and of its sanctions or deemings."""
    entries = carried._entries(ans, req, slot)
    if not entries:
        return []
    if field == "vocab":
        unit = next(s["unit"] for s in req["slots"] if s["slot"] == slot)
        used = set(carried._NAME.findall(carried.formula_text(ans, req, slot)))
        return [v for v in ans.get("vocab") or [] if isinstance(v, dict)
                and (v.get("name") in used or str(v.get("src") or "").startswith(unit))]
    out = [e[field] for e in entries if e.get(field) not in (None, "", [], {})]
    if field == "def" and not out:
        unit = next(s["unit"] for s in req["slots"] if s["slot"] == slot)
        out = [v["def"] for v in ans.get("vocab") or [] if isinstance(v, dict) and v.get("def")
               and str(v.get("src") or "").startswith(unit)]
    return out


def _expanded(ans: dict, text: str) -> str:
    """A formula with the definitions of the names it uses."""
    vocab = {v["name"]: v for v in ans.get("vocab") or [] if isinstance(v, dict) and v.get("name")}
    todo, seen, more = set(carried._NAME.findall(text)), set(), []
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        d = str(vocab.get(n, {}).get("def") or "")
        more.append(d)
        todo |= set(carried._NAME.findall(d))
    return " ".join([text, *more])


def check_place(ans: dict, req: dict, phrase: dict, slot: str, field: str, ref: str) -> str:
    """"" when the named place is there and holds what code can compare, else what is wrong."""
    if slot not in {s["slot"] for s in req["slots"]}:
        return f"슬롯 {slot} 이 없다"
    if field not in FIELDS:
        return f"칸 {field} 이 없다"
    values = field_values(ans, req, slot, field)
    if not values:
        return f"{slot}.{field} 칸이 비어 있다"
    said = " ".join(v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for v in values)
    if field in FORMULAS:
        said = _expanded(ans, said)
    hay = _squash(said)
    if not ref:
        return "자리에 이름이 없다 (칸:이름)"
    if ref in OPERATORS:
        joined = " ".join(str(e.get("combine") or "") for e in carried._entries(ans, req, slot))
        ok = ref in hay
        if not ok and ref == "∨":                    # `alt` is an "or"; so is a choice of penalties
            ok = bool(field_values(ans, req, slot, "alt")) or "or" in joined or "may_both" in joined
        if not ok and field in ("penalties", "effect", "combine"):
            listed = [x for v in values if isinstance(v, list) for x in v]
            ok = (ref == "∧" and "both" in joined) or (field == "effect" and len(listed) > 1)
        if not ok:
            return f"{slot}.{field} 에 {ref} 가 없다"
    else:
        name = _squash(ref.split("(")[0]) or _squash(ref)
        if re.fullmatch(r"[a-z]\d?", name):
            found = bool(re.search(rf"(?<![A-Za-z]){name}(?![A-Za-z0-9])", said))
        else:
            found = name in hay
        if not found:
            return f"{slot}.{field} 에 {ref[:40]} 이(가) 없다"
    if phrase["kind"] == "connective" and ref not in ("∧", "∨"):
        return "접속 조각은 ∧ 또는 ∨ 로 답한다"
    if phrase["kind"] == "number":
        want = numbers(phrase["text"])
        have = _numbers_in(values) | numbers(said)
        if field == "effect":                       # a fraction as written in `value.num`
            have |= {x for v in values for e in (v if isinstance(v, list) else []) if isinstance(e, dict)
                     for x in _numbers_in((e.get("value") or {}).get("num"))}
        lost = [str(x) for x in sorted(want - have)]
        if lost:
            return f"수가 다르다: 원문의 {', '.join(lost)} 이(가) {slot}.{field} 에 없다"
    return ""


def expected_operator(text: str) -> str:
    """The operator a connective's own word points to, "" when it does not say."""
    t = text.strip().rstrip(",")
    if re.search(r"(또는|혹은|거나|이나)$", t):
        return "∨"
    if re.search(r"(및|와|과)$", t):
        return "∧"
    return ""


def check(ans: dict, req: dict) -> dict:
    """{"state": {n: "carried"|"open"}, "problems": {n: why} (asked again once), "flags": {n: [..]} (said, never
    rejected), "reasons": {n: reason of a "-" answer}}."""
    got = ans.get("phrase_map") if isinstance(ans.get("phrase_map"), dict) else {}
    state, problems, flags, reasons, claimed = {}, {}, {}, {}, {}
    for p in req.get("phrases") or []:
        if p["n"] is None:
            continue
        n = str(p["n"])
        at = parse_place(got.get(n))
        if at is None:
            state[n], problems[n] = "open", "답이 없다" if n not in got else "꼴이 틀렸다"
            continue
        if at[0] == "-":
            state[n], reasons[n] = "open", at[1]
            continue
        why = check_place(ans, req, p, *at)
        if why:
            state[n], problems[n] = "open", why
            continue
        state[n] = "carried"
        slot, field, ref = at
        if p["kind"] == "connective":
            want = expected_operator(p["text"])
            if want and want != ref:
                flags.setdefault(n, []).append("connective_differs")
                problems[n] = f"원문은 {want} 쪽 말인데 {ref} 로 답했다. 맞으면 그대로 다시 답한다"
        elif ref not in OPERATORS and field in FORMULAS and not re.fullmatch(r"[a-z]\d?", ref):
            claimed.setdefault((slot, field, _squash(ref.split("(")[0])), []).append(n)
    for ns in claimed.values():
        if len(ns) > 1:
            for n in ns:
                flags.setdefault(n, []).append("same_place")
    return {"state": state, "problems": problems, "flags": flags, "reasons": reasons}


# ── what is not carried ──────────────────────────────────────────────────────────────────────────────
def _type(p: dict) -> str:
    if p["kind"] == "delegation":
        return "manner"
    if p["kind"] == "limit":
        hit = set(_LIMIT_WORD.findall(p["text"]))
        if len(hit) == 1:
            return {"한정": "limit", "제외": "exclusion", "포함": "inclusion"}[next(iter(hit))]
        return "limit"
    return "other"


def open_quotes(phrases: list[dict], state: dict) -> list[dict]:
    """The open phrases as quotes; open phrases that follow each other in a unit (only punctuation or a connective
    between) are one quote."""
    runs: list[list[dict]] = []
    last = None
    for p in phrases:
        if p["n"] is None:
            continue
        if state.get(str(p["n"])) == "open":
            if last is not None and runs and runs[-1][-1] is last and last["unit"] == p["unit"] and last["slot"] == p["slot"]:
                runs[-1].append(p)
            else:
                runs.append([p])
        last = p
    out = []
    for run in runs:
        if all(p["kind"] == "connective" for p in run):
            continue
        kinds = {_type(p) for p in run}
        out.append({"type": kinds.pop() if len(kinds) == 1 else "other", "quote": " ".join("".join(
            p["text"] for p in run).split()).strip(" ,"), "slots": run[0]["slots"], "n": [p["n"] for p in run]})
    return out


def attach(ans: dict, req: dict) -> dict:
    """Check the map and set the open qualifiers on the entries of the slots. Safe to repeat. Returns the check."""
    carried.strip(ans)
    got = check(ans, req)
    lost = 0
    for q in open_quotes(req.get("phrases") or [], got["state"]):
        entry = {"type": q["type"], "quote": q["quote"], "formalised": False, "state": "open"}
        found = False
        for slot in q["slots"]:
            for e in carried._entries(ans, req, slot):
                found = True
                have = e.setdefault("qualifiers", [])
                if entry not in have:
                    have.append(entry)
        lost += not found
    got["open_without_entry"] = lost
    return got


def take_map(ans: dict) -> None:
    """Move the model's `map` to `phrase_map` (what code reads); anything else under these names is dropped."""
    raw = ans.pop("map", None)
    had = ans.pop("phrase_map", None)
    ans.pop("phrase_check", None)
    got = raw if isinstance(raw, dict) else had if isinstance(had, dict) else {}
    ans["phrase_map"] = {str(k).strip(): v for k, v in got.items() if isinstance(v, str)}


# ── the second requests ──────────────────────────────────────────────────────────────────────────────
def _line(p: dict, value) -> str:
    return f"{p['n']} ({p['slot'] or '-'}) {KIND_KO[p['kind']]}: {' '.join(p['text'].split())} → {value or '(답 없음)'}"


def reask_message(first_user: str, instructions: str, first: dict, req: dict) -> str | None:
    """The targeted second request: only the phrases whose entry is missing or does not pass. None when there is none."""
    got, mine = check(first, req), first.get("phrase_map") or {}
    if not got["problems"]:
        return None
    lines = [f"{_line(p, mine.get(str(p['n'])))}  [{got['problems'][str(p['n'])]}]"
             for p in req["phrases"] if p["n"] is not None and str(p["n"]) in got["problems"]]
    shown = second_ask._shown(first)
    return (f"{first_user}\n\n{instructions.rstrip()}\n\n[다시 답할 조각]\n" + "\n".join(lines) +
            f"\n\n[첫 답]\n{json.dumps(shown, ensure_ascii=False)}")


def recheck_message(first_user: str, instructions: str, first: dict, req: dict) -> str:
    """Phrase by phrase: does the named place say what the phrase says."""
    got, mine = check(first, req), first.get("phrase_map") or {}
    lines = []
    for p in req["phrases"]:
        if p["n"] is not None:
            n = str(p["n"])
            mark = "  [같은 자리를 다른 조각도 가리킨다]" if "same_place" in got["flags"].get(n, []) else ""
            lines.append(_line(p, mine.get(n)) + mark)
    places = carried.places(first, req)
    look = f"\n\n{second_ask.PLACES}\n" + "\n".join(f"- {x}" for x in places) if places else ""
    return (f"{first_user}\n\n{instructions.rstrip()}{look}\n\n[조각과 첫 답의 자리]\n" + "\n".join(lines) +
            f"\n\n[첫 답]\n{json.dumps(second_ask._shown(first), ensure_ascii=False)}")


def _slot_of(value, p: dict) -> set[str]:
    at = parse_place(value)
    out = set(p["slots"])
    if at and at[0] != "-":
        out.add(at[0])
    return out


def judge(validate, raw: dict, req: dict, repeat: bool, stage: str) -> tuple[list[str], dict]:
    """`second_ask.judge` for sym/p11. stage "reask": only the asked phrases' entries, and the slots their new places
    name, may change. stage "recheck": the slots of findings with a verbatim quote, and the entries of the phrases of
    those slots."""
    first = req["first"]
    new = raw.get("map") if isinstance(raw.get("map"), dict) else {}
    new = {str(k).strip(): v for k, v in new.items() if isinstance(v, str)}
    rest = {k: v for k, v in raw.items() if k not in ("findings", "map", "phrase_map", "phrase_check")}
    shape = second_ask.PT.shape_problems(rest)
    if shape:
        return ["wrong type: " + e for e in shape[:12]], {"raw": raw}
    by = {str(p["n"]): p for p in req["phrases"] if p["n"] is not None}
    types: dict[str, set[str]] = {}
    findings, bad = [], []
    if stage == "reask":
        asked = set(check(first, req)["problems"])
        flagged = set()
        for n in asked:
            at = parse_place(new.get(n))
            if at and at[0] != "-":
                flagged.add(at[0])
        usable = {n for n in asked if n in new}
    else:
        findings, bad = second_ask.read_findings(raw, req)
        if bad and not repeat:
            return bad, {"raw": raw}
        for f in findings:
            types.setdefault(f["slot"], set()).add(f["type"])
        flagged = set(types)
        usable = {n for n in new if n in by and _slot_of(new[n], by[n]) & flagged}
    guarded: list[dict] = []
    merged, changed, ignored = second_ask.merge(first, rest, req, flagged, types, guarded)
    mine = dict(first.get("phrase_map") or {})
    moved = sorted((n for n in usable if mine.get(n) != new[n]), key=int)
    mine.update({n: new[n] for n in moved})
    merged["phrase_map"] = mine
    ignored += [f"map {n}" for n in sorted(new) if n not in usable and new[n] != (first.get("phrase_map") or {}).get(n)]
    errors = validate(merged) if changed or moved else []
    out = {"raw": raw, "findings": findings, "dropped": bad, "ignored_changes": ignored, "moved": moved}
    if guarded:
        out["guarded"] = guarded
    if not errors:
        out.update(answer=merged, changed=changed)
    return errors, out
