# SPDX-License-Identifier: Apache-2.0
"""One row per pinned annex: its identity, the article it says it belongs to, the file it was read from and its blocks.

Every pinned annex gets a row, whatever happens: `status` is
  ok              text read
  deleted         the pinned title says the annex is deleted or moved away (no file is read)
  file_missing    no collected file
  title_mismatch  the official list has another annex under this number: the file is not used
  unreadable      the file's format is not read, or it is broken (`why`)
  image_only      the file holds pictures and no text
  object_only     the file holds equation or OLE objects and no text
  empty           the file holds neither text nor objects
  error           reading this annex failed (`why`); the run goes on
`objects` counts equations, pictures and OLE objects of a read file; `text_drawn_table` says a table is drawn with box
characters and therefore not read as a table."""
from __future__ import annotations

import html
import re
from pathlib import Path

from . import citations, pinned, store

RE_BOX = re.compile(r"[│┌┐└┘├┤┬┴┼─━┃]{3,}|│[^│\n]*│")
RE_GONE = re.compile(r"^\s*(?:\[[^\]]*\](?:으로|로)\s*이동|삭제)")
RE_PAREN = re.compile(r"[(（]([^()（）]*(?:\([^()]*\)[^()（）]*)*?)\s*(?:관련|관계)\s*[)）]")
GOOD = ("same", "citation_differs", "truncated", "similar")


def belongs_to(uid: str, title: str) -> dict | None:
    """The articles the title says the annex belongs to: "(제22조제1항 관련)". A citation without a prefix is the annex's
    own instrument and gets a unit id; "법 제5조" keeps the prefix (resolved against the parent law later)."""
    found = RE_PAREN.findall(title)
    if not found:
        return None
    cites = []
    for c in citations.parse(found[-1]):
        art = f"A{c.art}" + (f"_{c.branch}" if c.branch else "")
        cites.append({"surface": c.surface, "prefix": c.pre, "article": art, "paragraph": c.para or None,
                      "item": c.item or None, "uid": None if c.pre else f"{uid}.{art}"})
    return {"surface": found[-1].strip() + " 관련", "citations": cites} if cites else None


def source_of(annex: pinned.Annex, index: dict, files: Path) -> dict:
    """Which file belongs to a pinned annex: {"method", "path" or None, "listed_title", "title_match"}."""
    rows = index.get(annex.key) or []
    best = None
    for row in rows:
        m = pinned.title_match(annex.title, row.get("별표명", ""))
        if best is None or (m in GOOD and best[1] not in GOOD) or m == "same":
            best = (row, m)
    out = {"method": None, "path": None, "listed_title": None, "title_match": None}
    if best:
        row, m = best
        out.update(listed_title=row.get("별표명", ""), title_match=m)
        if m in GOOD:
            path = store.locate(files, row.get("별표서식파일링크"))
            if path:
                return dict(out, method="licbyl_mst_number", path=path)
    path = store.locate(files, annex.link)            # the file annex_fetch took from the pinned link
    if path:
        return dict(out, method="pinned_link", path=path)
    out["method"] = "licbyl_mst_number" if best else "none"
    return out


def title_in(doc_text: str, title: str) -> bool | None:
    """Whether the file itself shows the pinned title: the independent check of a match."""
    core = pinned.core(title)
    if not core:
        return None
    return core in pinned.norm(doc_text[:6000])


def head_text(blocks: list[dict]) -> str:
    """The first text of a file with every merged cell once."""
    out: list[str] = []
    for b in blocks[:12]:
        for c in ([b["text"]] if b["t"] == "p" else (c for r in b["rows"][:12] for c in r)):
            if c and (not out or out[-1] != c):
                out.append(c)
    return " ".join(out)


RE_FURNITURE = re.compile(r"⟦[^⟧]*⟧|■[^\n\[]{0,120}\[\s*별[^\]\n]{0,30}\](?:\s*<[^>\n]{0,60}>)?|[\s|]")


def body_text(text: str) -> str:
    """The text without object marks, white space and the head line "■ <law> [별표 N] <개정 ...>". Only the head itself
    goes: a whole annex may stand in one table cell, on the line of its head."""
    return RE_FURNITURE.sub("", text)


RECORD_VERSION = 2       # 2: table blocks may carry `paras`, the paragraphs of the cells that have two or more


def blank_row(annex: pinned.Annex) -> dict:
    """The row of an annex before anything is known about its file."""
    return {"version": RECORD_VERSION, "id": annex.id, "law_uid": annex.uid, "law": annex.law, "level": annex.level, "mst": annex.mst,
           "number": annex.number, "branch": annex.branch, "title": annex.title, "corpus_file": annex.file,
           "belongs_to": belongs_to(annex.uid, annex.title), "referred_by": [], "source_file": None, "sha256": None,
           "match_method": None, "title_match": None, "listed_title": None, "title_in_file": None, "format": None,
           "status": None, "why": "", "objects": {}, "text_drawn_table": False, "blocks": []}


def read_annex(annex: pinned.Annex, index: dict, files: Path) -> dict:
    row = blank_row(annex)
    if RE_GONE.match(html.unescape(annex.title)):
        return dict(row, status="deleted")
    src = source_of(annex, index, files)
    row.update(match_method=src["method"], title_match=src["title_match"], listed_title=src["listed_title"])
    if src["path"] is None:
        status = "title_mismatch" if src["title_match"] and src["title_match"] not in GOOD else "file_missing"
        return dict(row, status=status)
    doc, rec = store.open_doc(src["path"], marks=True)
    row.update(source_file=rec["file"], sha256=rec["sha256"], format=rec["format"], why=rec["why"], objects=doc.objects,
               blocks=doc.blocks)
    if doc.status != "ok":
        return dict(row, status="unreadable", why=f"{doc.status}: {doc.why}")
    text = doc.text()
    plain = body_text(text)
    if not plain and not doc.objects:
        return dict(row, status="empty")
    if len(plain) - len(pinned.norm(annex.title)) < 10 and doc.objects:
        return dict(row, status="image_only" if doc.objects.get("picture") else "object_only")
    row["title_in_file"] = title_in(head_text(doc.blocks), annex.title)
    row["text_drawn_table"] = any(b["t"] == "p" and RE_BOX.search(b["text"]) for b in doc.blocks)
    return dict(row, status="ok")


# ---- which units refer to an annex (the graph's attachment edges) ----------------------------------------------
RE_SURFACE = re.compile(r"별표\s*(\d+)(?:의(\d+))?")


def references(edges, annex_ids: set[str]) -> dict[str, list[str]]:
    """annex id -> uids of the units whose text names it, from stage 02 edges of kind "attachment". An edge points at
    the citing instrument's own annex; a number with no annex there is not guessed."""
    out: dict[str, set[str]] = {}
    for e in edges:
        if e.get("kind") != "attachment":
            continue
        m = RE_SURFACE.match(e.get("surface", ""))
        if not m:
            continue
        aid = f"{e.get('dst_law')}.T{int(m[1])}" + (f"_{int(m[2])}" if m[2] else "")
        if aid in annex_ids:
            out.setdefault(aid, set()).add(e["src"])
    return {k: sorted(v) for k, v in out.items()}
