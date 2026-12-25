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
    keep: bool = False                    # strip_tail() leaves the clause whole
    spare: bool = False                   # where cutting leaves no verb, nlp.actions keeps the clause's last word as the verb


def _rule(id: str, cls: str, within: str | None = None, tail: str | None = None, keep: bool = False,
          spare: bool = False) -> Rule:
    return Rule(id, cls, re.compile(within) if within else None, re.compile(f"(?:{tail})$") if tail else None, keep, spare)


# Row order matters: in find() the earlier row wins when two endings stop at the same place; in tail() the first row that
# matches is cut off. A `keep` row only classifies: its ending is the verb itself, or cutting it would leave no verb.
RULES: tuple[Rule, ...] = (
    # 하여서는 / 해서는 / 하여서도 ...: the connective 서 is cut with the ending
    _rule("prohibition.seo", "prohibition", tail=r"(?<![에로디기])서[는도]?\s*(?:아니|안)\s*(?:된다|됩니다|됨)"),
    # "안 됨" alone is not listed for tail(): form labels such as 죄가안됨 are no ban
    _rule("prohibition.ani", "prohibition", within=r"(아니|안)\s*(된다|되며|되고|됨|되나|되는|됩니다)", tail=r"\s*아니\s*(?:된다|됩니다)"),
    _rule("prohibition.an", "prohibition", tail=r"\s*안\s*(?:된다|됩니다)"),
    _rule("may+not", "may+not", within=r"(아니|않)(할|을)\s*수\s*있"),
    _rule("cannot.eopda", "cannot", within=r"수\s*없|못\s?(한다|하며|하고|함|합니다)", tail=r"\s*수\s*없다"),
    # 수 없으다: what nlp.decompose writes for a cut 수 없으며
    _rule("cannot.variant", "cannot", tail=r"\s*수\s*없(?:으다|습니다|음)", spare=True),
    _rule("cannot.mot", "cannot", tail=r"\s*못한다"),
    _rule("cannot.mot.variant", "cannot", tail=r"\s*못(?:합니다|함)", spare=True),
    _rule("may", "may", within=r"수\s*있", tail=r"\s*수\s*있다"),
    _rule("may.variant", "may", tail=r"\s*수\s*있(?:으다|습니다|음)", spare=True),
    _rule("obligation", "obligation", within=r"(야|어야|여야)\s*(한다|하며|하고|함|하나|하되|할|된다|되며|합니다|됩니다)", tail=r"야\s*한다"),
    _rule("obligation.variant", "obligation", tail=r"야\s*(?:합니다|함|된다|됩니다)", spare=True),
    _rule("negation.anihanda", "negation", within=r"지\s*(아니|않)", tail=r"지\s*아니한다"),
    _rule("negation.anihada", "negation", tail=r"지\s*아니하다"),
    # the contracted 않 and the polite and nominal forms. Past forms (않았다, 아니하였다) report a fact and stay out.
    _rule("negation.anh", "negation", tail=r"지\s*(?:않는다|않다|않으다|않습니다|않음|아니합니다|아니함)", spare=True),
    # 간주 as a verb only: 간주임대료, 협의 간주에 관한 ... are nouns
    _rule("deeming.ganju", "deeming", within=r"간주(?=[한함하되된될됨됩합해할])"),
    _rule("deeming.ganju.tail", "deeming", tail=r"간주(?:한다|된다|함|됨|합니다|됩니다)", keep=True),
    # 보고 is also the noun "report" (거짓으로 보고한, 서면으로 보고 또는 ...): those contexts are excluded, "A로 보고," stays
    _rule("deeming.bonda", "deeming",
          within=r"(으로|로)\s*(본다|보며|보되)|(?<!거짓)(?<!허위)(?<!서면)(?<!문서)(?<!구두)(?<!방법)(?<!수시)(?<!최초)(?<!기적)(?<!보고서)(?<!따)(?<!별)"
                 r"(으로|로)\s*보고(?!\s*(?:[하한할함해된되받를서ㆍ]|또는|나\s|의무|사항|사유))",
          tail=r"(?<=[가-힣])로\s*본다"),
    # "A"는 "B"로 본다: the quoted term stands before 로
    _rule("deeming.quote", "deeming", tail=r"(?<=[\"”'’」』\]0-9A-Za-z])(?:으)?로\s*본다", keep=True),
    _rule("presumption", "presumption", within=r"추정(한다|하며|하고|된다)", tail=r"\s*추정한다"),
    _rule("presumption.passive", "presumption", tail=r"추정(?:된다|됩니다)", keep=True),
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
    """(class, clause without its closing modal ending, the matched ending); ('declarative', clause, '') if none."""
    t = tail(clause)
    if not t:
        return "declarative", clause, ""
    r, m = t
    return r.cls, clause if r.keep else r.tail.sub("", clause), m.group(0)
