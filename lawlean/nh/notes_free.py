# SPDX-License-Identifier: Apache-2.0
"""FR3: best-effort reading of NOTES files that are not in the schema (earlier free-form no-harness runs).

The headings of such files are numbered prose sections (`## 2. Readings chosen, article by article`,
`## 4. Open questions`, ...). The parser

  1. classifies each section by words in its heading into a schema subsection (reading, assumptions,
     open questions, review candidates, precedent hooks) or `general` (status, modelling notes, counts);
  2. cuts the section into items: table rows (first cell = article reference; the second cell is a Reading,
     the third an Alternative), bullets, numbered items, blank-line separated paragraphs;
  3. maps each item to the articles it mentions: the reference in its lead (bold title, table cell, first
     words; bare numbers allowed there) first, else numbers with a paragraph sign (`12③`) or `제12조` / `Art. 12`
     anywhere in the text (at most MAX_ARTICLES articles, else the item stays unmatched);
  4. adds the case numbers found in matched items as `unverified` precedent hooks of those articles.

Everything it returns is `best_effort`. Items without an article reference stay in `unmatched` (under the
heading class they came from); items of `general` sections are reported separately.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from lawlean.nh import leanscan, notes_schema as ns
from lawlean.nh.notes_schema import LeanIndex, article_key

MAX_ARTICLES = 8
CIRC = leanscan.CIRCLED_CLASS

_RULES = [                                   # (words in the lower-case heading, subsection key or "general")
    (("case number", "cited from memory", "outside law", "precedent"), "precedent_hooks"),
    (("readings chosen", "article by article", "reading chosen"), "reading"),
    (("assumption",), "assumptions"),
    (("open question",), "open_questions"),
    (("least sure",), "open_questions"),
    (("second look", "tension", "redundan", "review candidate", "gaps"), "review_candidates"),
]

_RANGE = re.compile(r"제\s*\d+\s*조[^\n]{0,4}?[–—~\-][^\n]{0,4}?제\s*\d+\s*조|Arts?\.?\s*\d+\s*[–—\-~]\s*\d+|"
                    r"\d+\s*[–—~]\s*\d+\s*(?:조|\b)")
_BUCHIK = re.compile(rf"부칙\s*(?:제\s*)?(\d+)\s*(?:조)?\s*({CIRC}*)")
_COMPACT = re.compile(rf"(?<![\d.\w])(\d{{1,3}})(?:\s*의\s*(\d+))?((?:{CIRC}(?:\s*[/,·ㆍ~\-]\s*)?)+)")
_KO = re.compile(rf"제\s*(\d+)\s*조(?:\s*의\s*(\d+))?(?:\s*제\s*(\d+)\s*항|\s*({CIRC}+))?")
_EN = re.compile(r"\bArt(?:icle|s?\.)\s*(\d+)(?:\s*\(\s*(\d+)\s*\))?")
_BARE = re.compile(r"(?<![\d.\w§–—~-])(\d{1,3})(?:\s*의\s*(\d+))?(?![\d.]*\s*[%년월일개명인회호항목문]|\d|\s*(?:전단|후단|단서|본문))")
_BARE_SEP = re.compile(r"^\s*(?:/|,|·|and\b|과|와|및|or\b|[–—~-])\s*")
_CASE = re.compile(r"(?<![\d])(?:\d{4}\.\s*\d{1,2}\.\s*\d{1,2}\.?\s*(?:선고\s*)?)?(\d{2,4}(?:헌[가-힣]|[다도두누마카나])\d{1,6})")
_CASE_FULL = re.compile(r"((?:헌재|대법원|대판)?\s*(?:\d{4}\.\s*\d{1,2}\.\s*\d{1,2}\.?\s*(?:선고\s*)?)?\d{2,4}(?:헌[가-힣]|[다도두누마카나])\d{1,6})")


def classify(heading: str, inherited: str = "general") -> str:
    h = heading.lower()
    for words, cat in _RULES:
        if any(w in h for w in words):
            return cat
    return inherited


@dataclass
class FreeItem:
    category: str                       # a SUB_KEY value or "general"
    text: str
    line: int
    heading: str
    keys: list[str] = field(default_factory=list)          # article keys it maps to
    paras: dict[str, list[int]] = field(default_factory=dict)
    role: str = ""                      # "alternative" for the third column of a table row
    lean: list[str] = field(default_factory=list)          # cited Lean names that resolve
    theorems: list[str] = field(default_factory=list)


def _sep_mask(text: str, pat: re.Pattern, repl: str = " ") -> str:
    return pat.sub(lambda m: repl * len(m.group(0)), text)


def refs(text: str, bare: bool = False, known: set[str] | None = None) -> dict[str, list[int]]:
    """Article keys mentioned in `text` with their paragraph numbers. `bare` also accepts plain numbers
    (`16`, `105 / 106`) - for leads and table cells only."""
    out: dict[str, list[int]] = {}

    def add(key: str, paras=()) -> None:
        if known is not None and key not in known:
            return
        lst = out.setdefault(key, [])
        for p in paras:
            if p and p not in lst:
                lst.append(p)

    t = _sep_mask(text, _RANGE)
    for m in _BUCHIK.finditer(t):
        add(article_key(int(m.group(1)), None, True), [leanscan.CIRCLED[c] for c in m.group(2)])
    t = _sep_mask(t, _BUCHIK)
    for m in _KO.finditer(t):
        paras = [int(m.group(3))] if m.group(3) else [leanscan.CIRCLED[c] for c in (m.group(4) or "")]
        add(article_key(int(m.group(1)), int(m.group(2)) if m.group(2) else None), paras)
    t = _sep_mask(t, _KO)
    for m in _COMPACT.finditer(t):
        add(article_key(int(m.group(1)), int(m.group(2)) if m.group(2) else None),
            [leanscan.CIRCLED[c] for c in m.group(3) if c in leanscan.CIRCLED])
    for m in _EN.finditer(t):
        add(article_key(int(m.group(1))), [int(m.group(2))] if m.group(2) else [])
    if bare:
        t2 = _sep_mask(t, _COMPACT)
        pos, started = 0, False
        for m in _BARE.finditer(t2):          # a run of numbers joined by separators: `105 / 106`, `32⑥, 34⑤`
            gap = t2[pos:m.start()]
            if started and not _BARE_SEP.match(gap) and gap.strip():
                break
            started = True
            add(article_key(int(m.group(1)), int(m.group(2)) if m.group(2) else None))
            pos = m.end()
    return out


def lead_of(text: str) -> str:
    """The bold title of an item, else its first 48 characters up to the first sentence stop."""
    m = re.match(r"\s*\*\*(.+?)\*\*", text)
    if m:
        return m.group(1)
    m = re.match(r"([^.:;]{0,48})", text)
    return m.group(1) if m else ""


def _cells(row: str) -> list[str]:
    parts = row.strip().strip("|").split("|")
    return [c.strip() for c in parts]


def _is_sep(row: str) -> bool:
    return bool(re.match(r"^\s*\|?\s*:?-{2,}", row))


def backticked(text: str) -> list[str]:
    return [n.strip() for n in re.findall(r"`([^`]+)`", text)]


def parse(text: str, file: str, index: LeanIndex | None = None, known: set[str] | None = None) -> list[FreeItem]:
    items: list[FreeItem] = []
    stack: list[tuple[int, str, str]] = []              # (level, heading, category)
    block: list[tuple[int, str]] = []
    in_fence = False

    def current() -> tuple[str, str]:
        return (stack[-1][1], stack[-1][2]) if stack else ("", "general")

    def emit(cat: str, head: str, txt: str, line: int, role: str = "", cell_lead: str | None = None) -> None:
        txt = txt.strip()
        if re.fullmatch(r"\*\*[^*]+\*\*", txt) or txt.startswith("These are review candidates"):
            return                       # a bold line standing alone is a sub-heading
        if not txt or txt in ("—", "-", "–") or txt.lower() == "none":
            return
        it = FreeItem(cat, txt, line, head, role=role)
        if cat != "general":
            lead = cell_lead if cell_lead is not None else lead_of(txt)
            found = refs(lead, bare=True, known=known)
            if not found:
                found = refs(txt, bare=False, known=known)
                if len(found) > MAX_ARTICLES:
                    found = {}
            for k, ps in found.items():
                it.keys.append(k)
                it.paras[k] = ps
        if index is not None:
            for n in backticked(txt):
                for d in index.find(n):
                    if d.kind in ns.THEOREM_KINDS:
                        if n not in it.theorems:
                            it.theorems.append(n)
                    elif n not in it.lean and "." in n + "." and d.kind != "field":
                        it.lean.append(n)
                    break
        items.append(it)

    bullet = False

    def flush_block() -> None:
        nonlocal block, bullet
        if not block:
            return
        head, cat = current()
        first = block[0][0]
        txt = " ".join(x.strip() for _, x in block).strip()
        block, bullet = [], False
        emit(cat, head, txt, first)

    for no, ln in enumerate(text.splitlines(), 1):
        if ln.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        hm = re.match(r"^(#{1,6})\s+(.*?)\s*$", ln)
        if hm:
            flush_block()
            level, title = len(hm.group(1)), hm.group(2)
            while stack and stack[-1][0] >= level:
                stack.pop()
            inherited = stack[-1][2] if stack and level > 2 else "general"
            stack.append((level, title, classify(title, inherited)))
            continue
        if not ln.strip():
            if block and not bullet:
                flush_block()
            continue
        if ln.lstrip().startswith("|"):
            flush_block()
            if _is_sep(ln):
                continue
            cells = _cells(ln)
            head, cat = current()
            if cat == "reading" and len(cells) >= 2 and not re.match(r"^(art|article)\.?$", cells[0], re.I):
                emit("reading", head, cells[1], no, cell_lead=cells[0])
                if len(cells) >= 3:
                    emit("alternatives", head, cells[2], no, role="alternative", cell_lead=cells[0])
            elif cells and cells[0].lower() not in ("art.", "name", "type", "item", "unit"):
                emit(cat, head, " | ".join(c for c in cells if c), no)
            continue
        m = re.match(r"^([-*]|\d+\.)\s+(.*)$", ln)
        if m:
            flush_block()
            block, bullet = [(no, m.group(2))], True
            continue
        if bullet and not ln.startswith((" ", "\t")):
            flush_block()
        block.append((no, ln.strip()))
    flush_block()
    return items
