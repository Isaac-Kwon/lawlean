# SPDX-License-Identifier: Apache-2.0
"""Every `Source` literal in the hand-written Lean foundation matches the pinned corpus text.

A `Source` is written ⟨"L001444.A12.P3", "체포ㆍ구속…"⟩ (Lawlean.Foundation.Basic). This test parses the statute
file of each law with lawlean.corpus.parse and compares the unit text (amendment tags removed, whitespace
collapsed) with the literal. Skips when the corpus is not checked out.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from lawlean.corpus import parse

ROOT = Path(__file__).resolve().parents[2]
LEAN_DIRS = [ROOT / "lean" / "Lawlean" / d for d in ("Foundation", "Constitution", "CivilAct")]
# hand-written examples outside those directories that also quote statute text
LEAN_FILES = [ROOT / "lean" / "Lawlean" / "Examples" / "PIPA_A15_Reading.lean"]
# law id -> statute file under legalize-kr/kr (the frontmatter 법령ID is checked too)
LAW_FILES = {
    "001444": "대한민국헌법/헌법.md",
    "001362": "행정절차법/법률.md",
    "014041": "행정기본법/법률.md",
    "001706": "민법/법률.md",
    "011357": "개인정보보호법/법률.md",
    "011468": "개인정보보호법/시행령.md",
}
RE_SOURCE = re.compile(r'⟨\s*"(L\d{6}(?:\.[A-Z]\d+(?:_\d+)?)+)"\s*,\s*"((?:[^"\\]|\\.)*)"\s*⟩')
RE_SEG = re.compile(r"([APIS])(\d+)(?:_(\d+))?")


def corpus_root() -> Path | None:
    for p in ROOT.parents:
        c = p / "data" / "legalize-kr" / "kr"
        if c.is_dir():
            return c
    return None


def lean_sources() -> list[tuple[str, str, str]]:
    out = []
    files = [f for d in LEAN_DIRS if d.is_dir() for f in sorted(d.rglob("*.lean"))]
    for f in files + [f for f in LEAN_FILES if f.is_file()]:
        text = f.read_text(encoding="utf-8")
        for m in RE_SOURCE.finditer(text):
            lit = m.group(2).replace('\\"', '"').replace("\\\\", "\\")
            out.append((f.relative_to(ROOT).as_posix(), m.group(1), lit))
    return out


def unit_texts(path: Path, law_id: str) -> dict[str, str]:
    d = parse.parse_file(path)
    assert str(d["meta"].get("법령ID")).zfill(6) == law_id, f"{path} is not law {law_id}"
    out: dict[str, str] = {}

    def seg(kind: str, n: dict) -> str:
        return f"{kind}{n['num']}" + (f"_{n['branch']}" if n["branch"] else "")

    def walk(node: dict, uid: str) -> None:
        out[uid] = node["text"]
        for c in node["children"]:
            kind = {"paragraph": "P", "item": "I", "subitem": "S"}[c["kind"]]
            walk(c, f"{uid}.{seg(kind, c)}")

    for a in d["articles"]:
        walk(a, f"L{law_id}.{seg('A', a)}")
    return out


SOURCES = lean_sources()


def test_sources_found():
    assert len(SOURCES) >= 10, "the Source pattern no longer matches the Lean files"


@pytest.mark.parametrize("law_id", sorted({uid[1:7] for _, uid, _ in SOURCES}))
def test_sources_match_corpus(law_id):
    root = corpus_root()
    if root is None:
        pytest.skip("pinned legalize-kr corpus not found")
    assert law_id in LAW_FILES, f"add the statute file of L{law_id} to LAW_FILES"
    units = unit_texts(root / LAW_FILES[law_id], law_id)
    bad = []
    for file, uid, lit in SOURCES:
        if uid[1:7] != law_id:
            continue
        got = units.get(uid)
        if got is None:
            bad.append(f"{file}: {uid} not in corpus")
        elif got != re.sub(r"\s+", " ", lit).strip():
            bad.append(f"{file}: {uid}\n  lean:   {lit}\n  corpus: {got}")
    assert not bad, "\n".join(bad)


def test_uids_unique_per_file():
    seen: dict[tuple[str, str], str] = {}
    for file, uid, lit in SOURCES:
        prev = seen.setdefault((file, uid), lit)
        assert prev == lit, f"{file}: {uid} has two different texts"
