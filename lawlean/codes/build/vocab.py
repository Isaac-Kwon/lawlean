# SPDX-License-Identifier: Apache-2.0
"""Shared vocabulary registry: one English identifier per Korean term, across the six codes (PROTOCOL: Lean names are
real English). Per code `lean/Lawlean/Codes/<Code>/vocab.json`, rebuilt from the IR `word` statements of every chunk.

A word of an earlier code (order: 헌법, 민법, 상법, 형법, 민사소송법, 형사소송법) is reused, never redeclared. A word that
already exists in the hand-written Lean (`Lawlean.Base`, `Lawlean.Foundation`, ...) is declared with `reuse <LeanName>`.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from .irparse import IRFile
from .model import NAME_RE, Issue
from .unitlist import CODE_ORDER, CODES

SCHEMA = "lawlean.codes-vocab/v1"


def registry_path(codes_root: Path, code: str) -> Path:
    return codes_root / CODES[code][1] / "vocab.json"


def load(codes_root: Path, code: str) -> list[dict]:
    p = registry_path(codes_root, code)
    return json.loads(p.read_text(encoding="utf-8"))["words"] if p.exists() else []


def earlier_codes(code: str) -> list[str]:
    return CODE_ORDER[:CODE_ORDER.index(code)]


def hand_written_names(lean_root: Path) -> set[str]:
    """Names (in « ») declared by hand in Lean files outside Codes/: the words a `reuse` may point at."""
    names: set[str] = set()
    for p in lean_root.rglob("*.lean"):
        if "Codes" in p.relative_to(lean_root).parts:
            continue
        for m in re.finditer(r"^\s*(?:opaque|def|abbrev|axiom)\s+«([^»]+)»", p.read_text(encoding="utf-8"), re.M):
            names.add(m.group(1))
    return names


def merge(code: str, irs: list[IRFile], codes_root: Path, lean_root: Path, used_names: set[str]) -> tuple[list[dict], list[Issue]]:
    """Registry of `code` from its IR files in chunk order, plus the issues found against itself and earlier codes."""
    issues: list[Issue] = []
    prior = {w["ko"]: (c, w) for c in earlier_codes(code) for w in load(codes_root, c)}
    prior_en = {w["en"]: (c, w) for c in earlier_codes(code) for w in load(codes_root, c) if not w.get("reuse")}
    hand = hand_written_names(lean_root)
    words: dict[str, dict] = {}
    en_of: dict[str, str] = {}
    for ir in irs:
        for w in ir.words:
            where = f"{Path(ir.path).name}:{w.line} word {w.ko}"
            if w.reuse:
                last = w.en.rsplit(".", 1)[-1].strip("«»")
                if last != w.ko or last not in hand:
                    issues.append(Issue("other", "error", where, f"reuse target `{w.en}` is not a hand-written word «{w.ko}»"))
                    continue
            else:
                if not NAME_RE.match(w.en):
                    issues.append(Issue("other", "error", where, f"`{w.en}` is not an English UpperCamel identifier"))
                    continue
                if w.en in used_names:
                    issues.append(Issue("other", "error", where, f"`{w.en}` is also an article or assumption name"))
                    continue
            if w.ko in prior:
                pc, pw = prior[w.ko]
                if pw["en"] != w.en or bool(pw.get("reuse")) != w.reuse:
                    issues.append(Issue("other", "error", where, f"{w.ko} is `{pw['en']}` in {pc}: one Korean term, one identifier"))
                continue
            if not w.reuse and w.en in prior_en and prior_en[w.en][1]["ko"] != w.ko:
                issues.append(Issue("other", "error", where, f"`{w.en}` already means {prior_en[w.en][1]['ko']} in {prior_en[w.en][0]}"))
                continue
            if w.ko in words:
                if words[w.ko]["en"] != w.en:
                    issues.append(Issue("other", "error", where, f"{w.ko} was declared as `{words[w.ko]['en']}` before"))
                continue
            if w.en in en_of and en_of[w.en] != w.ko:
                issues.append(Issue("other", "error", where, f"`{w.en}` already means {en_of[w.en]}"))
                continue
            en_of[w.en] = w.ko
            words[w.ko] = {"ko": w.ko, "en": w.en, "gloss": w.gloss, "reuse": w.reuse, "chunk": ir.chunk or ""}
    return list(words.values()), issues


def render_for_brief(codes_root: Path, code: str) -> str:
    """The registry of the earlier codes and of `code` as lines `ko = En  (gloss)` for the chunk brief."""
    lines = []
    for c in earlier_codes(code) + [code]:
        ws = load(codes_root, c)
        if not ws:
            continue
        lines.append(f"[{c}]")
        for w in sorted(ws, key=lambda w: w["ko"]):
            tgt = f"reuse {w['en']}" if w.get("reuse") else w["en"]
            lines.append(f"{w['ko']} = {tgt}  ({w['gloss']})")
    return "\n".join(lines) if lines else "(registry is empty: you declare the first words)"


def write(codes_root: Path, code: str, words: list[dict]) -> Path:
    p = registry_path(codes_root, code)
    p.parent.mkdir(parents=True, exist_ok=True)
    doc = {"schema": SCHEMA, "code": code, "words": sorted(words, key=lambda w: w["ko"])}
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return p
