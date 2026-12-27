# SPDX-License-Identifier: Apache-2.0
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
  4. Coordinated predicates in one sentence are separate slots (user review 2026-12-09):
     "대표하고, … 주재하며, … 총괄한다" → 3 slots sharing subject/conditions ("-고," needs a comma;
     "-며" and "수 있으며" split without one; not inside brackets; "이며" is not a split point).
  5. "다음 각 호의 사항/사무/업무/조치/내용/행위 …" (not "어느 하나에 해당하는"): one slot per 호.

[한국어]
ir 작업의 규범 분할을 코드가 결정한다. 문장 하나(…다.) = 슬롯 하나, 단서·준용 치환·목록 머리말·삭제는 슬롯 아님,
조건으로 나열된 호·목은 슬롯 아님, 병렬 서술어(-하고, / -하며)는 슬롯을 나눔, "다음 각 호의 사항·사무…" 는 호마다 슬롯, 벌칙·과태료의 "다음 각 호의 어느 하나에 해당하는 자" 는 호마다 슬롯.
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
    ("prohibition", re.compile(r"(아니\s?된다|안\s?된다)\.?\s*$")),
    # "수 없다 / 못한다" says only how the sentence ends: it may be a prohibition, no power, no right or no status
    ("cannot", re.compile(r"(수\s?없다|못한다)\.?\s*$")),
    ("obligation", re.compile(r"(야|어야|여야)\s*한다\.?\s*$")),  # 하여야/빼야/포함되어야/받아야 한다
    ("right", re.compile(r"권리를 가진다\.?\s*$")),
    ("permission|power", re.compile(r"수 있다\.?\s*$")),
    ("delegation", re.compile(r"(령|규칙|조례|고시)으?로 정한다\.?\s*$")),
    ("constitutive", re.compile(r"(둔다|설립한다|된다|잃는다|아니한다|부담한다|으로 한다|로 한다|대행한다|제척된다)\.?\s*$")),
    ("power", re.compile(r"(수행한다|대표한다|총괄한다|주재한다|처리한다|관장한다|심의한다|의결한다)\.?\s*$")),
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


# Coordinated predicates inside one sentence ("대표하고, … 주재하며, … 총괄한다") are separate norms
# (user review 2026-12-09). Split after a verb ending "-고," / "-며," (comma required for -고), and after
# "수 있으며" without a comma. Not inside brackets. "이며" (noun copula) is not a split point.
# 병렬 서술어는 규범을 나눈다.
_CLAUSE = re.compile(r"(?:(?<!이)며|(?<=[하되있없않니한])고)(?=,\s)|(?<=수 있으)며(?=\s)")
_ITEM_NOUNS = ("사항", "사무", "업무", "조치", "내용", "행위", "서류", "정보", "기능", "직무", "권한", "의무", "기준")
_ITEM_LIST = re.compile(r"다음 각 (?:호|목)(?:의|에 규정된|에 해당하는)\s*(?:[가-힣]{1,6}\s)?(?P<noun>(?:"
                        + "|".join(_ITEM_NOUNS) + r")[가-힣]*)")
# "-하고 " without a comma splits only when the rest is a plain clause (own object, no 경우/때 clause):
# "업무를 총괄하고 심의회를 대표한다" splits, "동의를 받고 제공하는 경우에는 …" does not.
_HAGO = re.compile(r"(?<=[가-힣]{2})하고(?=\s)")
_PURPOSE = re.compile(r"목적으로 한다\.?\s*$")


def _to_final(clause: str) -> str:
    """Rewrite a connective ending into a sentence ending so the hint regexes apply: 대행하고 → 대행한다."""
    c = clause.rstrip(" ,")
    for a, b in (("수 있으며", "수 있다"), ("있으며", "있다"), ("있고", "있다"), ("아니하며", "아니한다"),
                 ("아니하고", "아니한다"), ("없으며", "없다"), ("하며", "한다"), ("하고", "한다"), ("되며", "된다"), ("되고", "된다")):
        if c.endswith(a):
            return c[: -len(a)] + b + "."
    if c.endswith(("며", "고")):
        return c[:-1] + "다."
    return c


# Split points of `split=True` only: a modal connective without a comma ("부과할 수 있고 구인할 수 있다"). The unsplit
# segmentation, which stored answers and labels refer to by slot id, does not change.
_MODAL_JOIN = re.compile(r"(?:(?<=수 있)고|(?<=수 없)고|(?<=수 없으)며|(?<=야 하)(?:고|며)|(?<=아니 되)(?:고|며))(?=\s)")
# the next predicate is a modifier ("… 수 있고 … 수 있는 시설")
_ADNOMINAL = re.compile(r"수\s?(있|없)는|(야|아니) (하는|되는)")
_MODAL_FINAL = re.compile(r"(수\s?(있다|없다)|(야|여야)\s*한다|(아니|안)\s?(된다|한다)|못한다)\.?\s*$")


def is_added(slot: str) -> bool:
    """Whether a slot id was added by `split` ("N3b"); "N3" is a slot the unsplit segmentation has too."""
    return slot[-1:].isalpha()


def split_for(ids) -> bool:
    """The `split` to read a stored answer with, from the slot ids it uses."""
    return any(is_added(str(i)) for i in ids if i)


# prompt versions whose requests had the penalty-proviso slots and the recovery hint (article_slots(provisos=True))
PROVISO_VERSIONS = ("sym/p7", "sym/p8", "sym/p9", "sym/p10", "sym/p11")
# sym/p9 (`provisos=2`): a "다만" sentence that states a duty or a bar of its own gets a slot too ("may" made "must" for
# some items among them)
OWN_PROVISO_VERSIONS = ("sym/p9", "sym/p10", "sym/p11")
_OWN_PROVISO = ("obligation", "prohibition", "cannot")
# a duty or bar before the last predicate of a proviso ("...하여야 하며, ...아니한다")
_OWN_MID = ((r"야\s*하(?:며|고|되)", "obligation"), (r"아니\s*되(?:며|고)", "prohibition"), (r"수\s?없(?:으며|고)", "cannot"))


def own_hint(s: str) -> str | None:
    """The kind of the duty or bar a proviso states itself, None for an exception."""
    h = hint(s)
    if h in _OWN_PROVISO:
        return h
    if re.search(r"제외한다\.?\s*$", s):              # "...할 수 없고 ... 것은 제외한다" describes what is left out
        return None
    bare = re.sub(r"\([^()]*(?:\([^()]*\))?[^()]*\)|\[[^\]]*\]", "", s)
    return next((k for rx, k in _OWN_MID if re.search(rx, bare)), None)


def proviso_level(version: str | None) -> int:
    """The `provisos` argument of a prompt version: 0 none, 1 penalty provisos, 2 also provisos with their own duty."""
    return 2 if version in OWN_PROVISO_VERSIONS else 1 if version in PROVISO_VERSIONS else 0
# What code sets on an answer after it is received (`irbatch.replay`): 병과, a list lead's end date, multiples. A stored
# sym/p7 or later answer says which replay it has had; one without is not the answer consumers may read.
REPLAY = "replay/1"


class NotReplayed(ValueError):
    """A stored answer the code replay has not been applied to."""


def segmentation(answer: dict | None) -> dict:
    """The `article_slots` arguments a stored answer was made with. A sym/p7 answer says so itself (`prompt_version`, set
    when it is collected): its slot ids alone do not, as a proviso slot shifts the letters after it and the recovery
    hint changes no id. Earlier answers are told apart by their ids (`split_for`)."""
    answer = answer if isinstance(answer, dict) else {}
    if answer.get("prompt_version") in PROVISO_VERSIONS:
        if answer.get("replay") != REPLAY:
            raise NotReplayed(f"a {answer['prompt_version']} answer without {REPLAY}: apply lawlean.llmops.irbatch.replay "
                              "with its request (irbatch.Run.answers does) before reading it")
        return {"split": True, "provisos": proviso_level(answer["prompt_version"])}
    norms = answer.get("norms")
    return {"split": split_for(n.get("slot") for n in norms if isinstance(n, dict)) if isinstance(norms, list) else False}


def modal_parts(clause: str) -> list[str]:
    """A clause cut at modal connectives without a comma, outside brackets; [clause] when there is none."""
    out, cur, depth, last = [], 0, 0, 0
    for m in _MODAL_JOIN.finditer(clause):
        for ch in clause[last:m.end()]:
            if ch in "(「“":
                depth += 1
            elif ch in ")」”":
                depth = max(0, depth - 1)
        last = m.end()
        rest = clause[m.end():]
        if depth == 0 and _MODAL_FINAL.search(rest) and not _ADNOMINAL.search(rest):
            out.append(clause[cur:m.end()].strip())
            cur = m.end()
    out.append(clause[cur:].strip())
    return [c for c in out if c]


def clauses(sentence: str) -> list[str]:
    """Split one sentence into coordinated predicate clauses (outside brackets)."""
    out, cur, depth, last = [], 0, 0, 0
    pts = list(_CLAUSE.finditer(sentence))
    for m in _HAGO.finditer(sentence):
        rest = sentence[m.end():]
        left = sentence[:m.start()]
        if rest.lstrip().startswith(("있", "없")) or re.search(r"(으로써|도록|함으로|하여서|하게 하)", rest):
            continue  # "규정하고 있는" (progressive), "준수하고 실천함으로써" (means), "인지하고 … 할 수 있도록" (purpose)
        if left.endswith(("아니", "제외", "불구", "의", "인", "포함", "관계", "위", "대")):
            continue  # 아니하고, 제외하고, 불구하고 … are not coordination
        body = rest.rsplit(" ", 1)[0] if " " in rest.strip() else ""
        if not re.search(r"(경우|때|자는|자에게|것은)", rest) and re.search(r"[을를]\s", rest) and _PRED_END.search(rest) \
                and not re.search(r"[가-힣](한|된|하는|되는|할|될)\s", body) and len(rest) < 60:
            pts.append(m)
    for m in sorted(pts, key=lambda x: x.start()):
        for ch in sentence[last:m.end()]:
            if ch in "(「“":
                depth += 1
            elif ch in ")」”":
                depth = max(0, depth - 1)
        last = m.end()
        if depth == 0:
            out.append(sentence[cur:m.end()].strip())
            cur = m.end()
            while cur < len(sentence) and sentence[cur] in ", ":
                cur += 1
    out.append(sentence[cur:].strip())
    return [c for c in out if c]


# sym/p7 (`provisos=True`): a "다만" sentence gets a slot of its own when it imposes a penalty or states the limit of
# one, and such a slot names the slot it is an exception to (`except_of`).
_PENALTY_NOUN = re.compile(r"벌금|과태료|과징금|과료|이행강제금|부과금액")
_PENALTY_LIMIT = re.compile(r"(?:벌금|과태료|과징금|과료|이행강제금|부과금액)[^.]*?(?:(?:으로|이내로)\s*한다|초과할\s*수\s*없다|초과하지\s*못한다)\.?\s*$"
                            r"|매출액의\s*\S+\s*\d+를\s*초과하지\s*못한다")


def _no_brackets(s: str) -> str:
    out, depth = [], 0
    for ch in s:
        if ch == "(":
            depth += 1
        elif ch == ")" and depth:
            depth -= 1
        elif not depth:
            out.append(ch)
    return "".join(out)


# a tax, levy or subsidy collected back ("감면받은 취득세를 추징한다") is not a penalty, though the verb is the one of 형법
_RECOVERY = re.compile(r"(?:[가-힣]세|세액|부담금|보조금|지원금|장려금|감면액|이자상당액)(?:\s*상당액)?(?:을|를|은|는)(?![^.]*몰수)"
                       r"[^.]*추징(?:한다|하여야\s*한다|할\s*수\s*있다)")


def recovery(sentence: str) -> bool:
    return "몰수" not in sentence and bool(_RECOVERY.search(sentence))


def penalty_proviso(sentence: str) -> bool:
    return hint(sentence) == "sanction" or bool(_PENALTY_LIMIT.search(_no_brackets(sentence)))


def article_slots(lid: str, art: dict, split: bool = False, provisos: int = 0) -> list[dict[str, Any]]:
    """[{slot: "N1", unit: uid, hint, tail (last ~30 chars of the clause), part: "1/3" for coordinated clauses,
    proviso: bool, subst: bool, item_of: parent slot sentence for per-item slots}]

    `split`: a second predicate joined without a comma and a "may" in a proviso get slots of their own. Their ids carry
    a letter ("N3b", after "N3") and `added`; every slot of the unsplit segmentation keeps its id, and where a clause
    was cut its id stays with the first predicate (the "tail" and "hint" are then that part's).

    `provisos` (sym/p7, with `split`): penalty provisos get slots too, and every slot of a proviso that speaks of a
    penalty carries `except_of`, the id of the slot it excepts from.

    `provisos=2` (sym/p9): a proviso that states a duty or a bar of its own also gets a slot (`own_proviso`); an
    exception ("그러하지 아니하다", "적용하지 아니한다") still does not."""
    out: list[dict[str, Any]] = []
    per_child_of: dict[int, str] = {}  # id() of units whose items are slots → hint

    def own_slot(s: str, uid: str) -> None:
        """sym/p9: the slot of a proviso with a duty or bar of its own, also where its unit has no slot before it (a
        list lead whose slots are the items, a noun-phrase item)."""
        if split and provisos >= 2 and s.startswith("다만") and _PRED_END.search(s) and own_hint(s):
            out.append({"unit": uid, "hint": own_hint(s), "tail": s[-30:], "added": True, "from_proviso": True,
                        "own_proviso": True})

    for node, parts in _walk(art, []):
        uid = make_uid(lid, parts)
        text = (node.get("text") or "").strip()
        if not text or text.startswith("삭제"):
            continue
        ss = sentences(text)
        listed = [per_child_of[id(a)] for a in _ancestors(art, node) if id(a) in per_child_of]
        if listed and node["kind"] in ("item", "subitem") and not (ss and _PRED_END.search(ss[0])):
            if node["kind"] == "item" or not any(id(a) in per_child_of for a in [_parent(art, node)]):
                pass
            if id(_parent(art, node)) in per_child_of:
                out.append({"unit": uid, "hint": per_child_of[id(_parent(art, node))], "tail": text[-30:], "item": True})
                for s in ss[1:]:
                    own_slot(s, uid)
            continue
        if not ss or not _PRED_END.search(ss[0]):
            for s in ss[1:]:
                own_slot(s, uid)
            continue  # condition/list item
        prev_mutatis = False
        penalised: dict | None = None          # the last slot of this unit whose sentence speaks of a penalty
        for s in ss:
            if s.startswith("다만"):
                base = next((x for x in reversed(out) if not x.get("added")), None)
                if base and base["unit"].startswith(uid):
                    base["proviso"] = True
                    old = hint(s) == "permission|power" or bool(provisos) and penalty_proviso(s)
                    own = not old and provisos >= 2 and own_hint(s) is not None
                    if split and _PRED_END.search(s) and (old or own):
                        slot = {"unit": uid, "hint": own_hint(s) if own else hint(s), "tail": s[-30:], "added": True,
                                "from_proviso": True}
                        if own:
                            slot["own_proviso"] = True
                        if provisos and (penalty_proviso(s) or _PENALTY_NOUN.search(s)):
                            slot["base_slot"] = penalised or base
                        out.append(slot)
                else:
                    own_slot(s, uid)
                continue
            if s.startswith("이 경우") and prev_mutatis and re.search(r"(본다|읽는다)\.?\s*$", s):
                next(x for x in reversed(out) if not x.get("added"))["subst"] = True
                continue
            if _HEADER.search(s):
                continue
            if not _PRED_END.search(s):
                continue
            h = hint(s)
            back = provisos and h == "sanction" and recovery(s)      # sym/p7: collecting a tax back is not a penalty
            if h == "sanction" and _SANCTION_LIST.search(s) and node.get("children"):
                per_child_of[id(node)] = "obligation" if back else "sanction"
                continue
            if back:
                h = "obligation"
            m = _ITEM_LIST.search(s)
            after = s[m.end():] if m else ""
            if m and (re.search(r"(경우|때|에 해당|갖춘|충족|요건)", after[:30])  # conditions, not a list of objects
                      or re.search(r"[가-힣](된|한|하는|되는|있는)\s", after)):  # "사항이 포함된 처리방침을 정하여야"
                m = None
            if m and h != "definition" and node.get("children") \
                    and "어느 하나" not in s[m.start():m.end() + 6]:
                per_child_of[id(node)] = h  # "다음 각 호의 소관 사무를 수행한다" → one slot per 호
                continue
            cl = [s] if _PURPOSE.search(s) else clauses(s)  # a purpose clause stays one slot
            for j, c in enumerate(cl, 1):
                for k, piece in enumerate(modal_parts(c) if split else [c]):
                    slot = {"unit": uid, "hint": "obligation" if back else hint(_to_final(piece)), "tail": piece[-30:]}
                    if len(cl) > 1:
                        slot["part"] = f"{j}/{len(cl)}"
                    if k:
                        slot["added"] = True
                    out.append(slot)
                    if _PENALTY_NOUN.search(s):
                        penalised = slot
            prev_mutatis = hint(_to_final(cl[-1])) == "mutatis"
    n, extra = 0, 0
    for s in out:
        if s.get("added"):
            extra += 1
            s["slot"] = f"N{n}" + "bcdefghijklmnopqrstuvwxyz"[min(extra, 25) - 1]
        else:
            n, extra = n + 1, 0
            s["slot"] = f"N{n}"
    for s in out:
        if "base_slot" in s:
            s["except_of"] = s.pop("base_slot")["slot"]
    return out


def _parent(root: dict, target: dict) -> dict | None:
    anc = _ancestors(root, target)
    return anc[-1] if anc else None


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
    lines = ["[규범 슬롯] 코드가 문장 단위로 나눈 것. norms 는 슬롯마다 정확히 하나, 이 순서로. "
             "slot 값은 맨 앞의 \"N1\", \"N2\" … 그대로 (조문 ID 를 쓰지 않는다)."]
    if any(x.get("added") for x in slots):
        lines.append("  \"N3b\" 처럼 글자가 붙은 슬롯은 같은 문장·단서의 다른 술어다: 그 술어만 담은 norm 을 따로 쓴다.")
    for s in slots:
        extra = (" +단서→exc" if s.get("proviso") else "") + (" +치환→issues" if s.get("subst") else "") \
            + (f" [병렬 {s['part']}]" if s.get("part") else "") + (" [목록 항목]" if s.get("item") else "") \
            + (" [단서의 별도 의무·금지]" if s.get("own_proviso") else " [단서의 술어]" if s.get("from_proviso") else "") \
            + (f" [{s['except_of']} 의 예외: 액수는 {s['except_of']} 의 제재 항목에 \"when\" 으로]" if s.get("except_of") else "")
        lines.append(f"  {s['slot']} {s['unit']} ({s['hint']}){extra} …{s['tail']}")
    return "\n".join(lines)
