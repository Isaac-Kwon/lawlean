# SPDX-License-Identifier: Apache-2.0
"""FN3: which statute units (조/항/호) a no-harness Lean file covers.

A no-harness file has no IR, so evidence is loose. Per unit of a units listing (records with unit_id, kind,
label_ko, text) two kinds of evidence are combined:

  markers  article/paragraph numbers in declaration or field names (`art12_3`), in the lead of a docstring
           (`/-- 제12조 ③ ...`, `/-- 12③ 단서: ...`), or mentioned in any comment (`-- ... (12④⑥)`);
  text     overlap of the unit text with comments (3-gram containment of the normalised Korean text).

Status per unit:
  covered  a name marker, or a docstring that leads with the reference, or the text quoted (>= 0.8)
  likely   a mention only, or partial text overlap (>= 0.5 in one comment, >= 0.8 scattered over all comments),
           or an article-level name (`art16`) for a unit of that article that is not otherwise evidenced
  missing  nothing found
A missing unit is a review candidate for the next run, not an error: the file may formalise it without saying so.
"""
from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

from lawlean.nh import leanscan
from lawlean.nh.leanscan import Ref

STRONG, LEAD, MENTION, ARTICLE_NAME = "name", "lead", "mention", "article_name"
_UID = re.compile(r"A(\d+)(?:_(\d+))?(?:\.P(\d+))?(?:\.I(\d+))?")
TEXT_COVERED, TEXT_LIKELY, TEXT_GLOBAL = 0.8, 0.5, 0.8
LEAD_WINDOW = 30           # a reference within the first characters of a docstring leads it


def normalise(s: str) -> str:
    """Hangul syllables, Hanja and ASCII alphanumerics only, lower case: wording, not layout or labels."""
    s = unicodedata.normalize("NFC", s)
    return "".join(c.lower() for c in s if "가" <= c <= "힣" or "一" <= c <= "鿿" or (c.isascii() and c.isalnum()))


def shingles(norm: str, n: int = 3) -> set[str]:
    if len(norm) < n:
        return {norm} if norm else set()
    return {norm[i:i + n] for i in range(len(norm) - n + 1)}


def containment(unit: set[str], chunk: set[str]) -> float:
    return len(unit & chunk) / len(unit) if unit else 0.0


@dataclass
class Unit:
    unit_id: str
    kind: str
    label_ko: str
    text: str
    article: int
    gaji: int | None
    para: int | None
    item: int | None
    n_children: int = 0

    @property
    def key(self) -> tuple:
        return (self.article, self.gaji, self.para, self.item)


def parse_uid(uid: str) -> tuple[int, int | None, int | None, int | None] | None:
    m = _UID.search(uid)
    if not m:
        return None
    a, g, p, i = m.groups()
    return int(a), int(g) if g else None, int(p) if p else None, int(i) if i else None


def load_units(path: Path, articles: tuple[int, int] | None = None, with_text_only: bool = True) -> list[Unit]:
    """Units of a listing (`units_<code>.jsonl`) that carry text: paragraphs, items, and articles without
    paragraphs. Deleted units are left out. `articles` limits the article numbers (inclusive)."""
    recs = [json.loads(l) for l in Path(path).read_text(encoding="utf-8").splitlines() if l.strip()]
    out = []
    for r in recs:
        k = parse_uid(r["unit_id"])
        if not k or r.get("deleted"):
            continue
        if articles and not (articles[0] <= k[0] <= articles[1]):
            continue
        if with_text_only and not (r.get("text") or "").strip():
            continue
        out.append(Unit(r["unit_id"], r["kind"], r.get("label_ko") or r.get("label") or "", r.get("text") or "",
                        k[0], k[1], k[2], k[3], len(r.get("children") or [])))
    return out


@dataclass
class Evidence:
    kind: str                # name | lead | mention | article_name | text
    file: str
    line: int
    score: float | None = None
    detail: str = ""

    def as_json(self) -> dict:
        d = {"kind": self.kind, "file": self.file, "line": self.line, "detail": self.detail}
        if self.score is not None:
            d["score"] = round(self.score, 3)
        return d


@dataclass
class Index:
    """What the Lean files say, in a form that can be matched against units."""
    chunks: list[tuple[str, int, set[str], list[tuple[Ref, int, str]]]] = field(default_factory=list)
    names: list[tuple[Ref, str, int, str]] = field(default_factory=list)       # (ref, file, line, name)
    all_shingles: set[str] = field(default_factory=set)


def build_index(files: Iterable[Path], names_of: dict[str, str] | None = None) -> Index:
    idx = Index()
    for f in files:
        label = str((names_of or {}).get(str(f), f.name))
        sc = leanscan.scan(Path(f).read_text(encoding="utf-8"), label)
        for d in sc.decls:
            for r in leanscan.name_refs(d.name):
                idx.names.append((r, label, d.line, d.full))
        for c in sc.comments:
            if c.kind == "mod" and not c.text:
                continue
            refs = []
            for r, pos in leanscan.comment_refs(c.text):
                kind = LEAD if c.kind in ("doc", "block", "mod") and pos <= LEAD_WINDOW else MENTION
                if c.kind == "line" and pos <= 3:
                    kind = LEAD
                refs.append((r, pos, kind))
            sh = shingles(normalise(c.text))
            idx.chunks.append((label, c.line, sh, refs))
            idx.all_shingles |= sh
    return idx


def _matches(r: Ref, u: Unit) -> bool:
    return r.article == u.article and (r.gaji or None) == u.gaji and r.para == u.para and r.item == u.item


def _article_level(r: Ref, u: Unit) -> bool:
    return r.article == u.article and (r.gaji or None) == u.gaji and r.para is None


def _para_level(r: Ref, u: Unit) -> bool:
    return r.article == u.article and (r.gaji or None) == u.gaji and r.para == u.para and r.para is not None \
        and r.item is None and u.item is not None


def classify(u: Unit, idx: Index) -> dict:
    sh = shingles(normalise(u.text))
    ev: list[Evidence] = []
    best_text, best_where = 0.0, None
    marked: set[str] = set()
    strongest = 0                       # 3 name, 2 lead, 1 mention
    for r, f, line, nm in idx.names:
        if _matches(r, u):
            ev.append(Evidence(STRONG, f, line, None, nm))
            strongest = 3
    for f, line, csh, refs in idx.chunks:
        score = containment(sh, csh)
        if score > best_text:
            best_text, best_where = score, (f, line)
        hit = [(r, pos, kind) for r, pos, kind in refs if _matches(r, u)]
        if hit:
            kind = LEAD if any(k == LEAD for _, _, k in hit) else MENTION
            strongest = max(strongest, 2 if kind == LEAD else 1)
            marked |= csh
            ev.append(Evidence(kind, f, line, score, ""))
    marked_score = containment(sh, marked) if marked else 0.0
    glob = containment(sh, idx.all_shingles) if len(normalise(u.text)) >= 12 else 0.0
    text = max(best_text, marked_score)
    if text >= 0.3 and best_where:
        ev.append(Evidence("text", best_where[0], best_where[1], best_text, "best comment"))
    elif marked_score >= 0.3:
        ev.append(Evidence("text", "", 0, marked_score, "comments citing the unit"))
    article_only = [(f, line, nm) for r, f, line, nm in idx.names if _article_level(r, u) or _para_level(r, u)]
    status = "missing"
    if strongest == 3 or strongest == 2 or text >= TEXT_COVERED:
        status = "covered"
    elif strongest == 1 or text >= TEXT_LIKELY or glob >= TEXT_GLOBAL:
        status = "likely"
        if glob >= TEXT_GLOBAL and not strongest and text < TEXT_LIKELY:
            ev.append(Evidence("text", "", 0, glob, "scattered over all comments"))
    elif article_only and (u.para is None or text >= 0.3):
        status = "likely"
    if status == "missing" and article_only:
        ev.append(Evidence(ARTICLE_NAME, article_only[0][0], article_only[0][1], None, article_only[0][2]))
    elif status == "likely" and not ev and article_only:
        ev.append(Evidence(ARTICLE_NAME, article_only[0][0], article_only[0][1], None, article_only[0][2]))
    return {"unit_id": u.unit_id, "kind": u.kind, "label_ko": u.label_ko, "status": status,
            "text_score": round(text, 3), "evidence": [e.as_json() for e in ev]}


def coverage(units: list[Unit], files: Iterable[Path], names_of: dict[str, str] | None = None) -> list[dict]:
    idx = build_index(files, names_of)
    return [classify(u, idx) for u in units]


def summarise(rows: list[dict]) -> dict:
    by_status: dict[str, int] = {}
    by_article: dict[str, dict[str, int]] = {}
    for r in rows:
        by_status[r["status"]] = by_status.get(r["status"], 0) + 1
        k = parse_uid(r["unit_id"])
        a = by_article.setdefault(f"A{k[0]}" + (f"_{k[1]}" if k[1] else ""), {})
        a[r["status"]] = a.get(r["status"], 0) + 1
    return {"units": len(rows), "by_status": by_status,
            "missing": [r["unit_id"] for r in rows if r["status"] == "missing"],
            "likely": [r["unit_id"] for r in rows if r["status"] == "likely"],
            "by_article": by_article}
