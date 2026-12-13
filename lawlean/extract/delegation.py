# SPDX-License-Identifier: Apache-2.0
"""Delegation wording of a unit ("대통령령으로 정하는 사유"): instrument and what is delegated."""
from __future__ import annotations

import re

from lawlean.corpus.slots import sentences
from lawlean.graph.refs import _restates

RULE = "delegation_wording/1"
# the wording the coverage gate looks for
WORDING = re.compile(r"(?P<who>대통령령|총리령|부령|[가-힣]+부령|[가-힣]+규칙|조례|고시|훈령)\s*(?:등)?(?:으로|로)\s*"
                     r"정(?P<end>한다|하는|할|해|하여|한 )")
# the noun phrase after "정하는", up to its particle
_NOUN = re.compile(r"^\s*([^,.()]{1,50}?)(?:(?:을|를|에|(?<![하되있없같않한])는|(?<!같)은|이|가|으로|에서|에게|로서|로부터)(?=\s|,|\(|$)|"
                   r"(?=\(|,|\.|\s이[상하]|$))")
_SUBJECT = re.compile(r"(?:사항|방법|절차|기준|범위|요건|내용|금액|기간|종류|대상|서식|업무|사유|자격|비율|구성|운영)"
                      r"(?=(?:은|는|에\s*관하여는|에\s*대해서는)\s)")
_LEAD = re.compile(r"^(?:<\d+>\s*)?(?:다만,\s*|이\s*경우\s*)?")


def what_of(sentence: str, m) -> str | None:
    if m.group("end") == "하는":
        tail = sentence[m.end():]
        if re.match(r"\s*바(?:에|를|와)", tail):
            return "방법ㆍ절차 (" + m.group("who") + ("로" if m.group("who") in ("조례", "고시") else "으로") + " 정하는 바)"
        n = _NOUN.match(tail)
        return n.group(1).strip() if n else None
    head = sentence[:m.start()]
    s = list(_SUBJECT.finditer(head))
    if not s:
        return None
    start = _LEAD.match(head).end()
    # a main clause before the object ("지원금은 월액으로 하며, 그 지급액 …") is not part of it
    return re.split(r"(?:하며|으며|이며),\s", head[start:s[-1].end()].strip())[-1][-300:] or None


def extract(art) -> list[dict]:
    out = []
    for u in art.live():
        for s in sentences(u.text):
            for m in WORDING.finditer(s):
                what = what_of(s, m)
                why = "restates_parent_wording" if _restates(s, m.start()) else None if what else "object_not_identified"
                out.append({"type": "delegation", "by": "rule", "rule": RULE, "law": art.law, "article": art.uid,
                            "unit": u.uid, "instrument": m.group("who"), "what": what, "sentence": s,
                            "status": "undecided" if why else "decided", "why": why})
    return out
