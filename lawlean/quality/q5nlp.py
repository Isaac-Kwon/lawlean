# SPDX-License-Identifier: Apache-2.0
"""Rule-based and morphological readings of statute sentences, for comparison with sym (PLAN Q5).

No model calls. Everything here is a heuristic over the surface text; disagreements with sym are review
candidates, not errors.

  ending(clause)     deontic class read off the sentence ending (하여야 한다, 할 수 있다, 아니 된다, 본다 …)
  signals(sentence)  condition / exception / override / list markers
  mask(sentence)     sentence skeleton: law names, unit references, numbers and quoted terms replaced
  template(sentence) name of the first hand-written whole-sentence pattern that matches, or None
"""
from __future__ import annotations

import re

_PAREN = re.compile(r"\([^()]*\)|<[^<>]*>|\[[^\[\]]*\]")


def strip_parens(s: str) -> str:
    """Drop parentheticals, innermost first."""
    while True:
        t = _PAREN.sub("", s)
        if t == s:
            return t
        s = t


def _bare(s: str) -> str:
    return re.sub(r"[.\s]+$", "", strip_parens(s))


# first match wins: the more specific ending comes before the general one
ENDINGS: list[tuple[str, re.Pattern]] = [(k, re.compile(p)) for k, p in [
    ("sanction", r"(처한다|부과한다|과한다|과\(科\)한다|몰수한다|추징한다|병과할 수 있다)$"),
    ("prohibition", r"((아니|안)\s?된다|지\s?(아니|않)(하여야|해야)\s?한다|금지한다|금지된다)$"),
    ("may-not-do", r"(아니|않)(할|을|하게 할)\s?수\s?있다$"),                 # permission to refrain
    ("cannot", r"(수\s?없다|지\s?못한다|못\s?한다)$"),
    ("may", r"수\s?있다$"),
    ("obligation", r"(야|어야|아야|여야|해야|줘야|춰야|워야|져야)\s?(한다|된다|하며|함)$"),
    ("deeming", r"((으로|로|것으로)\s?본다|(으로|로)\s?보며|간주한다|간주된다|아니한\s?것으로\s?본다)$"),
    ("presumption", r"추정한다$"),
    ("mutatis", r"(준용한다|준용된다)$"),
    ("delegation", r"(령|규칙|조례|고시|훈령|예규)(으?로|에서)\s?(이를\s)?정(한다|하는 바에 따른다)$"),
    ("definition", r"(말한다|뜻한다|라 한다)$"),
    ("follows", r"(에 따른다|의한다|에 의한다|바에 따른다|예에 따른다)$"),
    ("amount", r"(으?로 한다)$"),
    ("negation", r"(지\s?(아니|않)(는)?한다|아니다|지\s?아니하다)$"),
    ("organ", r"(둔다|둘 수 있다|설치한다|구성한다|설립한다)$"),
    ("plain-act", r"[가-힣](한다|된다|는다|진다|른다|린다|운다|킨다|룬다|춘다|낸다|준다|온다|간다|선다|인다|힌다|쓴다|뜬다)$"),
    ("state", r"(있다|없다|같다|이다|하다|[가-힣]다)$"),
]]


def ending(clause: str) -> str:
    c = _bare(clause)
    if not c.endswith("다"):
        if c.endswith(("것", "함", "음", "할 것")):
            return "nominal"
        return "fragment"
    for k, rx in ENDINGS:
        if rx.search(c):
            return k
    return "state"


# endings that state a deontic type by themselves → sym outcomes that agree with it
EXPECTED = {
    "obligation": {"obligation"},
    "prohibition": {"prohibition"},
    "cannot": {"prohibition"},
    "may": {"permission", "power", "right"},
    "may-not-do": {"permission", "power", "right", "exemption"},
    "deeming": {"deeming"},
    "presumption": {"presumption"},
    "sanction": {"sanction"},
}

SIGNALS = {
    "condition": re.compile(r"(경우(에는|에도|에|로서|로|라도)?(?=[\s,])|[할한될된는을은인닌던]\s때(에는|에도|에)?(?=[\s,])|[하되않있없]면(?=[\s,]))"),
    "proviso": re.compile(r"(^|\s)다만,"),
    "exception": re.compile(r"(을|를|은|는)\s?제외(한다|하고|하며|한|하되)|[이가]\s?아닌\s|외에는"),
    "override": re.compile(r"불구하고"),
    "list": re.compile(r"(다음\s)?각\s(호|목)"),
}


def signals(sentence: str) -> set[str]:
    s = strip_parens(sentence)
    found = {k for k, rx in SIGNALS.items() if rx.search(s)}
    # "(…는 제외한다)" sits inside parentheses and still narrows the rule
    if re.search(r"\([^()]*(은|는|을|를)\s?제외(한다|하며|하고)", sentence):
        found.add("exception")
    return found


_MASKS = [
    (re.compile(r"「[^」]*」"), "「L」"),
    (re.compile(r"[“\"][^”\"]*[”\"]"), "“T”"),
    (re.compile(r"제\d+(조의\d+|조|항|호의\d+|호|장|절|편|관|목)(의\d+)?"), "@"),
    (re.compile(r"(?<![가-힣])[가-하]목"), "@"),
    (re.compile(r"@(\s?(부터|까지|,|ㆍ|및|또는|의)?\s?@)+((부터|까지))?"), "@"),
    (re.compile(r"\d[\d,.]*\s?(억|만|천|백)*"), "#"),
    (re.compile(r"\s+"), " "),
]


def mask(sentence: str) -> str:
    s = strip_parens(sentence)
    for rx, repl in _MASKS:
        s = rx.sub(repl, s)
    return s.strip().rstrip(".")


# whole-sentence patterns (on the masked sentence) whose formal reading could be produced by code alone,
# given the unit references resolved by stage 02. The captured slots are free text.
TEMPLATES: list[tuple[str, re.Pattern]] = [(k, re.compile(p)) for k, p in [
    ("purpose", r"^이 (법|영|규칙|훈령|예규|규정|고시)은 .{2,600}(목적으로 한다|규정함을 목적으로 한다)$"),
    ("definition", r"^“T”(이)?(란|라 함은|이라 함은) .{2,600}(말한다|뜻한다)$"),
    ("definition-list-head", r"^이 (법|영|규칙|규정)에서 (사용하는 )?(용어의 (뜻|정의)은?는? )?.{0,80}다음과 같다$"),
    ("list-head", r"^[^.]{0,200}다음(과| 각 (호|목)(의 어느 하나)?와) 같다$"),
    ("delegated-detail", r"^[^.]{2,300}(에 (관하여 |관한 |대하여 )?필요한 (사항|세부(적인)? ?사항)|의 (범위|기준|방법|절차|구성|운영|조직)[^.]{0,120}?)(은|는) .{0,80}(령|규칙|조례|고시)으?로 정한다$"),
    ("mutatis", r"^[^.]{2,300}(에 관하여는|에 대하여는|의 [^.]{1,40}?에는|에는) [^.]{0,200}(@|「L」)[^.]{0,120}(을|를) 준용한다$"),
    ("apply-other", r"^[^.]{2,300}(에 관하여는|에 대하여는) [^.]{0,200}(「L」|@)[^.]{0,120}(에 따른다|을 적용한다|를 적용한다)$"),
    ("penal-deeming", r"^[^.]{2,300}은 「L」[^.]{0,80}(벌칙|규정)[^.]{0,80}(적용할 때에는|적용에 있어서는) 공무원으로 본다$"),
    ("penalty", r"^[^.]{2,400}(자|법인|사람)(는|은) #년 이하의 (징역|금고)[^.]{0,60}(벌금)?에 처한다$"),
    ("fine", r"^[^.]{2,400}(자|법인|사람)(에게는|는) #원 이하의 (과태료|벌금)(를|을|에) (부과한다|처한다)$"),
    ("fine-collect", r"^@에 따른 과태료는 [^.]{0,200}부과ㆍ?징수한다$"),
    ("attempt", r"^@[^.]{0,60}미수범은 처벌한다$"),
    ("organ-head", r"^[^.]{2,200}(을|를) 위하여 [^.]{0,120}(위원회|심의회)(\s)?(를|을) (둔다|둘 수 있다)$"),
    ("term-of-office", r"^[^.]{0,80}(위원|임원|이사|감사|위원장)[^.]{0,40}임기는 #년으로 (하며|하되|한다)[^.]{0,100}$"),
    ("chair-duty", r"^위원장은 위원회를 대표하(고|며)[^.]{0,60}(총괄한다|통할한다)$"),
    ("deleted", r"^삭제"),
]]


def template(sentence: str) -> str | None:
    m = mask(sentence)
    if m.startswith("다만") or m.startswith("이 경우"):
        return None
    for k, rx in TEMPLATES:
        if rx.search(m):
            return k
    return None


# words that are not an actor or a thing by themselves
PRONOUNS = {"이", "그", "이를", "그것", "이것", "각각"}
NON_ACTOR = {"사항", "경우", "때", "것", "기간", "금액", "방법", "절차", "권리", "의무", "업무", "행위", "사무"}
_GENERIC_ACTOR = ("자", "사람")


def compact(s: str) -> str:
    """Letters only, without ㆍ and the genitive 의: "시ㆍ도지사" = "시도지사", "수사기관의 장" = "수사기관장"."""
    return re.sub(r"[^가-힣A-Za-z0-9]", "", re.sub(r"의(?=\s)", "", s).replace("ㆍ", "").replace("·", ""))


def head_noun(phrase: str) -> str:
    """Head of a noun phrase: the last word; the last two when it is one syllable (…의 장). "등", amounts
    ("X의 100분의 50") and shares ("X의 전부 또는 일부") are cut off first. "" for pronouns."""
    p = strip_parens(phrase).strip(" ,「」“”\"")
    p = re.sub(r"의?\s?(전부 또는 일부|일부|전부|100분의 \d+.*)$", "", p)
    p = re.sub(r"\s?등$", "", p)
    w = [x.strip("「」“”\",") for x in p.split()]
    if not w or w[-1] in PRONOUNS:
        return ""
    if len(w[-1]) == 1 and len(w) > 1 and w[-1] not in _GENERIC_ACTOR:
        return " ".join(w[-2:])
    return w[-1]


def same_referent(noun: str, names: list[str]) -> bool:
    """Loose match of a text noun against sym predicate names / phrases: substring either way or the same
    two-syllable tail (보호위원회 / 위원회). A bare 자 / 사람 matches any name of a person ("…자", "…사람")."""
    n = compact(noun)
    if not n:
        return False
    for x in names:
        m = compact(x)
        if not m:
            continue
        if n == m or (len(n) >= 2 and len(m) >= 2 and (n in m or m in n or n[-2:] == m[-2:])):
            return True
        if n in _GENERIC_ACTOR and re.search(r"(자|사람|인)$", m):
            return True
    return False
