"""Rule-based extraction of references, delegations, 준용 and defined terms from Korean statute text (regular expressions only, reproducible). The LLM later reviews only what is flagged ambiguous.

[한국어]
조문 텍스트에서 참조·위임·준용·정의어를 뽑는 규칙 기반 추출기.

LLM 없이 정규식만으로 처리한다(재현 가능, 빠름). LLM 단계는 이 결과를 입력으로 받아
'애매함' 플래그가 붙은 것만 다시 판단한다.

처리하는 참조 형식 (관찰 빈도순):
  「개인정보 보호법」 제2조제1호         외부 법령 (법령명 정규화 후 법령ID 로 해소)
  같은 법 제5조                          직전 외부 법령
  법 제7조 / 영 제3조                     시행령→모법, 시행규칙→시행령
  이 법 / 이 영 / 이 규칙                 현재 법령
  제3조제2항 / 제2항 / 제1호 / 가목        현재 법령 내부 (빠진 상위는 현재 위치로 보충)
  같은 조 제2항 / 같은 항 제1호           직전에 언급된 조/항
  제3조, 제5조 및 제7조                   나열: 앞 항목의 법령을 이어받음
  제3조부터 제7조까지                     범위: 양 끝만 기록 + range 플래그
  전조 / 전항 / 전2조 / 전호              상대 참조 (구법 문체)
위임:  대통령령/총리령/○○부령/○○규칙/조례 으로(로) 정하는|정한다|정할;  ○○장관이 정하여 고시(공고)하는
준용:  ... 을(를) 준용한다
정의:  "X"란 ... 말한다  /  (이하 [이 조에서] "X"라 한다)
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any, Iterator

from lawlean.corpus.ids import MOK_ORDER, make_uid, law_uid

Q = r"[\"“”']"  # 따옴표 변형

MOK_END = r"(?=부터|까지|의|에|은|는|을|를|과|와|및|또는|\s|[,ㆍ.()]|$)"   # not "다목적"
# 한 개의 '참조 덩어리' : [법령지시어] 제N조(의M) 제N항 제N호(의M) 가목  (일부 생략 가능)
RE_REF = re.compile(
    r"(?=「|(?<![가-힣])[" + MOK_ORDER + r"]목" + MOK_END + r"|같은\s*[법조항호영규]|동\s*[법령영규]|전\d?조제|이\s*(?:법|영|규칙)|법\s|영\s|제\d)"
    r"(?:(?P<ext>「(?P<lawname>[^」]{1,120})」)\s*(?:\(이하[^()]{0,40}\)\s*)?"
    r"|(?P<same>(?:같은|(?<![가-힣])동)\s*법(?:률(?!\s*제\d+호))?)(?:\s*(?P<samesub>시행령|시행규칙))?\s*"
    r"|(?:같은|(?<![가-힣])동)\s*(?P<sametype>영|령|규칙)\s*(?=제\d)"
    # not the particle of "…한다)이 법 제4조", where "법" is the parent statute
    r"|(?<![가-힣)\]」』”’])(?<![가-힣)\]]\")(?P<this>이\s*(?:법(?:률(?!\s*제\d+호))?|영|규칙))\s*"
    r"|(?<![가-힣」])(?P<parent>법|영)\s+"
    r"|(?P<samearticle>같은\s*조)\s*"
    r"|(?P<relart>전(?P<reln>\d?)조)(?=제)"
    r"|(?P<sameparagraph>같은\s*항)\s*"
    r"|(?P<sameitem>같은\s*호)\s*"
    r")?"
    r"(?:제\d+편)?(?:제\d+장)?(?:제\d+절)?(?:제\d+관)?\s*"
    r"(?P<chain>"
    r"(?:제(?P<a>\d+)조(?:의(?P<ab>\d+))?)?"
    r"(?:\s*제(?P<p>\d+)항)?"
    r"(?:\s*제(?P<i>\d+)호(?:의(?P<ib>\d+))?)?"
    r"(?:\s*(?P<s>[" + MOK_ORDER + r"])목)?"
    r")"
)
def _law_type(name: str) -> str | None:
    """Which of "같은 영" / "같은 규칙" a cited law name can be the antecedent of."""
    if name.endswith(("령", "규정", "직제")):
        return "영"
    return "규칙" if name.endswith("규칙") else None


RE_REL = re.compile(r"(?<![가-힣])전(?P<n>\d?)(?P<k>조|항|호)(?!치|정|건|사|직|성|합|달|례|약|명|작|화|목|각|목)")  # not "안전조치", "완전항"
RE_DELEG = re.compile(                      # "…이 정하는" is the older wording of "…으로 정하는"
    r"(?P<who>대통령령|총리령|[가-힣]{1,15}부령|[가-힣]{1,20}규칙|조례|정관|고시)"
    r"(?:(?:으로|로)|(?<=령)(?:이|에서)|(?<=조례)(?:가|에서)|(?<=정관)(?:이|에서)|(?<=위원회규칙)(?:이|에서)|(?<=법원규칙)(?:이|에서))"
    r"\s*(?:따로\s*|별도로\s*)?(?:정하|정한|정할|정함|정해)")
# "○○부장관이 정하여 고시하는 기준": a delegation to a notice of that authority, with no instrument word of its own
# (issuer "행정기관의 장", "국토교통부 장관", "위원회": the word before only when it names whose head it is)
RE_NOTICE_DELEG = re.compile(r"(?P<issuer>[가-힣]+의\s*장|(?:[가-힣]+(?:부|처|청)\s)?[가-힣]*"
                             r"(?:장관|청장|처장|위원회|위원장|원장|본부장|총장|장))\s*(?:이|가)\s*"
                             r"(?:따로\s*|별도로\s*|미리\s*)?(?:정하여|정해)\s*(?P<form>고시|공고)")
# '별표 1 제4호', '별지 제2호서식', '법률 제20427호', '대통령령 제123호' 는 조문 참조가 아님
RE_NOT_REF_BEFORE = re.compile(r"(?:별지|별표\s*\d*(?:의\d+)?|같은\s*표|법률|[가-힣]령|규칙|고시|훈령|조약|협정|협약|공포번호)\s*$")
RE_NOT_REF_AFTER = re.compile(r"^\s*서식")
RE_AMONG = re.compile(r"^[^.,;「」제]{0,25}\s중\s*$")  # '「형법」 제2편제30장 협박의 죄 중 제283조'
# '법 제5조에서 "대통령령으로 정하는 …"이란': the phrase repeats the cited provision's words
RE_RESTATE = re.compile(r"(?:법|영|규칙|「[^」]{1,60}」)\s*제\d+조(?:의\d+)?(?:제\d+항)?(?:제\d+호(?:의\d+)?)?(?:[가-힣]목)?"
                        r"[^.。]{0,30}?(?:에서|에\s*따라|에\s*따른|본문에서|단서에서|각\s*호\s*외의\s*부분[^.]{0,10}에서)\s*[\"“'‘]?\s*$")
RE_ATTACH = re.compile(r"별표\s*(?P<n>\d+)(?:의(?P<b>\d+))?|별지\s*제(?P<f>\d+)호(?:의(?P<fb>\d+))?\s*서식")
RE_MUTATIS = re.compile(r"준용한다|준용하지\s*아니한다")
RE_DEF_MAIN = re.compile(Q + r"(?P<term>[^\"“”']{1,60})" + Q + r"\s*(?:이)?란\s")
RE_DEF_ABBR = re.compile(
    r"\(이하\s*(?:(?P<scope>이\s*(?:조|항|호|장|절|관|편|목|법|영|규칙))에서\s*)?(?:[^()\"“”]{0,40}?)"
    + Q + r"(?P<term>[^\"“”']{1,60})" + Q + r"\s*(?:이)?라\s*한다\)")
RE_LIST_SEP = re.compile(r"^(?:\s*(?:,|ㆍ|및|또는|와|과|이나|나|부터|까지|내지|에서|각각|중|\(|\)|\([^()]{0,30}\)"
                         r"|본문|단서|전단|후단|각\s*[호목]|외의|부분|의\s*규정)\s*)+$")
RE_CLAUSE = re.compile(r"^(?!.*죄).*?(?:에\s*따[라른]|하는|되는|된\s|할\s)", re.S)    # a new clause, so "… 중" opens no list
RE_DIVISION_WORD = re.compile(r"제\d+[편장절관]")
LEVELS = ["article", "paragraph", "item", "subitem"]

SCOPE_MAP = {"조": "article", "항": "paragraph", "호": "item", "목": "subitem",
             "장": "division", "절": "division", "관": "division", "편": "division",
             "법": "law", "영": "law", "규칙": "law"}


@dataclass
class Ctx:
    """참조 해소에 필요한 현재 위치."""
    law_id: str
    parent_law_id: str | None          # 시행령이면 모법, 시행규칙이면 시행령
    root_law_id: str | None            # 시행규칙에서 '법' 이 가리키는 모법
    article: tuple[int, int]
    paragraph: int | None = None
    item: tuple[int, int] | None = None
    is_rule: bool = False              # 시행규칙 여부 ('법'=root, '영'=parent)
    aliases: dict = field(default_factory=dict)  # 문서 안 약칭 선언: {"법": id, "영": id, "약칭법": id}
    articles: list = field(default_factory=list)  # the law's (num, branch) in order, so 전조 counts 의M articles

    def previous_article(self, n: int = 1) -> tuple[int, int]:
        """The n-th article before the current one; by number when the law's order is not given."""
        if self.article in self.articles:
            return self.articles[max(0, self.articles.index(self.article) - n)]
        return max(1, self.article[0] - n), 0


@dataclass
class Ref:
    kind: str                         # ref | delegation | mutatis
    surface: str
    start: int
    via: str = ""                     # ext | same_law | parent | this | internal | same_article | relative ...
    law_name: str | None = None
    law_id: str | None = None         # 해소된 법령ID (외부명이 미해소면 None)
    parts: list[tuple[str, int, int]] = field(default_factory=list)
    range_end: bool = False
    ambiguous: bool = False
    extra: dict[str, Any] = field(default_factory=dict)

    def target_uid(self) -> str | None:
        if not self.law_id:
            return None
        return make_uid(self.law_id, self.parts) if self.parts else law_uid(self.law_id)


def _strip_parens(text: str) -> str:
    """`text` without its balanced parentheticals; an unmatched "(" or ")" stays."""
    out: list[str] = []
    opens: list[int] = []
    for ch in text:
        if ch == "(":
            opens.append(len(out))
            out.append(ch)
        elif ch == ")" and opens:
            del out[opens.pop():]
        else:
            out.append(ch)
    return "".join(out)


def _name_before(head: str, names: list[str]) -> str | None:
    """The declared short name standing right before a citation, as a word of its own."""
    head = head.rstrip()
    for name in names:
        if head.endswith(name) and not (len(head) > len(name) and "가" <= head[-len(name) - 1] <= "힣"):
            return name
    return None


# "…로 정하도록 한 사항": names a delegation made elsewhere (special-province acts hand it to an ordinance)
RE_MENTIONED = re.compile(r"^[가-힣]{0,3}?도록\s*(?:한|하고\s*있는|규정한|되어\s*있는)\s*사항")


def _restates(text: str, start: int) -> bool:
    """The phrase at `start` is inside quotation marks or follows the citation of the provision it repeats."""
    before = text[:start]
    opened = sum(before.count(c) for c in "“‘") > sum(before.count(c) for c in "”’")
    plain = before.count('"') + before.count("'")
    return opened or plain % 2 == 1 or bool(RE_RESTATE.search(before[-90:]))


def iter_refs(text: str, ctx: Ctx, resolve_name) -> Iterator[Ref]:
    """text 안의 참조를 순서대로 산출. resolve_name(법령명)->법령ID|None."""
    last_ext: tuple[str | None, str | None] = (None, None)   # (이름, id) — '같은 법'
    # '같은 법' 은 보통 조문 번호와 함께 인용된 직전 법령을 가리킨다. 번호 없이 이름만 나온 법령
    # (「채무자 회생 및 파산에 관한 법률」에 따라)은 건너뛴다. "same law" = last law cited with an article.
    last_ext_chained: tuple[str | None, str | None] = (None, None)
    last_typed: dict[str, tuple[str | None, str | None]] = {}  # "같은 영" / "같은 규칙"
    last_parts: list[tuple[str, int, int]] = []
    last_law: tuple[str | None, str | None] = (None, ctx.law_id)
    list_law: tuple[str | None, str | None, str] | None = None  # 나열 이어받기
    list_parts: list[tuple[str, int, int]] = []   # parts a following list member completes itself from
    prev_end = -10
    skipping = False
    outer: list[tuple] = []     # list state at each open "(", taken up again after its ")"
    scanned = 0
    short_names = sorted((k for k in ctx.aliases if len(k) > 1), key=len, reverse=True)

    for m in RE_REF.finditer(text):
        g = m.groupdict()
        has_chain = any(g[k] for k in ("a", "p", "i", "s"))
        for ch in text[scanned:m.start()]:
            if ch == "(":
                outer.append((prev_end, list_law, list_parts, skipping))
            elif ch == ")" and outer:
                prev_end, list_law, list_parts, skipping = outer.pop()
        scanned = max(scanned, m.start())
        # "법 제4장(제22조부터 …" names the law of what follows without citing an article itself
        heading = not has_chain and not g["ext"] and bool(g["parent"] or g["this"] or g["same"] or g["sametype"]) \
            and bool(RE_DIVISION_WORD.search(m.group(0)))
        if not has_chain and not (g["ext"] or heading):
            continue
        gap = text[prev_end:m.start()] if prev_end >= 0 else ""
        between = _strip_parens(gap)
        # "제16조(제목)제2항": only a parenthetical stands between
        in_list = prev_end >= 0 and (bool(RE_LIST_SEP.match(between)) or (not between.strip() and ")" in gap)
                                     or bool(RE_AMONG.match(between) and not RE_CLAUSE.search(between)))
        is_range_end = in_list and ("부터" in between or "내지" in between)

        before = text[max(0, m.start() - 12):m.start()]
        lawless = not any(g[k] for k in ("ext", "same", "sametype", "this", "parent", "samearticle",
                                          "sameparagraph", "sameitem", "relart"))
        short = _name_before(text[:m.start()], short_names) if lawless and (g["a"] or g["p"]) else None
        if RE_NOT_REF_AFTER.match(text[m.end():m.end() + 6]) \
                or (short is None and (RE_NOT_REF_BEFORE.search(before) or (in_list and skipping))):
            prev_end, skipping = m.end(), True
            continue
        skipping = False  # 별지 서식/별표 번호는 조문 참조가 아님 (RE_ATTACH 로 따로 수집)
        r = Ref("ref", m.group(0).strip(), m.start())
        # 1) 어느 법령인가
        if g["ext"]:
            name = g["lawname"].strip()
            r.via, r.law_name, r.law_id = "ext", name, resolve_name(name)
            last_ext = (name, r.law_id)
            if has_chain:
                last_ext_chained = (name, r.law_id)
            if kind := _law_type(name):
                last_typed[kind] = (name, r.law_id)
        elif g["same"]:
            ante = last_ext_chained if last_ext_chained[0] else last_ext
            r.via, r.law_name, r.law_id = "same_law", ante[0], ante[1]
            r.ambiguous = ante[0] is None
            if ante != last_ext and last_ext[0]:
                r.extra["same_law_alt"] = last_ext[0]  # a later bare law name also precedes it
            last_ext = ante
            if g["samesub"] and last_ext[0]:
                # 「X법」 … 같은 법 시행령 제N조  → 'X법 시행령'
                r.law_name = re.sub(r"\s*(시행령|시행규칙)$", "", last_ext[0]) + " " + g["samesub"]
                r.law_id = resolve_name(r.law_name)
                last_typed[_law_type(r.law_name)] = (r.law_name, r.law_id)
        elif g["sametype"]:
            kind = "규칙" if g["sametype"] == "규칙" else "영"
            r.via = "same_law"
            r.law_name, r.law_id = last_typed.get(kind, (None, None))
            r.ambiguous = r.law_id is None
        elif g["this"]:
            r.via, r.law_id = "this", ctx.law_id
            if g["this"].endswith(("영", "규칙")):
                last_typed["영" if g["this"].endswith("영") else "규칙"] = (None, ctx.law_id)
        elif g["parent"]:
            word = g["parent"]
            if word in ctx.aliases:
                r.law_id = ctx.aliases[word]
            elif ctx.is_rule:
                r.law_id = ctx.root_law_id if word == "법" else ctx.parent_law_id
            else:
                r.law_id = ctx.parent_law_id if word == "법" else None
            r.via = "parent"
            r.ambiguous = r.law_id is None
            if word == "영":
                last_typed["영"] = (None, r.law_id)
        elif short is not None:
            r.law_name, r.law_id, r.via = short, ctx.aliases[short], "alias"
        elif in_list and list_law is not None:
            r.law_name, r.law_id, r.via = list_law[0], list_law[1], list_law[2] + "+list"
        else:
            r.via, r.law_id = "internal", ctx.law_id

        # 2) 조/항/호/목 경로. 빠진 상위 단위는 (나열이면) 직전 참조, (내부면) 현재 위치로 보충
        explicit: list[tuple[str, int, int]] = []
        if g["samearticle"] or g["sameparagraph"] or g["sameitem"]:
            keep = 1 if g["samearticle"] else 2 if g["sameparagraph"] else 3
            if last_parts:
                explicit = [x for x in last_parts if x[0] in LEVELS[:keep]]
            else:
                r.ambiguous = True
            if r.via == "internal":
                r.via = "same_article" if g["samearticle"] else "same_paragraph" if g["sameparagraph"] \
                    else "same_item"
                r.law_name, r.law_id = last_law
        if g["relart"]:
            n = int(g["reln"] or 1)
            explicit.append(("article", *ctx.previous_article(n)))
            r.via = "relative"
            r.ambiguous = (ctx.article[1] != 0 and not ctx.articles) or n > 1
        if g["a"]:
            explicit.append(("article", int(g["a"]), int(g["ab"] or 0)))
        if g["p"]:
            explicit.append(("paragraph", int(g["p"]), 0))
        if g["i"]:
            explicit.append(("item", int(g["i"]), int(g["ib"] or 0)))
        if g["s"]:
            explicit.append(("subitem", MOK_ORDER.index(g["s"]) + 1, 0))
        parts = explicit
        if explicit and explicit[0][0] != "article":
            top = LEVELS.index(explicit[0][0])
            internal = r.law_id == ctx.law_id and r.via.split("+")[0] in (
                "internal", "this", "same_article", "same_paragraph", "same_item")
            if in_list and list_parts:
                prefix = [x for x in list_parts if LEVELS.index(x[0]) < top]
            elif internal:
                cur = [("article", *ctx.article)]
                if ctx.paragraph:
                    cur.append(("paragraph", ctx.paragraph, 0))
                if ctx.item:
                    cur.append(("item", *ctx.item))
                prefix = [x for x in cur if LEVELS.index(x[0]) < top]
            else:
                prefix = []
                r.ambiguous = True
            parts = prefix + explicit
        if not (g["a"] or g["p"] or g["i"]) and g["s"] and not any(x[0] == "item" for x in parts):
            continue  # a bare 목 with no 호 to hang from
        r.parts = parts
        r.range_end = is_range_end

        if parts:
            last_parts = list_parts = parts
            last_law = (r.law_name, r.law_id)
        list_law = (r.law_name, r.law_id, r.via.split("+")[0])
        prev_end = m.end()
        if not heading:
            yield r

    for m in RE_REL.finditer(text):
        if m.group("k") == "조" and text.startswith("제", m.end()):
            continue  # '전조제1항' 은 위에서 처리
        n = int(m.group("n") or 1)
        k = m.group("k")
        r = Ref("ref", m.group(0), m.start(), via="relative", law_id=ctx.law_id, extra={"relative": k, "n": n})
        art = ctx.article
        if k == "조":
            # 전조 = 바로 앞 조 (가지조문 무시: 근사). 전2조 = 앞 두 조 → 범위로 표시
            r.parts = [("article", *ctx.previous_article(n))]
            r.ambiguous = (art[1] != 0 and not ctx.articles) or n > 1
        elif k == "항" and ctx.paragraph:
            r.parts = [("article", *art), ("paragraph", max(1, ctx.paragraph - n), 0)]
            r.ambiguous = n > 1
        elif k == "호" and ctx.item:
            r.parts = [("article", *art)] + ([("paragraph", ctx.paragraph, 0)] if ctx.paragraph else []) + \
                      [("item", max(1, ctx.item[0] - n), 0)]
            r.ambiguous = n > 1
        else:
            r.ambiguous = True
        yield r

    for m in RE_DELEG.finditer(text):
        yield Ref("delegation", m.group(0), m.start(), via="delegation",
                  extra={"to": m.group("who"), "restates": _restates(text, m.start()),
                         "mentions": bool(RE_MENTIONED.match(text[m.end():]))})
    for m in RE_NOTICE_DELEG.finditer(text):
        yield Ref("delegation", m.group(0), m.start(), via="delegation_notice",
                  extra={"to": m.group("form"), "issuer": m.group("issuer"), "restates": _restates(text, m.start()),
                         "mentions": bool(RE_MENTIONED.match(text[m.end():]))})
    for m in RE_ATTACH.finditer(text):
        yield Ref("attachment", m.group(0), m.start(), via="attachment", law_id=ctx.law_id,
                  extra={"table": m.group("n"), "form": m.group("f")})
    for m in RE_MUTATIS.finditer(text):
        yield Ref("mutatis", m.group(0), m.start(), via="mutatis",
                  extra={"negated": "아니한다" in m.group(0)})


def iter_definitions(text: str) -> Iterator[dict[str, Any]]:
    for m in RE_DEF_MAIN.finditer(text):
        # "X"란 ... 말한다 — 정의문. 정의 본문은 해당 호/항 텍스트 전체로 둔다.
        yield {"term": m.group("term").strip(), "form": "main", "start": m.start(), "scope_hint": None}
    for m in RE_DEF_ABBR.finditer(text):
        sc = m.group("scope")
        yield {"term": m.group("term").strip(), "form": "abbr", "start": m.start(),
               "scope_hint": SCOPE_MAP.get(sc.replace("이", "").strip()) if sc else None}


RE_ALIAS_DECL = re.compile(
    r"「(?P<full>[^」]{1,120})」\s*(?:\([^()]{0,60}\)\s*)?\(이하\s*(?:이\s*[가-힣]{1,3}에서\s*)?"
    + Q + r"(?P<short>[^\"“”']{1,30})" + Q + r"\s*(?:이)?라\s*한다\)")


def scan_aliases(full_text: str) -> dict[str, str]:
    """문서 전체에서 「정식명」(이하 "약칭"이라 한다) 선언을 모은다. 반환 {약칭: 정식명}."""
    return {m.group("short").strip(): m.group("full").strip() for m in RE_ALIAS_DECL.finditer(full_text)}


RE_SHORT_DECL = re.compile(
    r"「(?P<full>[^」]{1,120})」\s*(?:\([^()]{0,60}\)\s*)?\((?:[^()「」]|\([^()]*\))*?이하\s*"
    r"(?P<scope>이\s*[가-힣]{1,3}에서\s*)?" + Q + r"(?P<short>[^\"“”']{1,30})" + Q + r"\s*(?:이)?라\s*한다")


def declared_names(text: str) -> list[tuple[str, str, bool]]:
    """[(short name, full name, only within this article or less)] declared as 「full」(이하 "short"이라 한다)."""
    return [(m.group("short").strip(), m.group("full").strip(),
             bool(m.group("scope")) and m.group("scope").split()[-1][:-2] in ("조", "항", "호", "목"))
            for m in RE_SHORT_DECL.finditer(text)]


def expand_aliases(text: str, aliases: dict[str, str]) -> str:
    """'공공데이터법 제3조' 처럼 약칭 + 조문번호를 「정식명」 제3조 로 바꿔 추출기가 알아보게 한다.
    '법'/'영'/'규칙' 한 글자 약칭은 Ctx.aliases 로 처리하므로 여기서는 2글자 이상만."""
    for short, full in sorted(aliases.items(), key=lambda kv: -len(kv[0])):
        if len(short) < 2 or short in ("시행령", "시행규칙", "대통령령"):
            continue
        text = re.sub(r"(?<![가-힣」])" + re.escape(short) + r"(?=\s*제\d)", "「" + full + "」", text)
    return text
