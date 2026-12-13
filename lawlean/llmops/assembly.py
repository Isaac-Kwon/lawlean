# SPDX-License-Identifier: Apache-2.0
"""Candidate-constrained assembly (13_sym_run --candidates, PLAN B2.2).

The packet lists span candidates (C1 …, from lawlean.nlp.clauses) and defined terms in scope (D1 …). Each norm
picks `subject_ref`, `tgt` and `obj` among those ids, or writes "new:<phrase>" (the phrase must occur in the
article). resolve() replaces the ids with their text and records where each one came from.

Scope of a chosen phrase, first hit wins:
  article   defined inside this article
  cited     defined in a law this article cites
  law       defined in this law (or its parent law)
  new       no definition → pool of new-definition candidates (newdefs.jsonl)
Several definitions in the winning scope are all kept (`senses`).

The pool is merged across laws by merge_pool: one entry per term; a term used by two or more laws is "merged"
(still a review candidate: undefined common nouns are not treated as one vocabulary symbol); a term that has
several different definitions somewhere is "split", one entry per definition.
"""
from __future__ import annotations

import re

from lawlean.corpus.ids import make_uid
from lawlean.nlp.clauses import analyze
from lawlean.quality.grounding import RE_ATOM, norm

FIELDS = ("subject_ref", "tgt", "obj")
CID = re.compile(r"^[CD]\d+$")
MAX_CANDIDATES = 120
ROLE_KO = {"subject": "주어", "object": "목적어", "target": "상대·방향"}
SCOPE_KO = {"article": "이 조문", "cited": "인용 법령", "law": "이 법령", "new": "새 용어"}


def _walk(node: dict, parts: list):
    p = parts + [(node["kind"], node["num"], node["branch"])]
    yield node, p
    for c in node.get("children") or []:
        yield from _walk(c, p)


def article_text(art: dict) -> str:
    return " ".join(n.get("text") or "" for n, _ in _walk(art, []))


def candidates(art: dict, lid: str) -> list[dict]:
    """[{id, unit, roles, text}] in text order; one id per distinct phrase."""
    seen: dict[str, dict] = {}
    for node, parts in _walk(art, []):
        if not node.get("text"):
            continue
        uid = make_uid(lid, parts)
        for clause in analyze(node["text"]):
            for c in clause["candidates"]:
                key = norm(c["text"])
                if not key:
                    continue
                if key not in seen:
                    if len(seen) >= MAX_CANDIDATES:
                        continue
                    seen[key] = {"id": f"C{len(seen) + 1}", "unit": uid, "roles": [], "text": c["text"]}
                if c["role"] not in seen[key]["roles"]:
                    seen[key]["roles"].append(c["role"])
    return list(seen.values())


class Terms:
    """Defined terms by law and by defining article, and the laws an article cites."""

    def __init__(self, store) -> None:
        store._load_graph()     # noqa: SLF001
        self.store = store
        self.by_law: dict[str, list[dict]] = {}
        self.by_article: dict[str, list[dict]] = {}
        for t in sorted(store._terms.values(), key=lambda t: t["id"]):     # noqa: SLF001
            self.by_law.setdefault(t.get("law_uid", ""), []).append(t)
            self.by_article.setdefault(t.get("article", ""), []).append(t)

    def cited_laws(self, art_uid: str, law: str) -> list[str]:
        dst = (e.get("dst") or "" for e in self.store.edges_from(art_uid) if e["kind"] == "ref")
        return sorted({d.split(".")[0].split("@")[0] for d in dst if d} - {law})

    def scopes(self, law: str, parent: str, art_uid: str) -> list[tuple[str, list[dict]]]:
        cited = [t for x in self.cited_laws(art_uid, law) for t in self.by_law.get(x, [])]
        own = [t for x in dict.fromkeys(x for x in (law, parent) if x) for t in self.by_law.get(x, [])]
        return [("article", self.by_article.get(art_uid, [])), ("cited", cited), ("law", own)]

    def definitions(self) -> dict[str, list[str]]:
        """term → distinct definition texts anywhere (for splitting the pool)."""
        out: dict[str, dict] = {}
        for ts in self.by_law.values():
            for t in ts:
                if t.get("definition_text"):
                    out.setdefault(norm(t["term"]), {})[t["definition_text"]] = None
        return {k: list(v) for k, v in out.items()}


def scope_of(phrase: str, scopes: list[tuple[str, list[dict]]]) -> tuple[str, list[str]]:
    """(scope, defining units). A term matches a phrase that equals it or ends with it ('해당 개인정보')."""
    p = norm(phrase)
    for name, terms in scopes:
        hit = [t for t in terms if norm(t["term"]) == p]
        if not hit:
            tails = [t for t in terms if len(norm(t["term"])) > 1 and p.endswith(norm(t["term"]))]
            longest = max((len(norm(t["term"])) for t in tails), default=0)
            hit = [t for t in tails if len(norm(t["term"])) == longest]
        if hit:
            return name, sorted({t["defined_in"] for t in hit})
    return "new", []


class Context:
    """What one article's answer may choose from."""

    def __init__(self, terms: Terms, law: str, parent: str, art_uid: str, art: dict) -> None:
        self.law, self.art_uid = law, art_uid
        self.text = article_text(art)
        self.scopes = terms.scopes(law, parent, art_uid)
        self.cands = candidates(art, terms.store.base(law))
        flat = norm(self.text)
        self.defs: list[dict] = []
        seen: set[str] = set()
        for name, ts in self.scopes:
            for t in ts:
                k = norm(t["term"])
                if k not in seen and (name == "article" or k in flat):
                    seen.add(k)
                    self.defs.append({"id": f"D{len(self.defs) + 1}", "term": t["term"], "scope": name,
                                      "defined_in": t["defined_in"]})

    def block(self) -> str:
        lines = ["[후보 — subject_ref·tgt·obj 는 아래 id 중에서 고른다]"]
        for c in self.cands:
            scope, where = scope_of(c["text"], self.scopes)
            tag = f" (정의: {SCOPE_KO[scope]} {', '.join(where[:3])})" if where else ""
            lines.append(f"  {c['id']} {'/'.join(ROLE_KO[r] for r in c['roles'])} [{c['unit']}] {c['text']}{tag}")
        if self.defs:
            lines.append("[후보 — 범위 안의 정의어]")
            lines += [f"  {d['id']} {d['term']} ({SCOPE_KO[d['scope']]} {d['defined_in']})" for d in self.defs]
        return "\n".join(lines)

    def _pick(self, value: str) -> tuple[dict | None, str]:
        """(reference, error)."""
        if CID.match(value):
            hit = next((x for x in self.cands + self.defs if x["id"] == value), None)
            if not hit:
                return None, f"후보에 없는 id {value}"
            phrase = hit.get("text") or hit["term"]
        elif value.startswith("new:"):
            phrase = value[4:].strip()
            if not phrase or norm(phrase) not in norm(self.text):
                return None, f"'{value}': new: 뒤의 말은 이 조문 원문에 그대로 있어야 한다"
        else:
            return None, f"'{value}' 는 후보 id(C…, D…)나 new:<원문 말> 이 아니다"
        scope, where = scope_of(phrase, self.scopes)
        ref = {"id": value if CID.match(value) else "new", "text": phrase, "scope": scope}
        if where:
            ref["defined_in"] = where
        return ref, ""

    def resolve(self, answer: dict) -> list[str]:
        """Check every norm's choices; only when all are valid, replace ids with text and record the refs.
        Running it again on a resolved answer changes nothing."""
        errs: list[str] = []
        todo = []
        for n in answer.get("norms") or []:
            if not isinstance(n, dict) or n.get("skip") or n.get("kind") in ("delegation", "sanction", "deeming",
                                                                             "definition", "mutatis"):
                continue
            refs = {}
            done = n.get("refs") or {}
            for f in FIELDS:
                v = str(n.get(f) or "").strip()
                if f in done and v in (done[f]["id"], done[f]["text"]):
                    refs[f] = done[f]
                    continue
                ref, err = self._pick(v)
                if err:
                    errs.append(f"{n.get('slot')}: {f} — {err}")
                else:
                    refs[f] = ref
            s = refs.get("subject_ref")
            if s and not _names(str(n.get("subject") or ""), s["text"]):
                errs.append(f"{n.get('slot')}: subject 식의 술어가 subject_ref '{s['text']}' 와 맞지 않는다")
            todo.append((n, refs))
        if errs:
            return errs
        for n, refs in todo:
            n["refs"] = refs
            for f in ("tgt", "obj"):
                n[f] = refs[f]["text"]
        return []


def _names(formula: str, phrase: str) -> bool:
    """Some predicate of the formula shares two consecutive characters with the phrase."""
    p = norm(phrase)
    grams = {p[i:i + 2] for i in range(len(p) - 1)} or {p}
    return any(g in norm(name) for name in RE_ATOM.findall(formula) for g in grams)


# ---------------------------------------------------------------- pool of new definitions
def pool_entries(rows: list[dict]) -> list[dict]:
    """New-definition candidates of accepted answers: one per (law, article, phrase)."""
    out = {}
    for r in rows:
        for n in (r.get("answer") or {}).get("norms") or []:
            for ref in (n.get("refs") or {}).values() if isinstance(n, dict) else []:
                if ref["scope"] == "new":
                    out[(r["law"], r["key"], norm(ref["text"]))] = {"term": ref["text"], "law": r["law"],
                                                                    "article": r["key"]}
    return [out[k] for k in sorted(out)]


def merge_pool(entries: list[dict], definitions: dict[str, list[str]]) -> list[dict]:
    by_term: dict[str, list[dict]] = {}
    for e in entries:
        by_term.setdefault(norm(e["term"]), []).append(e)
    out = []
    for key in sorted(by_term):
        es = by_term[key]
        base = {"term": es[0]["term"], "laws": sorted({e["law"] for e in es}),
                "articles": sorted({e["article"] for e in es})}
        senses = definitions.get(key, [])
        if len(senses) > 1:
            out += [dict(base, status="split", sense=i + 1, definition=d) for i, d in enumerate(senses)]
        else:
            out.append(dict(base, status="merged" if len(base["laws"]) > 1 else "single",
                            **({"definition": senses[0]} if senses else {})))
    return out
