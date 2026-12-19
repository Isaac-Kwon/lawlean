# SPDX-License-Identifier: Apache-2.0
"""Parse a legalize-kr statute Markdown file into a structured dict (frontmatter, divisions, articles, paragraphs, items, sub-items, 부칙).

[한국어]
legalize-kr 법령 Markdown → 구조화 dict.

legalize-kr 파일 형식(2026-12 기준 관찰, 바뀔 수 있음):
  - YAML frontmatter (제목, 법령ID, 법령MST, 법령구분, 시행일자, 상태 ...)
  - 구획 제목: '# 제1편', '## 제1장', '### 제1절', '#### 제1관'  (# 개수가 아니라 키워드로 판별)
  - 조문 제목: '##### 제14조의2 (특정후견의 심판)'  /  제목 없는 조문은 삭제된 조문인 경우가 많다
  - 항: '**①** 본문'   (16항 이상은 '**<16>**')
  - 호: 2칸 들여쓰기 '  1\\. ' / '  1의2\\. ' (역슬래시 없는 변형 존재)
  - 목: 4칸 들여쓰기 '    가\\. ' (2칸 변형 존재)
  - 그 아래(1), (1) 등은 목의 하위 텍스트로 붙인다.
  - '## 부칙' 이후는 부칙. 부칙 블록은 '부칙 <제N호,YYYY.M.D>' 로 시작.
  - 개정 표지: '<개정 2014.3.24, 2020.2.4>', '<신설 ...>', '삭제 <2016.2.3>'
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict
from pathlib import Path
from typing import Any

import yaml

CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳㉑㉒㉓㉔㉕㉖㉗㉘㉙㉚㉛㉜㉝㉞㉟㊱㊲㊳㊴㊵㊶㊷㊸㊹㊺㊻㊼㊽㊾㊿"
MOK_ORDER = "가나다라마바사아자차카타파하"

RE_DIVISION = re.compile(r"^#{1,4}\s+제(\d+)(?:의(\d+))?(편|장|절|관)\s*(.*)$")
RE_ARTICLE = re.compile(r"^#####\s+제(\d+)조(?:의(\d+))?\s*(?:\((.*)\))?\s*(.*)$")
# Bold sub-headings that legalize-kr renders between articles ("**제2항 재판상 파양 <개정 2012.2.10>**",
# "**제2속 터널 지보공**"). They are headings of the next article group, not text of the article above (XK19).
RE_BOLD_HEADING = re.compile(r"^\s*\*\*제(\d+)(?:의(\d+))?(편|장|절|관|항|속)\s+(.*?)\*\*\s*$")
RE_BUCHIK_HEAD = re.compile(r"^#{1,4}\s+부칙\s*$")
RE_PARA = re.compile(r"^\s{0,4}(?:\*\*)?(?:([" + CIRCLED + r"])|<(\d+)>)(?:\*\*)?\s*(.*)$")
RE_ITEM = re.compile(r"^ {1,3}(\d+)(?:의(\d+))?\\?\.\s*(.*)$")
RE_SUBITEM = re.compile(r"^ {2,5}([" + MOK_ORDER + r"])(?:의(\d+))?\\?\.\s*(.*)$")
RE_TAG = re.compile(r"<(개정|신설|전문개정|본조신설|제목개정|종전[^>]*?|단서 생략)[^>]*>")
RE_DELETED = re.compile(r"^삭제\s*(<[^>]*>)?\s*$")
RE_BUCHIK_BLOCK = re.compile(r"^부칙(?:\(([^)]*)\))?\s*<([^>]*)>\s*$")


@dataclass
class Node:
    """조/항/호/목 공통 노드."""
    kind: str                 # article | paragraph | item | subitem
    num: int                  # 본번호 (목은 가=1, 나=2 ...)
    branch: int = 0           # 가지번호 (제14조의2 -> 2, 1의2호 -> 2)
    label: str = ""           # 원문 표기 (제14조의2, ①, 1의2, 가)
    title: str = ""           # 조문 제목
    text: str = ""            # 본문(개정 표지 제거)
    raw: str = ""             # 원문(개정 표지 포함)
    deleted: bool = False
    tags: list[str] = field(default_factory=list)  # 개정/신설 표지 원문
    children: list["Node"] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        return d


def _clean(text: str) -> tuple[str, list[str]]:
    tags = [m.group(0) for m in RE_TAG.finditer(text)]
    cleaned = RE_TAG.sub("", text)
    cleaned = cleaned.replace("\\.", ".").strip()
    return re.sub(r"\s+", " ", cleaned), tags


def split_frontmatter(src: str) -> tuple[dict[str, Any], str]:
    if src.startswith("---"):
        end = src.find("\n---", 3)
        if end != -1:
            meta = yaml.safe_load(src[3:end]) or {}
            return meta, src[end + 4:]
    return {}, src


def article_label(num: int, branch: int) -> str:
    return f"제{num}조" + (f"의{branch}" if branch else "")


def parse_text(src: str) -> dict[str, Any]:
    meta, body = split_frontmatter(src)
    lines = body.splitlines()

    divisions: list[dict[str, Any]] = []   # 편장절관 경로 스택
    cur_path: dict[str, str] = {}
    articles: list[Node] = []
    buchik_lines: list[str] = []

    art: Node | None = None
    para: Node | None = None
    item: Node | None = None
    sub: Node | None = None
    in_buchik = False
    title_seen = False
    preamble: list[str] = []   # 첫 조문 이전 본문 (조문 없는 고시 등)

    def target() -> Node | None:
        return sub or item or para or art

    def append_text(node: Node, line: str) -> None:
        node.raw = (node.raw + "\n" + line).strip() if node.raw else line.strip()

    for line in lines:
        if in_buchik:
            buchik_lines.append(line)
            continue
        if not line.strip():
            continue
        if RE_BUCHIK_HEAD.match(line):
            in_buchik = True
            continue
        m = RE_DIVISION.match(line)
        if m:
            level = m.group(3)
            label = f"제{m.group(1)}" + (f"의{m.group(2)}" if m.group(2) else "") + level
            name, _ = _clean(m.group(4))
            order = "편장절관"
            idx = order.index(level)
            cur_path = {k: v for k, v in cur_path.items() if order.index(k) < idx}
            cur_path[level] = f"{label} {name}".strip()
            divisions.append({"level": level, "label": label, "name": name})
            art = para = item = sub = None
            continue
        m = RE_BOLD_HEADING.match(line)
        if m and art is not None:
            level = m.group(3)
            label = f"제{m.group(1)}" + (f"의{m.group(2)}" if m.group(2) else "") + level
            name, _ = _clean(m.group(4))
            divisions.append({"level": level, "label": label, "name": name, "bold": True})
            art = para = item = sub = None
            continue
        if line.startswith("# ") and not title_seen:
            title_seen = True
            continue
        m = RE_ARTICLE.match(line)
        if m:
            num, br = int(m.group(1)), int(m.group(2) or 0)
            title, tags = _clean(m.group(3) or "")
            art = Node("article", num, br, article_label(num, br), title=title, tags=tags)
            art.__dict__["path"] = dict(cur_path)  # type: ignore[index]
            articles.append(art)
            para = item = sub = None
            continue
        if art is None:
            if not line.startswith("#"):
                preamble.append(line.strip())
            continue  # 머리말 등
        m = RE_PARA.match(line)
        if m:
            n = CIRCLED.index(m.group(1)) + 1 if m.group(1) else int(m.group(2))
            para = Node("paragraph", n, 0, m.group(1) or f"<{n}>")
            append_text(para, m.group(3))
            art.children.append(para)
            item = sub = None
            continue
        m = RE_ITEM.match(line)
        if m:
            n, br = int(m.group(1)), int(m.group(2) or 0)
            item = Node("item", n, br, f"{n}" + (f"의{br}" if br else ""))
            append_text(item, m.group(3))
            (para or art).children.append(item)
            sub = None
            continue
        m = RE_SUBITEM.match(line)
        if m and item is not None:
            n, br = MOK_ORDER.index(m.group(1)) + 1, int(m.group(2) or 0)
            sub = Node("subitem", n, br, m.group(1) + (f"의{br}" if br else ""))
            append_text(sub, m.group(3))
            item.children.append(sub)
            continue
        t = target()
        if t is not None:
            append_text(t, line)

    def finalize(node: Node) -> None:
        node.text, tags = _clean(node.raw)
        node.tags.extend(tags)
        if RE_DELETED.match(node.text) or (node.kind == "article" and not node.title and node.text.startswith("삭제")):
            node.deleted = True
        for c in node.children:
            finalize(c)

    for a in articles:
        finalize(a)
        if not a.children and not a.text and not a.title:
            a.deleted = True

    out_articles = [dict(a.to_dict(), path=a.__dict__.get("path", {})) for a in articles]
    for a in out_articles:
        mark_amendment(a)
    return {
        "meta": meta,
        "divisions": divisions,
        "articles": out_articles,
        "buchik": parse_buchik(buchik_lines),
        "preamble": "\n".join(preamble),
    }


# An article of an amending act: "「X」 일부를 다음과 같이 개정한다. 제9조 중 "…"을 "…"로 한다. 제3조를 다음과 같이
# 한다. 제3조(정의) …". Everything after the instruction is the amended law's wording, and the paragraphs and items
# the parser finds there are that law's, quoted. Also the bare form of old amending acts ("제18조제1항을 다음과 같이
# 한다.") that do not name the law.
RE_AMENDS = re.compile(r"^「?(?P<name>[^「」.]{2,120}?)」?\s*(?:일부|전부)를\s*다음과\s*같이\s*개정한다"
                       r"|^제\d+조(?:의\d+)?(?:제\d+항)?[^.]{0,40}?(?:을|를)\s*다음과\s*같이\s*(?:개정)?한다")


def mark_amendment(article: dict[str, Any]) -> None:
    """Mark an amending article: `amends` (the amended law's name, "" when not named) on the article and
    `amendment_text` on it and every unit below it (their wording belongs to the amended law)."""
    m = RE_AMENDS.match(article.get("text") or "")
    if not m or article.get("deleted"):
        return
    article["amends"] = (m.group("name") or "").strip()

    def rec(node: dict[str, Any]) -> None:
        node["amendment_text"] = True
        for c in node["children"]:
            rec(c)

    rec(article)


def parse_buchik(lines: list[str]) -> list[dict[str, Any]]:
    """부칙은 개정 이력별 블록 목록. 조문 분해는 느슨하게(제N조(제목) 본문)."""
    blocks: list[dict[str, Any]] = []
    cur: dict[str, Any] | None = None
    re_art = re.compile(r"^제(\d+)조(?:의(\d+))?\(([^)]*)\)\s*(.*)$")
    for line in lines:
        s = line.strip()
        if not s:
            continue
        m = RE_BUCHIK_BLOCK.match(s)
        if m:
            cur = {"name": m.group(1) or "", "promulgation": m.group(2), "articles": [], "text": ""}
            blocks.append(cur)
            continue
        if cur is None:
            continue
        m = re_art.match(s)
        if m:
            cur["articles"].append({
                "label": article_label(int(m.group(1)), int(m.group(2) or 0)),
                "title": m.group(3), "text": m.group(4)})
        elif cur["articles"]:
            cur["articles"][-1]["text"] += "\n" + s
        else:
            cur["text"] += ("\n" if cur["text"] else "") + s
    return blocks


def parse_file(path: Path) -> dict[str, Any]:
    d = parse_text(path.read_text(encoding="utf-8"))
    d["file"] = str(path)
    return d
