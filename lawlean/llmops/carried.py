# SPDX-License-Identifier: Apache-2.0
"""sym/p10: parts of an article's text that an answer's formula does not carry, found by comparing strings.

Two uses, neither a judgement of meaning:

- **qualifiers**: a parenthetical limit or extension, or "…정하는 바에 따라", that the formula does not carry is attached
  to its slot as `{"type", "quote", "formalised": false}`. It is a quotation beside the formula, never a condition of it:
  whatever uses the slot has to treat the slot as openly incomplete.
- **places**: things for the recheck request to look at (a number, a recurrence, list items, a variable used once).
  A place may be wrong; the request says so.

Review candidates."""
from __future__ import annotations

import re

COLLECTIONS = ("norms", "sanctions", "deemings")
TYPES = ("limit", "exclusion", "inclusion", "manner")

_STOP = frozenset("경우 때에는 때에 다음 각 호의 하나에 해당하는 해당 그 이 및 또는 등 따라 따른 위하여 관한 대한 대하여 하여야 "
                  "한다 있다 수 것으로 본다 하는 되는 된 받은 있는 경우에는 제 항 조 법 이하 규정".split())
_REF = re.compile(r"「[^」]*」|제\d+[조항호장절편](?:의\d+)?|[가-하]목")
_LIMIT_WORD = re.compile(r"한정|제외|포함")
_NAMING = re.compile(r"(?:이하|이라)[^.]*?(?:라|이라)\s*(?:한다|하며)|이하[^.]*같다")
_MANNER = re.compile(r"[가-힣「」ㆍ·]+(?:으로|로|이|가|에서|에)\s*정(?:하여\s*고시)?하는\s*(?:바|절차|방법)(?:\s*및\s*\S+)?에\s*따라")
_EXCLUDES = re.compile(r"¬|제외|외의|아닌|없")
_CARRIES_MANNER = re.compile(r"정하는바|정한바|바에따|절차|방법")
_UNIT = r"\b[LROJ]\w*\.A\d+(?:_\d+)?(?:\.[PIS]\d+(?:_\d+)?)*"


def words(s: str) -> list[str]:
    return [w for w in re.findall(r"[가-힣]{2,}", _REF.sub(" ", s)) if w not in _STOP]


def _in(word: str, hay: str) -> bool:
    return word[:2] in hay


# ── the text of each slot ────────────────────────────────────────────────────────────────────────────
def units_of(user: str) -> list[tuple[str, str]]:
    """[(unit id, its own text)] of the article section of a request, in order."""
    if "### 조문\n" not in user:
        return []
    body = user.split("### 조문\n", 1)[1]
    for end in ("\n[정의어]", "\n[참조]", "\n[규범 슬롯]", "\n[범위]", "\n### "):
        body = body.split(end, 1)[0]
    out: list[list[str]] = []
    for line in body.split("\n"):
        m = re.match(rf"\s+({_UNIT})(?:\s+(.*))?$", line)
        if m:
            out.append([m.group(1), m.group(2) or ""])
        elif out and line.strip():
            out[-1][1] += " " + line.strip()
    return [(u, t) for u, t in out]


def _parent(unit: str) -> str:
    return unit.rsplit(".", 1)[0] if re.search(r"\.[PIS]\d+(?:_\d+)?$", unit) else ""


def segments(req: dict) -> dict[str, list[str]]:
    """slot -> the stretches of text it answers for: its own clause, and the text of units below its unit that have no
    slot of their own (the items of a list go with the last slot of the lead)."""
    units = units_of(req.get("user") or "")
    text = dict(units)
    mine: dict[str, list[dict]] = {}
    for s in req["slots"]:
        mine.setdefault(s["unit"], []).append(s)
    out: dict[str, list[str]] = {s["slot"]: [] for s in req["slots"]}
    for unit, slots in mine.items():
        t, at = text.get(unit, ""), 0
        for s in slots:
            tail = (s.get("tail") or "").lstrip("…")
            found = t.find(tail, at) if tail else -1
            if found < 0:
                found = t.find(tail) if tail else -1
            if found < 0:                                # not placeable: the whole unit
                out[s["slot"]].append(t)
                continue
            end = found + len(tail)
            out[s["slot"]].append(t[min(at, found):end])
            at = max(at, end)
        if at and t[at:].strip(" ."):                    # what follows the last clause goes with it
            out[slots[-1]["slot"]].append(t[at:])
    for unit, t in units:
        if unit in mine:
            continue
        up = _parent(unit)
        while up and up not in mine:
            up = _parent(up)
        if up:
            out[mine[up][-1]["slot"]].append(t)
    return out


def parentheticals(text: str) -> list[str]:
    """The outermost parentheses, whole."""
    out, depth, start = [], 0, 0
    for i, c in enumerate(text):
        if c == "(":
            if not depth:
                start = i
            depth += 1
        elif c == ")" and depth:
            depth -= 1
            if not depth:
                out.append(text[start:i + 1])
    return out


def candidates(req: dict) -> dict[str, list[dict]]:
    """slot -> the qualifiers its text has, whether or not an answer carries them."""
    out: dict[str, list[dict]] = {}
    for slot, parts in segments(req).items():
        got: list[dict] = []
        for part in parts:
            for p in parentheticals(part):
                said = [x for x in re.split(r"(?<=[.])\s+", p[1:-1]) if _LIMIT_WORD.search(x) and not _NAMING.search(x)]
                if said:
                    hit = {w for x in said for w in _LIMIT_WORD.findall(x)}
                    kind = {"한정": "limit", "제외": "exclusion", "포함": "inclusion"}[next(iter(hit))] if len(hit) == 1 else "limit"
                    got.append({"type": kind, "quote": p})
            got += [{"type": "manner", "quote": m.group(0)} for m in _MANNER.finditer(part)]
        if got:
            out[slot] = [x for i, x in enumerate(got) if x not in got[:i]]
    return out


# ── what an answer carries ───────────────────────────────────────────────────────────────────────────
_SOFT = ("note", "gloss", "span", "slot", "id", "src", "qualifiers", "effect_none", "trigger_note")
_NAME = re.compile(r"([^\s()∀∃¬∧∨→↔.,=≠{}\[\]@⊤⊥]+)\(")


def _strings(x) -> list[str]:
    if isinstance(x, dict):
        return [s for k, v in x.items() if k not in _SOFT for s in _strings(v)]
    if isinstance(x, list):
        return [s for v in x for s in _strings(v)]
    return [str(x)] if x is not None else []


def _covers(src: str, unit: str, law: str) -> bool:
    if ".A" not in src and not src.startswith("A"):
        return False
    src = src if src.startswith(law + ".") else f"{law}.{src}"
    return src == unit or src.startswith(unit + ".") or unit.startswith(src + ".")


def _entries(ans: dict, req: dict, slot: str) -> list[dict]:
    """The norm of the slot and, when the slot is skipped as a sanction or a deeming, the entries of its unit."""
    norm = next((n for n in ans.get("norms") or [] if isinstance(n, dict) and n.get("slot") == slot), None)
    if norm is None:
        return []
    out = [norm]
    coll = {"sanction": "sanctions", "deeming": "deemings"}.get(norm.get("skip"))
    if coll:
        unit = next(s["unit"] for s in req["slots"] if s["slot"] == slot)
        law = req.get("law") or unit.split(".")[0]
        out += [e for e in ans.get(coll) or [] if isinstance(e, dict)
                and any(isinstance(v, str) and _covers(v, unit, law) for v in (e.get("src"), e.get("id")))]
    return out


def formula_text(ans: dict, req: dict, slot: str) -> str:
    """Every formula and predicate name the slot's entries use, definitions followed; glosses and notes are not part."""
    entries = _entries(ans, req, slot)
    vocab = {v["name"]: v for v in ans.get("vocab") or [] if isinstance(v, dict) and v.get("name")}
    said = " ".join(_strings(entries))
    todo = set(_NAME.findall(said))
    norm = entries[0] if entries else {}
    if norm.get("skip"):                                 # a definition's formula is in the vocabulary
        unit = next(s["unit"] for s in req["slots"] if s["slot"] == slot)
        todo |= {n for n, v in vocab.items() if str(v.get("src") or "").startswith(unit)}
    seen: set[str] = set()
    while todo:
        n = todo.pop()
        if n in seen:
            continue
        seen.add(n)
        todo |= set(_NAME.findall(str(vocab.get(n, {}).get("def") or "")))
    return " ".join([said, *sorted(seen), *(str(vocab.get(n, {}).get("def") or "") for n in sorted(seen))]).replace(" ", "")


def carried(q: dict, formula: str) -> bool:
    """Whether the formula seems to say what is quoted. Deliberately strict: in doubt the quote is attached."""
    if q["type"] == "manner":
        return bool(_CARRIES_MANNER.search(formula))
    said = [w for w in words(q["quote"]) if not _LIMIT_WORD.match(w) and not w.startswith("해당")]
    if not said or sum(_in(w, formula) for w in said) / len(said) < 0.6:
        return False
    return q["type"] != "exclusion" or bool(_EXCLUDES.search(formula))


def strip(ans: dict) -> None:
    """Qualifiers are set by code only."""
    for coll in COLLECTIONS:
        for e in ans.get(coll) or []:
            if isinstance(e, dict):
                e.pop("qualifiers", None)


def attach(ans: dict, req: dict) -> int:
    """Set `qualifiers` on the entries of every slot whose text has one the formula does not carry. Safe to repeat."""
    strip(ans)
    n = 0
    for slot, found in candidates(req).items():
        entries = _entries(ans, req, slot)
        if not entries:
            continue
        formula = formula_text(ans, req, slot)
        left = [dict(q, formalised=False) for q in found if not carried(q, formula)]
        for e in entries if left else []:
            have = e.setdefault("qualifiers", [])
            have += [q for q in left if q not in have]
        n += len(left)
    return n


# ── places to look at ────────────────────────────────────────────────────────────────────────────────
_NUMBER = re.compile(r"(\d+)\s*(?:년|개월|월|일|명|인|분의|퍼센트|배|원|만원|억원|회|차|시간|주|미터|제곱)")
_RECURS = re.compile(r"매년|마다|매월|매 ?분기")


def places(ans: dict, req: dict) -> list[str]:
    """Lines for the recheck request. Sanction slots are left out (code reads their penalties itself)."""
    out = []
    segs = segments(req)
    text = dict(units_of(req.get("user") or ""))
    for s in req["slots"]:
        slot = s["slot"]
        norm = next((n for n in ans.get("norms") or [] if isinstance(n, dict) and n.get("slot") == slot), None)
        if norm is None or s.get("hint") == "sanction" or norm.get("skip") == "sanction":
            continue
        formula = formula_text(ans, req, slot)
        said = _REF.sub(" ", " ".join(segs[slot]))
        for num in dict.fromkeys(x for x in _NUMBER.findall(said) if x not in formula):
            out.append(f"{slot}: 원문의 수 {num} 이(가) 식에 보이지 않는다")
        if _RECURS.search(said) and not re.search(r"매년|마다|매월|주기|분기|정기", formula):
            out.append(f"{slot}: 원문의 되풀이 말(매년·…마다)이 식에 보이지 않는다")
        items = [t for u, t in text.items() if _parent(u) == s["unit"]]
        if items and re.search(r"각 [호목]", said):
            half = sum(sum(_in(w, formula) for w in words(t)) / max(1, len(words(t))) >= 0.5 for t in items)
            if half < len(items):
                out.append(f"{slot}: 각 호(목) {len(items)}개 가운데 {len(items) - half}개는 그 말이 식에 거의 보이지 않는다")
        body = " ".join(str(norm.get(f) or "") for f in ("subject", "cond", "act", "exempt"))
        args = [a.strip() for m in re.findall(r"\(([^()]*)\)", body) for a in m.split(",")]
        once = sorted(a for a in set(args) if re.fullmatch(r"[a-z]\d?", a) and args.count(a) == 1)
        if once:
            out.append(f"{slot}: 변수 {', '.join(once)} 이(가) 식에 한 번만 나온다")
    return out
