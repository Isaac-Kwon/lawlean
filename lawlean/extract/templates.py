# SPDX-License-Identifier: Apache-2.0
"""Fixed wordings: deeming as a public official, the connective of a list head, plain "그러하지 아니하다"
provisos."""
from __future__ import annotations

import re

from lawlean.corpus.slots import sentences
from lawlean.graph.refs import _strip_parens

OFFICIAL_RULE, LIST_RULE, PROVISO_RULE = "deeming_official/1", "list_head/1", "proviso/1"

_OFFICIAL = re.compile(r"(?<![가-힣])공무원으로\s*(?:본다|의제한다|간주한다)")
_WHO_AFTER = re.compile(r"(?:때에는|때에도|적용에\s*있어서는|적용에서는|적용에\s*있어서|관하여는)\s*,?\s*(?P<who>[^「]+?)"
                        r"(?:은|는|도)\s*(?:각각\s*)?(?:이를\s*)?(?:「[^」]*」[^.]*?)?공무원으로")
_WHO_BEFORE = re.compile(r"^(?P<who>.+?)(?<!또)(?:은|는)\s+(?=「|그\s*직무|직무상|벌칙)")
_PENAL_RANGE = re.compile(r"제(\d+)조부터\s*제(\d+)조까지")
_PENAL_ONE = re.compile(r"제(\d+)조")


def deeming_official(art, penal_uid: str = "L001692") -> list[dict]:
    out = []
    for u in art.live():
        for s in sentences(u.text):
            if not _OFFICIAL.search(s):
                continue
            plain = _strip_parens(s)
            m = _WHO_AFTER.search(plain) or _WHO_BEFORE.match(plain)
            who = m.group("who").strip() if m else None
            if who and who.startswith("이 경우"):
                who = who[4:].strip(" ,")
            # every article between 「형법」 and "적용": "제127조 및 제129조부터 제132조까지"
            tail = plain.split("「형법」", 1)[1].split("적용")[0] if "「형법」" in plain else ""
            articles = {int(x) for x in _PENAL_ONE.findall(tail)}
            for a, b in _PENAL_RANGE.findall(tail):
                articles |= set(range(int(a), int(b) + 1))
            articles = sorted(articles)
            all_penal = bool(re.search(r"(?:그\s*밖의|다른)\s*법률(?:에\s*따른|의)?\s*벌칙", plain)
                             or ("「형법」" not in plain and "벌칙" in plain))
            why = None if who else "subject_not_separated"
            if not articles and not all_penal:
                why = why or "penal_scope_not_named"
            out.append({"type": "deeming_official", "by": "rule", "rule": OFFICIAL_RULE, "law": art.law,
                        "article": art.uid, "unit": u.uid, "sentence": s, "who": who, "as": "공무원",
                        "scope_uids": [f"{penal_uid}.A{n}" for n in articles], "all_penal": all_penal,
                        "status": "undecided" if why else "decided", "why": why})
    return out


_EACH = re.compile(r"다음\s*각\s*(호|목)")


def connective(sentence: str) -> str | None:
    """OR | NOR | AND | CASES | ENUM of "다음 각 호 …", or None."""
    s = _strip_parens(sentence)
    m = _EACH.search(s)
    if not m:
        return None
    tail = s[m.end():]
    near = tail[:60]
    if re.search(r"어느\s*(?:하나|것)에도", near):
        return "NOR"
    if re.search(r"어느\s*(?:하나|것)", near):
        return "OR"
    if re.match(r"[^,.]{0,30}?(?<![가-힣])(?:모두|전부)", tail):
        return "AND"
    if re.match(r"\s*의?\s*구분에\s*(?:따|의)", tail):
        return "CASES"
    if re.match(r"(?:\s*의)?\s*(?:사항|업무|사무|서류|자료|것|내용|정보)(?:을|를|이|은|으로|에\s*관하여|과\s*같)", tail) \
            or re.match(r"(?:\s*(?:과|와))?\s*같(?:다|은)", tail):
        return "ENUM"
    return None


def list_heads(art) -> list[dict]:
    out = []
    for u in art.live():
        kids = art.children(u.uid, ("item", "subitem"))
        if not kids:
            continue
        for s in sentences(u.text):
            if not _EACH.search(s):
                continue
            c = connective(s)
            out.append({"type": "list_head", "by": "rule", "rule": LIST_RULE, "law": art.law, "article": art.uid,
                        "unit": u.uid, "sentence": s, "connective": c, "items": [k.uid for k in kids],
                        "status": "decided" if c else "undecided", "why": None if c else "no_connective_word"})
    return out


_NOT_APPLY = re.compile(r"그러하지\s*아니하다\.?$")
_PLAIN = re.compile(r"^다만,\s*(?P<cond>.+?(?:경우|때))(?:에는|에도|에\s*대하여는|에\s*대해서는|는|에)?\s*,?\s*"
                    r"그러하지\s*아니하다\.?$")


def provisos(art) -> list[dict]:
    out = []
    for u in art.live():
        ss = sentences(u.text)
        for n, s in enumerate(ss):
            if not (s.startswith("다만") and _NOT_APPLY.search(s)):
                continue
            m = _PLAIN.match(s)
            cond = m.group("cond") if m else None
            main = ss[n - 1] if n else None
            why = None
            if not m:
                why = "exception_not_a_condition"
            elif re.search(r"그러하지|에\s*관하여는|에\s*대하여는|[가-힣]\.\s", cond):
                why = "limited_scope"
            elif main is None:
                why = "no_main_sentence_in_unit"
            out.append({"type": "proviso", "by": "rule", "rule": PROVISO_RULE, "law": art.law, "article": art.uid,
                        "unit": u.uid, "sentence": s, "main": main, "condition": cond,
                        "effect": "main_rule_excluded", "status": "undecided" if why else "decided", "why": why})
    return out
