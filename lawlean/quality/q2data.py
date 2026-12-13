# SPDX-License-Identifier: Apache-2.0
"""Loading shared by the Q2 analyses: the recovered sym run and the stage 01–02 outputs it was built from.
Both are read-only."""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

from lawlean.lean import defects, propfm

from .grounding import RE_ATOM  # noqa: F401  (re-exported for the analyses)

LOGIC_FIELDS = ("subject", "cond", "act", "exempt", "alt")
RE_UNIT = re.compile(r"^[LROJ]\d+\.A\d+(?:_\d+)?")


def art(uid: str | None) -> str:
    """Article of a unit uid ("" for a whole law or nothing)."""
    m = RE_UNIT.match(uid or "")
    return m.group(0) if m else ""


def jsonl(path: Path):
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            yield json.loads(line)


class Answers:
    """accepted / rejected: article → the accepted answer, or the last parsed answer of a rejected article."""

    def __init__(self, run: Path) -> None:
        self.plan: list[tuple[str, str]] = []
        for line in (run / "plan.tsv").read_text(encoding="utf-8").splitlines()[1:]:
            key, law = line.split("\t")[:2]
            self.plan.append((key, law))
        self.accepted: dict[str, dict] = {}
        self.rejected: dict[str, dict] = {}
        for r in jsonl(run / "answers.jsonl"):
            key, ans = r["key"], r.get("answer")
            if not isinstance(ans, dict):
                continue
            slim = {"law": r["law"], "answer": ans, "bcid": r.get("bcid") or ""}
            if r.get("ok"):
                old = self.accepted.get(key)
                part = r.get("part") or {}
                slim["new_vocab"] = part.get("vocab") or []
                slim["bcid"] = slim["bcid"] or (old or self.rejected.get(key) or {}).get("bcid", "")
                self.accepted[key] = slim
                self.rejected.pop(key, None)
            elif key not in self.accepted:
                self.rejected[key] = slim
        self.unanswered = [k for k, _ in self.plan if k not in self.accepted and k not in self.rejected]


class Lean:
    """The law-group documents the .lean files are emitted from."""

    def __init__(self, run: Path) -> None:
        self.docs = {p.stem: json.loads(p.read_text(encoding="utf-8")) for p in sorted((run / "lean").glob("*.json"))}
        self.vocab: dict[str, dict[str, dict]] = {g: {v["name"]: v for v in d.get("vocab") or []}
                                                  for g, d in self.docs.items()}
        self.group_of_law: dict[str, str] = {}
        self.items: dict[str, list[tuple[str, dict]]] = defaultdict(list)   # article → [(kind, item)]
        self.item_article: dict[str, str] = {}                              # "L….A3.N1" → article
        for g, d in self.docs.items():
            for kind in ("norms", "sanctions", "deemings"):
                for it in d.get(kind) or []:
                    a = art(it.get("src"))
                    if not a:
                        continue
                    law = a.split(".")[0]
                    self.group_of_law.setdefault(law, g)
                    self.items[a].append((kind, it))
                    if it.get("id"):
                        self.item_article[defects._full_uid(it["id"], law)] = a


def formulas(kind: str, item: dict) -> list[str]:
    keys = {"norms": LOGIC_FIELDS, "sanctions": ("subject", "trigger"), "deemings": ("who",)}[kind]
    out = [str(item[k]) for k in keys if item.get(k)]
    if kind == "sanctions":
        out += [str(c["when"]) for c in item.get("cap") or [] if isinstance(c, dict) and c.get("when")]
    return out


def symbols(texts: list[str]) -> set[str]:
    return {n for t in texts for n in RE_ATOM.findall(t) if n not in defects.CORE_ROLES}


def item_refs(law: str, text: str) -> list[str]:
    """Full ids named by @breach/@unlicensed/@trigger in a formula."""
    try:
        tree = propfm.parse(text)
    except Exception:   # noqa: BLE001
        return []
    return [defects._full_uid(r[2], law) for r in defects._refs(tree)] if tree else []


class Corpus:
    """Statute texts, defined terms and 02 edges of the pipeline out directory."""

    def __init__(self, out: Path, edges: bool = True) -> None:
        self.laws = {r["uid"]: r for r in jsonl(out / "laws.jsonl")}
        self.article: dict[str, list[str]] = defaultdict(list)   # article → title and unit texts
        self.units: dict[str, list[tuple[str, str]]] = defaultdict(list)   # article → [(uid, text)]
        for u in jsonl(out / "units.jsonl"):
            a = art(u["uid"])
            if not a or u.get("deleted") or not a.startswith("L"):
                continue
            text = u.get("text") or ""
            self.article[a] += [t for t in (u.get("title"), text) if t]
            self.units[a].append((u["uid"], text))
        self.law_articles: dict[str, list[str]] = defaultdict(list)
        for a in self.article:
            self.law_articles[a.split(".")[0]].append(a)
        self.terms: dict[str, dict] = {}
        self.law_terms: dict[str, list[dict]] = defaultdict(list)
        for t in jsonl(out / "terms.jsonl"):
            self.terms[t["id"]] = t
            self.law_terms[t["law_uid"]].append(t)
        self.used_terms: dict[str, set[str]] = defaultdict(set)
        for r in jsonl(out / "term_uses.jsonl"):
            self.used_terms[art(r["src"])].add(r["term_id"])
        self.edges: dict[str, list[dict]] = defaultdict(list)
        if edges:
            for e in jsonl(out / "edges.jsonl"):
                if e["kind"] in ("ref", "mutatis"):
                    self.edges[art(e["src"])].append(e)

    def text(self, a: str) -> str:
        return " ".join(self.article.get(a, ()))
