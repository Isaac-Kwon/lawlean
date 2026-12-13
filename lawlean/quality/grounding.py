# SPDX-License-Identifier: Apache-2.0
"""Grounding check (PLAN Q1.4): every predicate and phrase of a sym answer must come from somewhere.

A term used in subject / cond / act / tgt / obj (also exempt, alt) is grounded when it is found in
  the article text ∪ defined terms the packet lists ∪ definitions of cited laws ∪ base vocabulary ∪ glossary.
Otherwise it is reported as "ungrounded": a review candidate, not an error. Each finding says whether the
term occurs elsewhere in the same law ("elsewhere_in_law") or nowhere in it ("not_in_law").

Matching: spaces, middle dots and underscores are ignored; a term counts when it is a substring of the
sources, or all its content morphemes occur there (유출항목 = 유출 + 항목). Names of actors and bodies
(…장, …장관, …감, …청, …지사, …위원회) must occur as written: composing one from parts is exactly what to catch.

  python -m lawlean.quality.grounding --run <dir> [--out <rule-run dir>] [--glossary file.tsv]

<dir> holds answers.jsonl (13_sym_run) or *.sym.json files.
"""
from __future__ import annotations

import argparse
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path
from typing import Iterable

from .runio import ROOT, Run, workspace

FIELDS = ("subject", "cond", "act", "exempt", "alt")
PHRASES = ("tgt", "obj")
CORE_ROLES = {"행위자", "상대방", "대상", "내용"}
GENERIC = {"행위", "사건", "해당", "관련", "대상", "사실", "여부", "사람", "자", "것", "일", "그", "밖"}
RE_ATOM = re.compile(r"(?<![@\w\[.])([가-힣A-Za-z_][0-9A-Za-z_가-힣·ㆍ]*)\s*\(")
RE_OF_HEAD = re.compile(r"의\s+장")   # "지방자치단체의 장" names the actor 지방자치단체장 ("의장" is a chair)
RE_ACTOR = re.compile(r"(장|장관|감|청|지사|위원회)$")
_CONTENT = ("NNG", "NNP", "NNB", "NR", "XR", "VV", "VA", "SL", "SN")


def norm(s: str) -> str:
    return re.sub(r"[\s_ㆍ·・‧]+", "", unicodedata.normalize("NFC", s or ""))


def morphemes(s: str) -> list[str]:
    from lawlean.nlp.clauses import kiwi
    return [t.form for t in kiwi().tokenize(s) if t.tag.split("-")[0] in _CONTENT]


class Sources:
    """Union of the texts a term may come from."""

    def __init__(self, texts: Iterable[str]) -> None:
        texts = [t for t in texts if t]
        self.flat = norm(" ".join(texts))
        heads = [RE_OF_HEAD.sub("장", t) for t in texts if RE_OF_HEAD.search(t)]
        if heads:
            self.flat += "\x00" + norm(" ".join(heads))
        self.lemmas = {m for t in texts for m in morphemes(t)}

    def has(self, term: str) -> bool:
        key = norm(term)
        if not key or key in self.flat or key in GENERIC:
            return True
        if RE_ACTOR.search(key):
            return False
        parts = morphemes(term.replace("_", " "))
        return bool(parts) and all(p in self.lemmas or p in GENERIC or (len(p) > 1 and norm(p) in self.flat)
                                   for p in parts)


def terms_of(norm_row: dict) -> list[tuple[str, str]]:
    """[(field, term)] of one norm."""
    out = []
    for f in FIELDS:
        for name in RE_ATOM.findall(str(norm_row.get(f) or "")):
            if name not in CORE_ROLES:
                out.append((f, name))
    axes = norm_row.get("axes") or {}
    for f in PHRASES:
        v = norm_row.get(f) or axes.get(f)
        if isinstance(v, str) and v.strip():
            out.append((f, v.strip()))
    return list(dict.fromkeys(out))


def check(answer: dict, sources: Sources, law_sources: Sources | None = None) -> list[dict]:
    """Ungrounded terms of one article answer. A symbol declared with a quoted `phrase` that is in the
    sources is grounded by that phrase."""
    phrased = {v.get("name") for v in answer.get("vocab") or []
               if isinstance(v, dict) and v.get("phrase") and norm(v["phrase"]) in sources.flat}
    found = []
    for i, n in enumerate(answer.get("norms") or []):
        if not isinstance(n, dict):
            continue
        for field, term in terms_of(n):
            if term in phrased or sources.has(term):
                continue
            where = "elsewhere_in_law" if law_sources and law_sources.has(term) else "not_in_law"
            found.append({"slot": n.get("slot") or n.get("id") or str(i), "field": field, "term": term,
                          "where": where})
    return found


def load_answers(run: Path) -> dict[str, dict]:
    """article uid → {"answer", "law", "accepted"}: the last accepted answer, else the last parsed one."""
    out: dict[str, dict] = {}
    p = run / "answers.jsonl"
    if p.is_file():
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                r = json.loads(line)
                if not isinstance(r.get("answer"), dict):
                    continue
                old = out.get(r["key"])
                if not old or r.get("ok") or not old["accepted"]:
                    out[r["key"]] = {"answer": r["answer"], "law": r["law"], "accepted": bool(r.get("ok"))}
        return out
    for f in sorted(run.glob("*.sym.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        for n in doc.get("norms") or []:
            art = ".".join(n["src"].split(".")[:2])
            e = out.setdefault(art, {"law": art.split(".")[0], "accepted": True,
                                     "answer": {"norms": [], "vocab": doc.get("vocab") or []}})
            e["answer"]["norms"].append(n)
    return out


def _jsonl(path: Path, needles: tuple[str, ...]) -> Iterable[dict]:
    """Rows of a JSONL file whose raw line contains one of the needles (cheap pre-filter)."""
    if not path.is_file() or not needles:
        return
    rx = re.compile("|".join(map(re.escape, needles)))
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if rx.search(line):
                yield json.loads(line)


class Corpus:
    """What a packet shows about each article, from the outputs of stages 01–02."""

    def __init__(self, out: Path, articles: set[str]) -> None:
        laws = {a.split(".")[0] for a in articles}
        art_of = lambda uid: ".".join(uid.split(".")[:2])  # noqa: E731
        law_needles = tuple(f'"uid": "{x}.' for x in laws)
        self.article: dict[str, list[str]] = {a: [] for a in articles}
        self.law: dict[str, list[str]] = {x: [] for x in laws}
        for u in _jsonl(out / "units.jsonl", law_needles):
            texts = [u.get("title") or "", u.get("text") or ""]
            self.law.setdefault(u["law_uid"], []).extend(texts)
            if art_of(u["uid"]) in self.article:
                self.article[art_of(u["uid"])].extend(texts)
        for row in _jsonl(out / "laws.jsonl", tuple(f'"uid": "{x}"' for x in laws)):
            for a in articles:
                if a.split(".")[0] == row["uid"]:
                    self.article[a].append(row.get("title") or "")
        src_needles = tuple(f'"src": "{a}{c}' for a in articles for c in ('"', "."))
        used: dict[str, set[str]] = {}
        for r in _jsonl(out / "term_uses.jsonl", src_needles):
            used.setdefault(art_of(r["src"]), set()).add(r["term_id"])
        cited: dict[str, set[str]] = {}
        for e in _jsonl(out / "edges.jsonl", src_needles):
            dst = (e.get("dst") or "").split("@")[0]
            if e.get("kind") == "ref" and dst and dst.split(".")[0] != e["src"].split(".")[0]:
                cited.setdefault(art_of(e["src"]), set()).add(dst.split(".")[0])
        cited_laws = {x for s in cited.values() for x in s}
        needles = tuple(f'"law_uid": "{x}"' for x in laws | cited_laws)
        by_id: dict[str, str] = {}
        by_law: dict[str, list[str]] = {}
        for t in _jsonl(out / "terms.jsonl", needles):
            text = t["term"] + " " + (t.get("definition_text") or "")
            by_id[t["id"]] = text
            by_law.setdefault(t["law_uid"], []).append(text)
        for a in articles:
            self.article[a] += [by_id[i] for i in used.get(a, ()) if i in by_id]
            for x in cited.get(a, ()):
                self.article[a] += by_law.get(x, [])


def base_vocab() -> list[str]:
    p = ROOT / "vocab" / "base_terms.resolved.jsonl"
    if not p.is_file():
        return []
    with p.open(encoding="utf-8") as fh:
        return [x for r in map(json.loads, fh) for x in (r["name"], r.get("surface") or "")]


def glossary(path: Path | None) -> list[str]:
    """First column of a TSV (header skipped). Only pass a reviewed glossary: unreviewed model words would
    ground themselves."""
    if not path:
        return []
    return [ln.split("\t")[0] for ln in path.read_text(encoding="utf-8").splitlines()[1:]]


def run_check(run: Path, out: Path, glossary_path: Path | None = None) -> tuple[list[dict], Counter]:
    answers = load_answers(run)
    corpus = Corpus(out, set(answers))
    shared = base_vocab() + glossary(glossary_path)
    law_cache = {x: Sources(t + shared) for x, t in corpus.law.items()}
    rows, st = [], Counter(articles=len(answers))
    for key, e in sorted(answers.items()):
        if not corpus.article.get(key) or len(corpus.article[key]) < 2:
            st["articles_without_text"] += 1
            continue
        st["terms"] += sum(len(terms_of(n)) for n in e["answer"].get("norms") or [] if isinstance(n, dict))
        found = check(e["answer"], Sources(corpus.article[key] + shared), law_cache.get(key.split(".")[0]))
        st["articles_with_findings"] += bool(found)
        for f in found:
            st[f["where"]] += 1
            rows.append({"key": key, "law": e["law"], "accepted": e["accepted"], **f})
    return rows, st


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--run", type=Path, required=True)
    ap.add_argument("--out", type=Path, help="stage 01–02 outputs (default: two levels above --run if it has "
                    "units.jsonl, else <workspace>/lawlean/out)")
    ap.add_argument("--glossary", type=Path)
    a = ap.parse_args()
    out = a.out or next((p for p in (a.run.resolve().parent.parent,) if (p / "units.jsonl").is_file()),
                        workspace() / "lawlean" / "out")
    with Run("q1-grounding", params={"run": str(a.run), "out": str(out), "glossary": str(a.glossary or "")},
             inputs=[a.run / "answers.jsonl", *sorted(a.run.glob("*.sym.json")), out / "units.jsonl"]) as run:
        rows, st = run_check(a.run, out, a.glossary)
        (run.dir / "grounding.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows),
                                                 encoding="utf-8", newline="\n")
        top = Counter((r["law"], r["term"], r["where"]) for r in rows)
        md = ["# Ungrounded terms (review candidates)", "", ", ".join(f"{k} {v}" for k, v in st.items()), "",
              "| law | term | where | uses |", "|---|---|---|---|"]
        md += [f"| {law} | {term.replace('|', '/')} | {where} | {c} |" for (law, term, where), c in top.most_common(200)]
        (run.dir / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8", newline="\n")
        run.stats = dict(st)
    print(json.dumps({"run": str(run.dir), **run.stats}, ensure_ascii=False))


if __name__ == "__main__":
    main()
