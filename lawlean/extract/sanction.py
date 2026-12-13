# SPDX-License-Identifier: Apache-2.0
"""Sanction records: per penalty sentence, or per item under a penalty list head: breached provisions, sanction
sorts, amounts and prison terms, and the condition text."""
from __future__ import annotations

import re

from lawlean.corpus.slots import sentences

from . import money, refchain

RULE = "sanction/1"
HEAD = re.compile(r"(처(?:한다|하며|하고)|과태료(?:를|에)\s*(?:각각\s*)?(?:부과(?:ㆍ징수)?한다|처한다|부과할\s*수\s*있다)|"
                  r"과징금(?:을|를)?\s*(?:각각\s*)?(?:부과(?:ㆍ징수)?한다|부과할\s*수\s*있다)|과료에\s*처한다|몰수한다)\.?\s*$")
# the sentence is about how a penalty already named is levied
PROCEDURE = re.compile(r"^(?:제\d+[항호](?:부터\s*제\d+[항호]까지)?(?:의\s*규정)?에\s*따른\s*)?(?:과태료|과징금)(?:는|은)")
JOINT = re.compile(r"행위자를\s*벌(?:하는|한다)|에게도\s*(?:해당|같은|각)")
PRISON = re.compile(r"(\d+)\s*(년|개월)\s*(이하|이상)의\s*(?:유기)?\s*(징역|금고)")
SORTS = ("사형", "징역", "금고", "자격정지", "자격상실", "벌금", "구류", "과료", "몰수", "과태료", "과징금")
RATIO = re.compile(r"100분의\s*(\d+)")
MULTIPLE = re.compile(r"(\d+)\s*배(?:\s*(이상|이하))?")
LIST_HEAD = re.compile(r"다음\s*각\s*[호목]")
UNDER = re.compile(r"^\s*(?:의\s*규정)?(?:\s*(?:전단|후단|본문|단서|각\s*호(?:\s*외의\s*부분)?))*\s*"
                   r"에\s*(?:따른|따라|따르는|의한|의하여|서)\s")
DUTY = re.compile(r"(?:허가|인가|승인|신고|등록|지정|명령|처분|조치|요구|검사|조사|보고|자료|신청|면허|인증|심사|확인|통지|의무|금지|"
                  r"요청|결정|제출|동의|기준|제한|정지|표시|교육|선임|가입|게시|공시|비치|보관|작성|기록|계약|검정|등기|납부|폐쇄|개선|시정)")
OMITTED = re.compile(r"아니|않|거부|기피|방해|거짓|부정한|없이|못한")
IMPOSER = re.compile(r"([가-힣ㆍ]*(?:장관|위원회|청장|처장|도지사|특별시장|광역시장|시장|군수|구청장|교육감))(?:이|가|은|는)\s")
VIOLATION = re.compile(r"위반(?!행위의\s*(?:정도|횟수))")
_DIRECT = re.compile(r"^(?:\s*(?:의\s*규정|전단|후단|본문|단서|각\s*[호목](?:\s*외의\s*부분)?|의))*\s*(?:을|를|에)?\s*$")
_NEW_CLAUSE = re.compile(r"거나|아니하고|않고|하여\s|하고\s|하며\s")


def sorts_of(text: str) -> list[str]:
    return [s for s in SORTS if s in text]


def category(sorts: list[str]) -> str | None:
    if "과태료" in sorts:
        return "과태료"
    if "과징금" in sorts:
        return "과징금"
    return "형벌" if sorts else None


def amounts_of(text: str) -> list[dict]:
    out = []
    for start, end, v in money.amounts(text):
        bound = re.match(r"\s*(이하|이상|미만)", text[end:end + 12])
        out.append({"kind": "won", "won": v, "bound": bound.group(1) if bound else None, "surface": text[start:end]})
    for n, unit, bound, sort in PRISON.findall(text):
        out.append({"kind": "term", "sort": sort, "months": int(n) * (12 if unit == "년" else 1), "bound": bound})
    for word in ("무기", "사형"):
        if re.search(word + r"(?:\s*(?:또는|,)|\s*(?:징역|금고)|에\s*처)", text):
            out.append({"kind": word})
    for n in RATIO.findall(text):
        out.append({"kind": "ratio", "ratio": [int(n), 100]})
    for n, bound in MULTIPLE.findall(text):
        out.append({"kind": "multiple", "times": int(n), "bound": bound or None})
    return out


def _undecided(why: str) -> dict:
    return {"status": "undecided", "why": why, "basis": None, "refs": []}


def breach_of(art, unit, condition: str, live_articles=None) -> dict:
    """{status, why, basis, refs} of the provisions the condition says were breached."""
    plain, refs = art.refs(condition, unit)
    hits = list(VIOLATION.finditer(plain))
    found: list[dict] = []
    basis: set[str] = set()
    why = None
    for m in hits:
        before = [i for i, x in enumerate(refs) if x[1] <= m.start()]
        if not before:
            why = why or "violation_without_article"
            continue
        last = before[-1]
        gap = plain[refs[last][1]:m.start()]
        if _DIRECT.match(gap):
            how = "direct"
        elif UNDER.match(gap) and len(gap) <= 90 and not _NEW_CLAUSE.search(gap):
            how = "under"
        elif len(gap) <= 40 and not _NEW_CLAUSE.search(gap) and not re.search(r"[.]|자가|자는", gap):
            how = "near"
        else:
            why = why or "article_not_next_to_violation"
            continue
        basis.add(how)
        found += refchain.targets(art, plain, refchain.chain(plain, refs, last), live_articles, refs)
    if not hits:
        if re.search(r"죄를\s*(?:범|저지)|미수범", plain):
            return _undecided("offence_reference")
        if not refs:
            return _undecided("no_article_reference")
        for i, (_, end, _r) in enumerate(refs):
            tail = plain[end:end + 90]
            m = UNDER.match(tail)
            if not m:
                continue
            if DUTY.search(tail[m.end():m.end() + 45]) and OMITTED.search(plain[end:]):
                found += refchain.targets(art, plain, refchain.chain(plain, refs, i), live_articles, refs)
                basis.add("omission")
    seen, uniq = set(), []
    for r in found:
        k = (r["uid"], r.get("law_name"), None if r["uid"] else r["surface"])
        if k not in seen:
            seen.add(k)
            uniq.append(r)
    if not uniq:
        return _undecided(why or "duty_not_identified")
    if why is None and any(r["uid"] is None for r in uniq):
        why = "cited_law_unresolved"
    return {"status": "undecided" if why else "decided", "why": why, "basis": "+".join(sorted(basis)), "refs": uniq}


def _condition(sentence: str) -> str:
    """The part of a single penalty sentence that states who is punished."""
    m = list(re.finditer(r"(?:자|사람|경우|법인|때)(?:는|은|에는|에게는|에\s*대하여는|에게)(?=[\s,])", sentence))
    return sentence[:m[-1].end()] if m else ""


def extract(art, live_articles=None) -> list[dict]:
    out = []
    for u in art.live():
        for s in sentences(u.text):
            if not HEAD.search(s) or PROCEDURE.search(s):
                continue
            if JOINT.search(s):
                out.append({"type": "sanction_joint", "by": "rule", "rule": RULE, "unit": u.uid, "article": art.uid,
                            "law": art.law, "status": "skipped", "why": "joint_liability", "sentence": s})
                continue
            listed = bool(LIST_HEAD.search(s))
            items = art.children(u.uid, ("item", "subitem")) if listed else []
            sorts = sorts_of(s)
            if not items and not sorts:
                continue
            if not items and not money.amounts(s) and not PRISON.search(s) \
                    and not re.search(r"(?:자|사람|법인|경우)(?:는|에는|에게는|에게|에\s*대하여는)", s):
                continue
            imposer = IMPOSER.search(s)
            imposer = imposer.group(1).strip() if imposer else None
            base = {"type": "sanction", "by": "rule", "rule": RULE, "law": art.law, "article": art.uid,
                    "head": u.uid, "head_sentence": s, "mandatory": not re.search(r"수\s*있다\.?\s*$", s)}
            head_amounts = amounts_of(s)
            if listed and not items:
                out.append({**base, "unit": u.uid, "status": "undecided", "why": "items_not_found", "condition": s,
                            "sorts": sorts, "category": category(sorts), "amounts": head_amounts,
                            "breach": _undecided("items_not_found"), "imposer": imposer})
                continue
            own = any(a["kind"] in ("won", "term", "ratio", "multiple") for a in head_amounts)
            for target in items or [u]:
                cond = art.subtree_text(target) if items else _condition(s)
                kinds = sorts or sorts_of(cond)
                breach = breach_of(art, target, cond, live_articles) if cond else _undecided("no_condition_clause")
                why = None if kinds else "sort_not_named"
                out.append({**base, "unit": target.uid, "sorts": kinds, "category": category(kinds),
                            "amounts": head_amounts if not items or own else amounts_of(cond),
                            "condition": cond, "breach": breach,
                            "imposer": "법원" if category(kinds) == "형벌" else imposer,
                            "status": "undecided" if why or breach["status"] != "decided" else "decided",
                            "why": why or breach["why"]})
    return out
