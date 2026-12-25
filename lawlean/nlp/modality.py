# SPDX-License-Identifier: Apache-2.0
"""The modality class of a predicate ending in Korean statute text: one table, used by every caller (NM3).

Two questions are asked of the same rows:

  find(clause)  the modal ending nearest the end of the clause, wherever it stands (`nlp.clauses`, and through it the
                structure baseline, the span candidates and the back-translation check);
  tail(clause)  the modal ending that closes the clause, to be cut off so that the verb is left (`nlp.actions.lemma`,
                and through it `nlp.decompose` and the modal study).

A row holds the pattern for each question; `None` means the row does not answer that question. A clause that matches no
row is `declarative`. "할 수 없다" is one class, `cannot`: whether it bans or denies a power is not decided here.
"""
from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Rule:
    id: str
    cls: str
    within: re.Pattern | None = None      # for find(): anywhere in the clause
    tail: re.Pattern | None = None        # for tail(): the pattern ends the clause


def _rule(id: str, cls: str, within: str | None = None, tail: str | None = None) -> Rule:
    return Rule(id, cls, re.compile(within) if within else None, re.compile(f"(?:{tail})$") if tail else None)


# Row order matters: in find() the earlier row wins when two endings stop at the same place; in tail() the first row that
# matches is cut off.
RULES: tuple[Rule, ...] = (
    # 하여서는 / 해서는 / 하여서도 ...: the connective 서 is cut with the ending
    _rule("prohibition.seo", "prohibition", tail=r"(?<![에로디기])서[는도]?\s*(?:아니|안)\s*된다"),
    _rule("prohibition.ani", "prohibition", within=r"(아니|안)\s*(된다|되며|되고|됨|되나|되는|됩니다)", tail=r"\s*아니\s*된다"),
    _rule("prohibition.an", "prohibition", tail=r"\s*안\s*된다"),
    _rule("may+not", "may+not", within=r"(아니|않)(할|을)\s*수\s*있"),
    _rule("cannot.eopda", "cannot", within=r"수\s*없|못\s?(한다|하며|하고|함)", tail=r"\s*수\s*없다"),
    _rule("cannot.mot", "cannot", tail=r"\s*못한다"),
    _rule("may", "may", within=r"수\s*있", tail=r"\s*수\s*있다"),
    _rule("obligation", "obligation", within=r"(야|어야|여야)\s*(한다|하며|하고|함|하나|하되|할|된다|되며|합니다)", tail=r"야\s*한다"),
    _rule("negation.anihanda", "negation", within=r"지\s*(아니|않)", tail=r"지\s*아니한다"),
    _rule("negation.anihada", "negation", tail=r"지\s*아니하다"),
    _rule("deeming.ganju", "deeming", within=r"간주"),
    _rule("deeming.bonda", "deeming", within=r"(으로|로)\s*(본다|보며|보고|보되)", tail=r"(?<=[가-힣])로\s*본다"),
    _rule("presumption", "presumption", within=r"추정(한다|하며|하고|된다)", tail=r"\s*추정한다"),
)

# the classes tail() can give, in the order the modal study lists them
CLASSES = ("prohibition", "cannot", "obligation", "may", "negation", "deeming", "presumption")


@dataclass(frozen=True)
class Hit:
    cls: str
    rule: str
    start: int
    end: int


_PARENS = re.compile(r"\([^()]*\)")


def find(clause: str) -> Hit | None:
    """The modal ending nearest the end of `clause` (parentheticals removed; offsets are into the text without them)."""
    c = _PARENS.sub("", clause or "")
    best = None
    for i, r in enumerate(RULES):
        if r.within:
            for m in r.within.finditer(c):
                if best is None or (m.end(), -i) > best[0]:
                    best = (m.end(), -i), Hit(r.cls, r.id, m.start(), m.end())
    return best[1] if best else None


def modality(clause: str) -> str:
    h = find(clause)
    return h.cls if h else "declarative"


def tail(clause: str) -> tuple[Rule, re.Match] | None:
    """The row whose ending closes `clause`, and its match. The caller has removed parentheticals and the final period."""
    for r in RULES:
        if r.tail:
            m = r.tail.search(clause)
            if m:
                return r, m
    return None


def strip_tail(clause: str) -> tuple[str, str, str]:
    """(class, clause without its closing modal ending, the text that was cut); ('declarative', clause, '') if none."""
    t = tail(clause)
    if not t:
        return "declarative", clause, ""
    r, m = t
    return r.cls, r.tail.sub("", clause), m.group(0)
