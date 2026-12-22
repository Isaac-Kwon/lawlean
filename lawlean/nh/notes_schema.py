# SPDX-License-Identifier: Apache-2.0
"""FR1/FR2: the NOTES schema of no-harness runs, its parser and validator.

A schema-valid NOTES file has one section per article (`## 제12조`, `## 제12조의2`, `## 부칙 제4조`), each with the
six subsections below in this order. An empty subsection is written `- none`. The format is specified in
docs/method/notes-schema.md; the prompt fragment that asks a model for it is `prompt_notes.md` (this directory).

  ### Reading            chosen reading; Lean names of the fields/defs that carry it after `Lean:`
  ### Assumptions
  ### Alternatives       `- <description>. Lean: `Reading.X`. Theorem: `Reading.x_implies_chosen`.`
  ### Open questions
  ### Precedent hooks    `- <case> - unverified`  or  `- <case> - source: <where it was read>`
  ### Review candidates

Paragraph-level notes inside any subsection start with the circled number: `- ②: ...`, `- ②③: ...`.
Names are checked against the Lean sources with `LeanIndex` (scan by `leanscan`, matching on whole dotted
components, so `Reading.X` matches `KRConst.Reading.X`).
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from lawlean.nh import leanscan

SUBSECTIONS = ("Reading", "Assumptions", "Alternatives", "Open questions", "Precedent hooks", "Review candidates")
SUB_KEY = {"Reading": "reading", "Assumptions": "assumptions", "Alternatives": "alternatives",
           "Open questions": "open_questions", "Precedent hooks": "precedent_hooks",
           "Review candidates": "review_candidates"}
_SUB_LOOKUP = {s.lower(): s for s in SUBSECTIONS}
CIRC = leanscan.CIRCLED_CLASS
THEOREM_KINDS = ("theorem", "lemma")

_H_ARTICLE = re.compile(r"^##\s+(부칙\s+)?제\s*(\d+)\s*조(?:\s*의\s*(\d+))?\s*(.*)$")
_H2 = re.compile(r"^##\s+(?!#)")
_H3 = re.compile(r"^###\s+(.*?)\s*$")
_BULLET = re.compile(r"^([-*])\s+(.*)$")
_PARA = re.compile(rf"^({CIRC}(?:\s*[,·ㆍ~\-]?\s*{CIRC})*)\s*[:：]\s*(.*)$", re.S)
_NAMES_AFTER = r"{label}\s*:?\s*((?:`[^`]+`(?:\s*(?:,|;|/|and|및)\s*)?)+)"
_BT = re.compile(r"`([^`]+)`")
_SOURCE = re.compile(r"\bsource\s*:\s*(\S.*)$", re.I)
_UNVERIFIED = re.compile(r"\bunverified\b|미확인", re.I)


def article_key(article: int, gaji: int | None = None, buchik: bool = False) -> str:
    return ("B" if buchik else "A") + str(article) + (f"_{gaji}" if gaji else "")


# ---------------------------------------------------------------- model

@dataclass
class Item:
    text: str
    line: int
    paras: list[int] = field(default_factory=list)
    file: str = ""

    def as_json(self) -> dict:
        d = {"text": self.text, "file": self.file, "line": self.line}
        if self.paras:
            d["paras"] = self.paras
        return d


@dataclass
class Sub:
    name: str                       # as written
    line: int
    items: list[Item] = field(default_factory=list)
    none: bool = False              # `- none`
    blank: bool = True              # nothing but whitespace

    @property
    def canon(self) -> str | None:
        return _SUB_LOOKUP.get(self.name.strip().lower())


@dataclass
class Section:
    heading: str
    line: int
    article: int
    gaji: int | None
    buchik: bool
    subs: list[Sub] = field(default_factory=list)

    @property
    def key(self) -> str:
        return article_key(self.article, self.gaji, self.buchik)

    def sub(self, canon: str) -> Sub | None:
        return next((s for s in self.subs if s.canon == canon), None)


@dataclass
class Doc:
    file: str
    sections: list[Section] = field(default_factory=list)
    other_headings: list[tuple[int, str]] = field(default_factory=list)      # `##` headings that are not articles
    issues: list[dict] = field(default_factory=list)


def issue(severity: str, code: str, file: str, line: int, message: str, article: str = "") -> dict:
    return {"severity": severity, "code": code, "file": file, "line": line, "article": article, "message": message}


# ---------------------------------------------------------------- parsing

def looks_like_schema(text: str) -> bool:
    """At least one `## 제N조` section with a `### Reading` (or any schema subsection name) below it."""
    sec = False
    for ln in text.splitlines():
        if _H_ARTICLE.match(ln):
            sec = True
        elif sec:
            m = _H3.match(ln)
            if m and m.group(1).strip().lower() in _SUB_LOOKUP:
                return True
    return False


def split_items(lines: list[str], first_line: int, file: str = "") -> tuple[list[Item], bool]:
    """Items of a subsection body: one per top-level bullet (indented lines and nested bullets continue it) or
    per blank-line separated paragraph. Returns (items, none) where none is true for a lone `- none`."""
    items: list[Item] = []
    cur: list[str] = []
    bullet, cur_line = False, first_line

    def flush() -> None:
        txt = " ".join(x for x in cur if x).strip()
        if txt:
            items.append(_make_item(txt, cur_line, file))
        cur.clear()

    for k, ln in enumerate(lines):
        no = first_line + k
        if not ln.strip():
            if cur and not bullet:
                flush()
            continue
        m = _BULLET.match(ln)
        if m:
            flush()
            cur.append(m.group(2).strip())
            bullet, cur_line = True, no
        elif not cur:
            cur.append(ln.strip())
            bullet, cur_line = False, no
        else:
            nested = _BULLET.match(ln.strip()) if ln.startswith((" ", "\t")) else None
            cur.append(nested.group(2).strip() if nested else ln.strip())
    flush()
    none = len(items) == 1 and items[0].text.strip().strip(".").lower() == "none"
    return ([] if none else items), none


def _make_item(text: str, line: int, file: str) -> Item:
    m = _PARA.match(text)
    if m:
        paras = [leanscan.CIRCLED[c] for c in m.group(1) if c in leanscan.CIRCLED]
        return Item(m.group(2).strip(), line, paras, file)
    return Item(text, line, [], file)


def parse(text: str, file: str = "NOTES.md") -> Doc:
    """Parse a schema NOTES file. Structure problems are collected in `doc.issues` (the validator adds more)."""
    doc = Doc(file)
    lines = text.splitlines()
    sec: Section | None = None
    sub: Sub | None = None
    body: list[str] = []
    body_start = 0

    def close_sub() -> None:
        nonlocal sub, body
        if sub is not None:
            sub.items, sub.none = split_items(body, body_start, file)
            sub.blank = not any(x.strip() for x in body)
        sub, body = None, []

    in_fence = False
    for no, ln in enumerate(lines, 1):
        if ln.lstrip().startswith("```"):
            in_fence = not in_fence
        if in_fence:
            if sub is not None:
                body.append(ln)
            continue
        m = _H_ARTICLE.match(ln)
        if m:
            close_sub()
            sec = Section(ln.strip("# ").strip(), no, int(m.group(2)), int(m.group(3)) if m.group(3) else None, bool(m.group(1)))
            doc.sections.append(sec)
            continue
        if _H2.match(ln):
            close_sub()
            sec = None
            doc.other_headings.append((no, ln.lstrip("# ").strip()))
            continue
        h3 = _H3.match(ln)
        if h3 and sec is not None:
            close_sub()
            sub = Sub(h3.group(1), no)
            sec.subs.append(sub)
            body_start = no + 1
            continue
        if sub is not None:
            body.append(ln)
    close_sub()
    return doc


# ---------------------------------------------------------------- item fields

def lean_names(text: str, label: str = "Lean") -> list[str]:
    out: list[str] = []
    for m in re.finditer(_NAMES_AFTER.format(label=re.escape(label)), text):
        out += [n.strip() for n in _BT.findall(m.group(1))]
    return out


def theorem_field(text: str) -> tuple[list[str], bool]:
    """(theorem names after `Theorem:`, whether the field says none)."""
    names = lean_names(text, "Theorem")
    none = bool(re.search(r"\bTheorem\s*:\s*(?:none|-|—)", text, re.I)) and not names
    return names, none


def alt_fields(text: str) -> dict:
    """An Alternatives item: description (text before the `Lean:` field), Lean names, theorem names."""
    cut = re.search(r"\b(?:Lean|Theorem)\s*:", text)
    desc = (text[:cut.start()] if cut else text).strip().rstrip(".").strip()
    th, th_none = theorem_field(text)
    return {"description": desc, "lean": lean_names(text), "theorems": th, "theorem_none": th_none}


def hook_fields(text: str) -> dict:
    m = _SOURCE.search(text)
    if m:
        return {"status": "sourced", "source": m.group(1).strip().rstrip(".")}
    return {"status": "unverified", "source": "", "marked": bool(_UNVERIFIED.search(text))}


# ---------------------------------------------------------------- Lean names

class LeanIndex:
    """Declarations of the Lean sources of a run (namespaces resolved by `leanscan`, fields included)."""

    def __init__(self, files: Iterable[Path] = (), names_of: dict[str, str] | None = None) -> None:
        self.by_full: dict[str, list] = {}
        self.by_tail: dict[str, list] = {}
        self.files: list[str] = []
        for f in files:
            label = (names_of or {}).get(str(f), Path(f).name)
            self.files.append(label)
            sc = leanscan.scan(Path(f).read_text(encoding="utf-8"), label)
            for d in sc.decls:
                self.add(d, label)

    def add(self, d, label: str = "") -> None:
        self.by_full.setdefault(d.full, []).append((d, label))
        parts = d.full.split(".")
        for i in range(len(parts)):
            self.by_tail.setdefault(".".join(parts[i:]), []).append((d, label))

    @classmethod
    def from_texts(cls, texts: dict[str, str]) -> "LeanIndex":
        ix = cls()
        for label, t in texts.items():
            ix.files.append(label)
            for d in leanscan.scan(t, label).decls:
                ix.add(d, label)
        return ix

    def find(self, name: str):
        """Declarations a cited name can mean (whole dotted components only), [] if none."""
        name = name.strip().lstrip("@").strip()
        name = re.split(r"[\s(]", name, 1)[0].rstrip(".,;:")
        if name.startswith("_root_."):
            name = name[7:]
        return [d for d, _ in self.by_tail.get(name, [])]

    def has_theorem(self, name: str) -> bool:
        return any(d.kind in THEOREM_KINDS for d in self.find(name))


# ---------------------------------------------------------------- validation

def validate(doc: Doc, index: LeanIndex | None = None, expected: Iterable[str] | None = None,
             covered_elsewhere: Iterable[str] = ()) -> list[dict]:
    """Issues of a parsed schema file (error: breaks the schema; warn: a review candidate).

    expected          article keys (`A12`, `A12_2`) that must have a section in this file or `covered_elsewhere`
                      (keys of sections in the other NOTES files of the run)
    """
    f = doc.file
    out: list[dict] = list(doc.issues)
    seen: dict[str, int] = {}
    for sec in doc.sections:
        k = sec.key
        if k in seen:
            out.append(issue("error", "duplicate_article", f, sec.line, f"section {sec.heading!r} repeats line {seen[k]}", k))
        seen.setdefault(k, sec.line)
        names = [s.canon for s in sec.subs]
        for s in sec.subs:
            if s.canon is None:
                out.append(issue("error", "unknown_subsection", f, s.line, f"unknown subsection {s.name!r} in {sec.heading!r}", k))
        known = [n for n in names if n]
        for n in SUBSECTIONS:
            if known.count(n) > 1:
                out.append(issue("error", "duplicate_subsection", f, sec.line, f"{n!r} twice in {sec.heading!r}", k))
            if n not in known:
                out.append(issue("error", "missing_subsection", f, sec.line, f"{sec.heading!r} has no `### {n}`", k))
        order = [SUBSECTIONS.index(n) for n in known]
        if order != sorted(order):
            out.append(issue("error", "wrong_order", f, sec.line,
                             f"subsections of {sec.heading!r} are in the order {', '.join(known)}; expected {', '.join(n for n in SUBSECTIONS if n in known)}", k))
        for s in sec.subs:
            c = s.canon
            if c is None:
                continue
            if not s.items and not s.none:
                out.append(issue("error", "empty_subsection", f, s.line, f"`### {c}` of {sec.heading!r} is empty; write `- none`", k))
            if c == "Precedent hooks":
                for it in s.items:
                    h = hook_fields(it.text)
                    if h["status"] == "unverified" and not h["marked"]:
                        out.append(issue("warn", "hook_unmarked", f, it.line, "precedent hook without `unverified` or `source:`; counted as unverified", k))
            if index is None:
                continue
            if c == "Reading":
                for it in s.items:
                    for n in lean_names(it.text):
                        if not index.find(n):
                            out.append(issue("error", "dangling_name", f, it.line, f"Lean name `{n}` (Reading) not found in the Lean sources", k))
            elif c == "Alternatives":
                for it in s.items:
                    a = alt_fields(it.text)
                    if not a["lean"]:
                        out.append(issue("warn", "alternative_without_name", f, it.line, "alternative names no Lean `Reading.*` definition", k))
                    for n in a["lean"]:
                        if not index.find(n):
                            out.append(issue("error", "dangling_name", f, it.line, f"Lean name `{n}` (Alternatives) not found in the Lean sources", k))
                    for n in a["theorems"]:
                        if not index.find(n):
                            out.append(issue("error", "dangling_theorem", f, it.line, f"theorem `{n}` not found in the Lean sources", k))
                        elif not index.has_theorem(n):
                            out.append(issue("error", "not_a_theorem", f, it.line, f"`{n}` exists but is not a theorem or lemma", k))
                    if a["lean"] and not a["theorems"] and not a["theorem_none"]:
                        out.append(issue("warn", "alternative_without_theorem", f, it.line, "alternative has a Lean name but no `Theorem:` (write `Theorem: none`)", k))
    if expected is not None:
        have = {s.key for s in doc.sections} | set(covered_elsewhere)
        for k in expected:
            if k not in have:
                out.append(issue("error", "missing_article", f, 0, f"no section for {k}", k))
    return out


def summarise(issues: list[dict]) -> dict:
    by_code: dict[str, int] = {}
    for i in issues:
        by_code[i["code"]] = by_code.get(i["code"], 0) + 1
    return {"errors": sum(1 for i in issues if i["severity"] == "error"),
            "warnings": sum(1 for i in issues if i["severity"] == "warn"), "by_code": by_code}
