# SPDX-License-Identifier: Apache-2.0
"""Parser of the codes IR (statement at column 0, `  key: value` attributes, deeper lines continue the value).

The syntax is the one of the PIPA IR (pipa/README.md) with new statement and attribute names; see docs/method/codes-ir.md.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

ATTR_KEYS = {"unit", "reading", "assumption", "question", "xref", "candidate", "precedent", "formal", "note"}
KEY_RE = re.compile(r"^  ([a-z_]+):[ \t]?(.*)$")


class IRError(Exception):
    pass


@dataclass
class Attr:
    key: str
    value: str
    line: int


@dataclass
class Word:
    ko: str
    en: str            # English identifier, or the Lean name when `reuse` is set
    gloss: str
    reuse: bool
    line: int


@dataclass
class ArticleStmt:
    short: str
    name: str
    attrs: list[Attr]
    line: int


@dataclass
class IRFile:
    path: str
    code: str | None = None
    chunk: str | None = None
    words: list[Word] = field(default_factory=list)
    articles: list[ArticleStmt] = field(default_factory=list)


WORD_RE = re.compile(r'^(\S+)\s+(reuse\s+)?(\S+)\s+"(.*)"\s*$')


def parse_text(text: str, path: str = "<ir>") -> IRFile:
    ir = IRFile(path)
    cur: ArticleStmt | None = None
    last: Attr | None = None
    for n, raw in enumerate(text.replace("\r\n", "\n").split("\n"), 1):
        line = raw.rstrip()
        if not line.strip() or line.lstrip().startswith("#") and not raw.startswith("    "):
            continue
        if not raw.startswith((" ", "\t")):
            head, _, rest = line.partition(" ")
            rest = rest.strip()
            last = None
            if head == "code":
                ir.code = rest
                cur = None
            elif head == "chunk":
                ir.chunk = rest
                cur = None
            elif head == "word":
                m = WORD_RE.match(rest)
                if not m:
                    raise IRError(f"{path}:{n}: word needs `word <ko> [reuse] <En> \"gloss\"`")
                ir.words.append(Word(m.group(1), m.group(3), m.group(4), bool(m.group(2)), n))
                cur = None
            elif head == "article":
                parts = rest.split()
                if len(parts) != 2:
                    raise IRError(f"{path}:{n}: article needs `article <id> <EnglishName>`")
                cur = ArticleStmt(parts[0], parts[1], [], n)
                ir.articles.append(cur)
            else:
                raise IRError(f"{path}:{n}: unknown statement `{head}`")
            continue
        if cur is None:
            raise IRError(f"{path}:{n}: indented line outside an article")
        m = KEY_RE.match(raw)
        if m and not raw.startswith("   "):
            key = m.group(1)
            if key not in ATTR_KEYS:
                raise IRError(f"{path}:{n}: unknown attribute `{key}` (allowed: {', '.join(sorted(ATTR_KEYS))})")
            last = Attr(key, m.group(2), n)
            cur.attrs.append(last)
        elif last is not None:
            if last.key == "formal":
                last.value += "\n" + (raw[4:] if raw.startswith("    ") else raw.strip())
            else:
                last.value += " " + line.strip()
        else:
            raise IRError(f"{path}:{n}: continuation line without an attribute")
    return ir


def parse_file(path: Path) -> IRFile:
    return parse_text(path.read_text(encoding="utf-8"), str(path))


def split_fields(value: str) -> list[str]:
    """`a | b | c` into stripped fields."""
    return [p.strip() for p in value.split("|")]
