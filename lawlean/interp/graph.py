# SPDX-License-Identifier: Apache-2.0
"""The pinned corpus as the interpretations see it (laws, units, law names) and the reading of citations in their text
with the reference extractor of the graph stage."""
from __future__ import annotations

import re
from collections import Counter
from functools import lru_cache

from lawlean.corpus.ids import law_uid, normalize_title
from lawlean.graph.refs import Ctx, _strip_parens, iter_refs
from lawlean.quality.gosi import law_index, nearest_existing

from .job import Job, jsonl

RE_UID = re.compile(r"L\d{6}(?:\.[APIS]\d+(?:_\d+)?)*")
RE_ARTICLE_START = re.compile(r"(?:^|\s)(?=제\d+\s*(?:조|항|호|장|편|절))")
RE_BRACKETS = re.compile(r"[「」『』]")
LEVELS = {"A": "article", "P": "paragraph", "I": "item", "S": "subitem"}


def article_of(uid: str) -> str:
    """L011357.A15.P1.I3 -> L011357.A15; a law uid stays."""
    return ".".join(uid.split(".")[:2])


def ancestors(uid: str) -> list[str]:
    """The uid and every unit above it, down to the law: L1.A2.P3 -> [L1.A2.P3, L1.A2, L1]."""
    parts = uid.split(".")
    return [".".join(parts[:n]) for n in range(len(parts), 0, -1)]


def level_of(uid: str) -> str:
    parts = uid.split(".")
    return "law" if len(parts) == 1 else LEVELS.get(parts[-1][:1], "unit")


class Graph:
    """laws.jsonl and units.jsonl of a graph run, and the names a citation may use."""

    def __init__(self, job: Job, old_names: dict[str, str] | None = None, treaties=None) -> None:
        self.treaties = treaties      # LG8d option, off by default: a treaty index (extract.units.load_treaties)
        self.laws = job.laws()
        self.units: set[str] = set()
        self.deleted: set[str] = set()
        self.articles: Counter = Counter()        # law uid -> live articles
        for i, u in enumerate(jsonl(job.graph / "units.jsonl"), 1):
            if i % 5000 == 0:
                job.tick("read units", i)
            uid = u["uid"]
            self.units.add(uid)
            text = (u.get("text") or "").strip()
            if text.startswith("삭제") and len(text) <= 40:
                self.deleted.add(uid)
            elif u.get("kind") == "article":
                self.articles[uid.split(".")[0]] += 1
        self.index = law_index(list(self.laws.values()))
        self.old: dict[str, str] = {k: v for k, v in (old_names or {}).items() if k not in self.index}
        self.unresolved: Counter = Counter()
        self.law_by_id = {d["law_id"]: u for u, d in self.laws.items()}

    # ---- names
    def lookup(self, name: str) -> str | None:
        n = normalize_title(name)
        return self.index.get(n) or self.old.get(n)

    def resolve(self, name: str) -> str | None:
        found = self.lookup(name)
        if not found:
            self.unresolved[name.strip()] += 1
        return found

    def title(self, uid: str) -> str:
        return (self.laws.get(uid.split(".")[0]) or {}).get("title", "")

    # ---- citations
    def nearest(self, uid: str) -> str | None:
        return nearest_existing(uid, self.units)

    def cites(self, text: str) -> list[dict]:
        """Citations of statutes that carry a law name (「」 or before the article, or "같은 법"): {law_id, law_uid, uid,
        surface, name, old_name}. `uid` names the unit cited, or the law when no article follows."""
        out = []
        ctx = Ctx(law_id="", parent_law_id=None, root_law_id=None, article=(1, 0), lookup=self.lookup,
                  treaties=self.treaties)
        for r in iter_refs(text, ctx, self.resolve):
            via = r.via.split("+")[0]
            if r.kind != "ref" or via not in ("ext", "same_law") or not r.law_id or not r.law_id[0].isdigit():
                continue
            uid = r.target_uid()
            if uid:
                out.append({"law_id": r.law_id, "law_uid": law_uid(r.law_id), "uid": uid, "surface": r.surface,
                            "name": r.law_name or "", "old_name": normalize_title(r.law_name or "") in self.old,
                            "range_end": bool(r.range_end)})
        return out

    def related(self, text: str) -> list[dict]:
        """The `관련법령` field: entries "법령명  제N조(제목)" separated by " / ", with or without 「」."""
        out = []
        for seg in re.split(r"\s*/\s*|\n", text or ""):
            seg = seg.strip()
            if not seg or seg == "기타":
                continue
            if RE_BRACKETS.search(seg):
                out += self.cites(seg)
                continue
            m = RE_ARTICLE_START.search(seg)
            name = (seg[:m.start()] if m else seg).strip()
            if not name:
                continue
            rest = _strip_parens(seg[m.start():]).strip() if m else ""
            out += self.cites(f"「{name}」 {rest}".strip())
        return out

    def place(self, cite: dict) -> dict:
        """Add where in the corpus a citation lands: `unit` (the unit or the closest one above it that exists, "" for a
        law-only citation or a missing article), `exact`, `deleted`, `level` (what the text names), `law_in_corpus`."""
        uid = cite["uid"]
        found = self.nearest(uid) if "." in uid else None
        return {**cite, "level": level_of(uid), "unit": found or "", "exact": found == uid if found else False,
                "deleted": bool(found and found in self.deleted), "law_in_corpus": cite["law_uid"] in self.laws,
                "missing": "." in uid and found is None}
