# SPDX-License-Identifier: Apache-2.0
"""Link administrative rules (고시, 훈령, 예규 …) to the statute provisions they name as their legal basis
(PLAN Q3.1).

Two places of a rule state its basis, and only these are read (a citation elsewhere in the body is not a basis):
  declared  a heading such as "2. 법적근거" or "1. 근거법령 및 규정", with the lines that follow it
  purpose   the purpose sentence ("이 고시는 「…」 제N조에 따라 … 목적으로 한다")
The result lists review candidates, not errors.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Callable

from lawlean.corpus.ids import make_uid, normalize_title
from lawlean.graph.refs import Ctx, expand_aliases, iter_refs, scan_aliases

# "2. 법적근거", "1.2.2 법적 근거", "[2] 관련근거 법령", "* (법적근거) …", "- 관련근거 : …"
RE_HEAD = re.compile(
    r"^\s*(?P<mark>(?:\d+(?:\\?\.\d+)*\\?[.)]?|[\[(]\d+[\])]|[가-하]\\?\.|[○□■◎*·ㆍ-]|#+|제\s*\d+\s*[장절]|[ⅠⅡⅢⅣⅤ]\\?\.?)\s*)?"
    r"[\[(<【]?\s*(?:법적\s*근거|근거\s*법령|근거\s*법규|관련\s*근거|설치\s*근거|법령\s*(?:상\s*)?근거)(?![없이가를을는은의도로])"
    r"[^.。\n]{0,30}?(?:[\])>】]|:|：|$|(?=\s*「))")
RE_NEXT_HEAD = re.compile(r"^\s*(?:\d+\\?\.(?!\d)|[\[(]\d+[\])]|제\s*\d+\s*[장절조]|[ⅠⅡⅢⅣⅤ]|#+\s|부\s*칙)")
RE_PURPOSE = re.compile(r"목적")
RE_BASIS_VERB = re.compile(r"따라|따른|의하여|의한|의거|위임|근거|규정에|의\s*규정")
RE_SUPPL = re.compile(r"^\s*(?:#+\s*)?부\s*칙")
RE_DELEG_WORD = re.compile(r"고시|공고|훈령|예규|지침|정하|정한|정할|정함")
MAX_BLOCK = 8
ALIAS_WORDS = {"법": "법", "영": "영", "시행령": "영", "규칙": "규칙", "시행규칙": "규칙"}


@dataclass
class Basis:
    source: str        # declared | purpose
    line: int          # 1-based line in the body
    text: str


def basis_blocks(body: str) -> list[Basis]:
    lines = body.splitlines()
    for i, l in enumerate(lines):          # supplementary provisions cite amendments, not the basis
        if RE_SUPPL.match(l):
            lines = lines[:i]
            break
    out: list[Basis] = []
    for i, l in enumerate(lines):
        if not RE_HEAD.match(l):
            continue
        block = [l]
        for nxt in lines[i + 1:]:
            if RE_NEXT_HEAD.match(nxt):
                break
            if nxt.strip():
                block.append(nxt)
            if len(block) > MAX_BLOCK:
                break
        out.append(Basis("declared", i + 1, "\n".join(block)))
    seen = 0
    for i, l in enumerate(lines):
        if not l.strip():
            continue
        seen += 1
        if seen > 40:
            break
        if "「" in l and RE_PURPOSE.search(l) and RE_BASIS_VERB.search(l):
            out.append(Basis("purpose", i + 1, l))
            break
    return out


def law_index(laws: list[dict]) -> dict[str, str]:
    """Normalized statute title -> law_id; the same precedence as stage 02b (the current text wins)."""
    idx: dict[str, str] = {}
    for l in sorted(laws, key=lambda x: (x.get("status") == "시행", str(x.get("promulgated")), x.get("n_articles", 0))):
        idx[l["title_norm"]] = l["law_id"]
        if l.get("original_title"):
            idx[normalize_title(l["original_title"])] = l["law_id"]
        if l.get("kind") == "헌법":
            idx["헌법"] = idx["대한민국헌법"] = l["law_id"]
    return idx


def extract(doc_uid: str, body: str, resolve: Callable[[str], str | None]) -> list[dict]:
    """Statute citations of the basis blocks of one rule: {source, line, law_name, dst, surface, ambiguous}.
    dst is None when the cited name is not a statute of the index (another notice, or an unknown name)."""
    blocks = basis_blocks(body)
    if not blocks:
        return []
    aliases = scan_aliases(body)
    words = {}
    for short, full in aliases.items():
        if short in ALIAS_WORDS and (lid := resolve(full)):
            words[ALIAS_WORDS[short]] = lid
    ctx = Ctx(law_id=doc_uid, parent_law_id=words.get("법"), root_law_id=words.get("법"), article=(1, 0), aliases=words)
    out, seen = [], set()
    for b in blocks:
        for r in iter_refs(expand_aliases(b.text, aliases), ctx, resolve):
            via = r.via.split("+")[0]
            if r.kind != "ref" or via not in ("ext", "same_law", "parent"):
                continue
            dst = r.target_uid() if r.law_id and r.law_id[0].isdigit() else None
            key = (dst or r.law_name or r.surface, b.source)
            if key in seen:
                continue
            seen.add(key)
            out.append({"source": b.source, "line": b.line, "law_name": r.law_name or aliases.get(r.surface.split()[0]),
                        "dst": dst, "surface": r.surface, "ambiguous": r.ambiguous})
    return out


def nearest_existing(uid: str, units: set[str]) -> str | None:
    """The deepest existing prefix of a cited uid, down to the article; None when even the article is missing."""
    parts = uid.split(".")
    while len(parts) > 1:
        if ".".join(parts) in units:
            return ".".join(parts)
        parts.pop()
    return None
