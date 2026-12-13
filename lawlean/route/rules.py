# SPDX-License-Identifier: Apache-2.0
"""T0 routing rules (PLAN_ML M5.0). No model calls; deliberately conservative: anything a rule does not
recognise completely stays on the model route.

  deleted          the article only says it was deleted (or has no content at all)
  amendment_only   부칙 article/block that only amends other statutes ("X 일부를 다음과 같이 개정한다.
                   제N조 중 "A"를 "B"로 한다."), with no sentence of its own
  mutatis_forward  every sentence is a plain "… 준용한다" (no substitution, exclusion, proviso or second
                   predicate, no items)
"""
from __future__ import annotations

import re

from lawlean.corpus.slots import clauses, sentences
from lawlean.graph.legal import mutatis
from lawlean.quality.q5nlp import ending, strip_parens

ROUTES = ("deleted", "amendment_only", "mutatis_forward")

# ---------------------------------------------------------------- deleted
_B_OPEN, _B_CLOSE = r"<〈＜\[\(（", r">〉＞\]\)）"
_DELETED = re.compile(
    rf"(?:[{_B_OPEN}]*삭제(?:[{_B_OPEN}][^{_B_OPEN}{_B_CLOSE}]{{0,40}}[{_B_CLOSE}]|[{_B_CLOSE}.,’'‘\d\-])*)+")


def is_deletion_text(text: str) -> bool:
    """"삭제", "삭제 <2016.2.3>", "<삭제 2010.1.1.>", "삭제(2015. 1. 1.)" …; "삭제한다" is not one."""
    return bool(_DELETED.fullmatch(re.sub(r"\s", "", text or "")))


def node_texts(node: dict) -> list[str]:
    """Own text of the article and of every unit below it, in order."""
    out = [node.get("text") or ""]
    for c in node.get("children") or []:
        out += node_texts(c)
    return [t for t in out if t]


def deleted(article: dict, heading_rest: str = "") -> str | None:
    """Detail ("marker" | "empty") when the article has nothing but a deletion mark.

    `heading_rest` is what follows the article number (and title) on the heading line: the parser does not
    keep it, so it has to be checked before an article counts as empty."""
    title = (article.get("title") or "").strip()
    texts = node_texts(article)
    if heading_rest.strip():
        texts = [heading_rest.strip(), *texts]
    if title and not is_deletion_text(title):
        # a titled article is deleted only when its whole body says so
        return "marker" if texts and all(map(is_deletion_text, texts)) else None
    if not texts:
        return "marker" if title else "empty"
    return "marker" if all(map(is_deletion_text, texts)) else None


# ---------------------------------------------------------------- amendment-only addenda
_QUOTED = re.compile(r"“[^“”]*”|\"[^\"\n]*\"|‘[^‘’]*’")
_MARK = re.compile(r"^(?:[①-⑳㉑-㉟㊱-㊿]|<\d+>)\s*")
_OMIT = re.compile(r"(?:(?:[①-⑳㉑-㉟㊱-㊿]|<\d+>|제\d+(?:조(?:의\d+)?|항)|부터|까지|내지|및|[,ㆍ~·])\s*)+(?:은|는)?\s*생\s*략\.?")
_HEADER = re.compile(r"(?:일부|중\s*일부)를\s*다음과\s*같이\s*개정한다\.?$")
_REWRITE = re.compile(r"다음과\s*같이\s*(?:각각\s*)?(?:한다|하고|하며|신설한다|신설하고|신설하며)\.?$")
_SUBST = re.compile(r"(?:(?:으로|로)\s*(?:각각\s*)?(?:한다|하고|하며)|삭제한다|삭제하고|삭제하며)\.?$")
_LOCATION = re.compile(r"^(?:법률\s*제\d+호|대통령령\s*제\d+호|제\d+[편장절관조항]|제\d+호|별표|별지|제명|부칙|같은\s*[조항호])")
_RENUMBER = re.compile(r"제\d+(?:[편장절관조항호]|조의\d+|호의\d+|[편장절]의\d+)(?:을|를)[^.]*제\d+(?:[편장절관조항호]|조의\d+|호의\d+|[편장절]의\d+)(?:으로|로)")
_PROVISION = re.compile(r"^(?:제\d+[편장절관조]|\d+(?:의\d+)?\s*\\?\.|[가-하]\s*\\?\.|\d+\)|\(\d+\)|[①-⑳㉑-㉟㊱-㊿]|<\d+>|별표|\[|\|)")
_OWN_NORM = re.compile(r"(?:이|이\s*조례|이\s*법률)\s*(?:법|영|규칙|조례|훈령|예규|고시|규정)?\s*시행|시행\s*당시|종전의|경과조치")


def _sentences_of(line: str) -> list[str]:
    masked = _QUOTED.sub("“Q”", line)
    return [s for s in re.split(r"(?<=다\.)\s*|(?<=생략)\s+(?=\S)|(?<=생 략)\s+(?=\S)", masked) if s.strip()]


def amendment_only(text: str) -> str | None:
    """Detail ("substitution" | "rewrite") when the unit is nothing but amendments of other statutes.

    Requires at least one "… 일부를 다음과 같이 개정한다" header and one instruction. Each sentence has to be
    a header, an instruction or "… 생략"; after "다음과 같이 한다/신설한다" the lines that follow are accepted
    as the new wording only while they look like statute provisions, up to the next header."""
    header = instructions = 0
    rewrite = False          # this amendment block contains a 다음과 같이 instruction
    in_block = False
    for line in (l.strip() for l in (text or "").split("\n")):
        if not line:
            continue
        marked = bool(_MARK.match(line))
        for i, s in enumerate(_sentences_of(line)):
            s = s.strip()
            body = _MARK.sub("", s).strip()
            if not body or _OMIT.fullmatch(s) or _OMIT.fullmatch(body):
                if body:
                    in_block = rewrite = False
                continue
            bare = strip_parens(body).strip()
            if _HEADER.search(bare):
                header += 1
                in_block, rewrite = True, False
                continue
            if not in_block:
                return None
            if _REWRITE.search(bare):
                instructions += 1
                rewrite = True
                continue
            if _SUBST.search(bare) and ("“Q”" in body or _RENUMBER.search(bare)
                                        or ("삭제" in bare[-6:] and _LOCATION.match(bare))):
                instructions += 1
                continue
            # new wording of the amended provision
            if rewrite and (i > 0 or _PROVISION.match(line)) and not (marked and _OWN_NORM.search(body)):
                continue
            return None
    if not (header and instructions):
        return None
    return "rewrite" if re.search(r"다음과\s*같이\s*(?:각각\s*)?(?:한다|하고|하며|신설)", text) else "substitution"


# ---------------------------------------------------------------- plain 준용 forwarding
_REF = re.compile(r"제\d+(?:편|장|절|관|조|항|호)|「[^」]+」|『[^』]+』|별표|전\d?[조항]")
_NOT_PLAIN = re.compile(
    r"다만|이 경우|제외|보되|보고|보며|본다|[“”\"]|하여야|해야|수 있|아니 ?(?:한다|된다)|아니하고|아니하며"
    r"|(?:하|되|으)며[\s,]|(?<![불정관])[하되]고[\s,]|하되|바꾸어|갈음")


def plain_mutatis(sentence: str) -> bool:
    bare = strip_parens(sentence).strip()
    if ending(sentence) != "mutatis" or not _REF.search(bare):
        return False
    # "규정하고 있는" style progressives are rare enough to leave to the model
    if _NOT_PLAIN.search(bare) or bare.count("준용") != 1 or len(clauses(sentence)) != 1:
        return False
    m = mutatis(sentence)
    return bool(m) and not m["substitutions"] and not m["partial"]


def mutatis_forward(article: dict) -> str | None:
    """Detail ("single" | "multi") when the article only forwards other provisions by 준용."""
    nodes = [article, *(article.get("children") or [])]
    if any(c.get("kind") != "paragraph" or c.get("children") for c in nodes[1:]):
        return None                                  # items carry content of their own
    found = [s for n in nodes if not n.get("deleted") and not is_deletion_text(n.get("text") or "")
             for s in sentences(n.get("text") or "")]
    if not found or not all(map(plain_mutatis, found)):
        return None
    return "single" if len(found) == 1 else "multi"


# ---------------------------------------------------------------- all rules
def route(article: dict, section: str, heading_rest: str = "") -> tuple[str, str] | None:
    """(route, detail) for one article dict of lawlean.corpus.parse; None means the model route.
    `section` is "main" or "addenda"; only addenda can be amendment-only."""
    if d := deleted(article, heading_rest):
        return "deleted", d
    if section == "addenda" and (d := amendment_only("\n".join(node_texts(article)))):
        return "amendment_only", d
    if d := mutatis_forward(article):
        return "mutatis_forward", d
    return None
