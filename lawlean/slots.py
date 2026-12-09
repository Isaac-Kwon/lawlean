"""Deterministic norm segmentation ("slots") for the ir task.

The model used to decide by itself how many norms an article holds (1 vs 5 vs 10 obligations), which made
run-to-run agreement low. The code now splits every article into slots by sentence and the model fills
exactly one norm per slot, in order.

Rules (applied to every unit: article body, 항, 호, 목):
  1. A unit whose first sentence does not end in a predicate ("…다.") is a condition/list item, not a slot
     (e.g. "1. 정보주체의 동의를 받은 경우"). Later sentences in it ("이 경우 …에 한한다") belong to that item.
  2. Otherwise every sentence ending in "…다." is a slot, except
     - "다만, …" sentences: the exception of the previous slot (marked on it), never a slot of their own;
     - "이 경우 … 본다/읽는다" right after a 준용 slot: the substitution of that slot;
     - list headers "… 다음과 같다." / "… 다음 각 호와 같다.": the items below carry the content;
     - "삭제" units.
  3. Sanction lists ("다음 각 호의 어느 하나에 해당하는 자는/에게는 … 처한다/부과한다"): one slot per 호,
     because each 호 names a different violated duty.
  4. One sentence with several verbs ("수집할 수 있으며 … 이용할 수 있다") is still one slot.

[한국어]
ir 작업의 규범 분할을 코드가 결정한다. 문장 하나(…다.) = 슬롯 하나, 단서·준용 치환·목록 머리말·삭제는 슬롯 아님,
조건으로 나열된 호·목은 슬롯 아님, 벌칙·과태료의 "다음 각 호의 어느 하나에 해당하는 자" 는 호마다 슬롯.
모델은 슬롯마다 규범을 정확히 하나 채운다.
"""
from __future__ import annotations

import re
from typing import Any

from .ids import make_uid

_SPLIT = re.compile(r"(?<=[^\d\s]\.)\s+(?=[^\d\s])")  # sentence end: "…다. 다만" / "…정보. 이 경우" (not dates "2023. 3.")
_PRED_END = re.compile(r"다\.?\s*$")
_HEADER = re.compile(r"다음(과| 각 호와) 같다\.?\s*$")
_SANCTION_LIST = re.compile(r"다음 각 호의 어느 하나에 해당하는 자(는|에게는|에 대하여는)")
_HINTS = [
    ("sanction", re.compile(r"(처한다|부과한다|과한다|몰수한다|추징한다)\.?\s*$")),
    ("mutatis", re.compile(r"준용한다\.?\s*$")),
    ("presumption", re.compile(r"추정한다\.?\s*$")),
    ("deeming", re.compile(r"본다\.?\s*$")),
    ("definition", re.compile(r"말한다\.?\s*$")),
    ("prohibition", re.compile(r"(아니\s?된다|안\s?된다|할 수 없다|못한다)\.?\s*$")),
    ("obligation", re.compile(r"(야|어야|여야)\s*한다\.?\s*$")),  # 하여야/빼야/포함되어야/받아야 한다
    ("right", re.compile(r"권리를 가진다\.?\s*$")),
    ("permission|power", re.compile(r"수 있다\.?\s*$")),
    ("delegation", re.compile(r"(령|규칙|조례|고시)으?로 정한다\.?\s*$")),
    ("constitutive", re.compile(r"(둔다|설립한다|된다|잃는다|아니한다|부담한다|으로 한다|로 한다|대행한다|제척된다)\.?\s*$")),
    ("power", re.compile(r"(수행한다|대표한다|총괄한다|처리한다|관장한다|심의한다|의결한다)\.?\s*$")),
    ("obligation", re.compile(r"(수립한다|공개한다|각하한다|배상한다|징수한다|통지한다|지급한다)\.?\s*$")),
]


def sentences(text: str) -> list[str]:
    """Split at sentence ends, but never inside parentheses or 「」/“”:
    "정보주체(… 법정대리인을 포함한다. 이하 이 조에서 같다)는 …" stays one sentence."""
    text = text or ""
    out, cur, depth, last = [], 0, 0, 0
    opens, closes = "(「“", ")」”"
    for m in _SPLIT.finditer(text):
        for ch in text[last:m.start()]:
            if ch in opens:
                depth += 1
            elif ch in closes:
                depth = max(0, depth - 1)
        last = m.start()
        if depth == 0:
            out.append(text[cur:m.start()].strip())
            cur = m.end()
    out.append(text[cur:].strip())
    return [s for s in out if s]


def hint(sentence: str) -> str:
    for k, rx in _HINTS:
        if rx.search(sentence):
            return k
    return "declaration"


def _walk(node: dict, parts: list):
    p = parts + [(node["kind"], node["num"], node["branch"])]
    yield node, p
    for c in node.get("children") or []:
        yield from _walk(c, p)


def article_slots(lid: str, art: dict) -> list[dict[str, Any]]:
    """[{slot: "N1", unit: uid, hint, tail (last ~30 chars of the sentence), proviso: bool, subst: bool}]"""
    out: list[dict[str, Any]] = []
    per_child_of: set[int] = set()  # id() of units whose children are sanction slots

    for node, parts in _walk(art, []):
        uid = make_uid(lid, parts)
        text = (node.get("text") or "").strip()
        if not text or text.startswith("삭제"):
            continue
        ss = sentences(text)
        parent_listed = any(id(a) in per_child_of for a in _ancestors(art, node))
        if parent_listed and node["kind"] == "item":
            out.append({"unit": uid, "hint": "sanction", "tail": text[-30:]})
            continue
        if not ss or not _PRED_END.search(ss[0]):
            continue  # condition/list item
        prev_mutatis = False
        for s in ss:
            if s.startswith("다만"):
                if out and out[-1]["unit"].startswith(uid.rsplit(".", 0)[0]):
                    out[-1]["proviso"] = True
                continue
            if s.startswith("이 경우") and prev_mutatis and re.search(r"(본다|읽는다)\.?\s*$", s):
                out[-1]["subst"] = True
                continue
            if _HEADER.search(s):
                continue
            if not _PRED_END.search(s):
                continue
            h = hint(s)
            if h == "sanction" and _SANCTION_LIST.search(s) and node.get("children"):
                per_child_of.add(id(node))
                continue
            out.append({"unit": uid, "hint": h, "tail": s[-30:]})
            prev_mutatis = h == "mutatis"
    for i, s in enumerate(out, 1):
        s["slot"] = f"N{i}"
    return out


def _ancestors(root: dict, target: dict) -> list[dict]:
    path: list[dict] = []

    def go(n: dict) -> bool:
        if n is target:
            return True
        path.append(n)
        for c in n.get("children") or []:
            if go(c):
                return True
        path.pop()
        return False

    go(root)
    return path


def render(slots: list[dict]) -> str:
    if not slots:
        return "[규범 슬롯] 없음 → norms 는 빈 배열 (정의·목록만 있는 조문이면 defs 등만 채운다)"
    lines = ["[규범 슬롯] 코드가 문장 단위로 나눈 것. norms 는 슬롯마다 정확히 하나, 이 순서로 (slot 값 = N번호)."]
    for s in slots:
        extra = (" +단서→exc" if s.get("proviso") else "") + (" +치환→issues" if s.get("subst") else "")
        lines.append(f"  {s['slot']} {s['unit']} ({s['hint']}){extra} …{s['tail']}")
    return "\n".join(lines)
