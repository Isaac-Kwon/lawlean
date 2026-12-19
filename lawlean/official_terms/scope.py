# SPDX-License-Identifier: Apache-2.0
"""Defined terms used outside the scope of their definition (N9).

`lstrmRltJo` answers list, for one official legal term, the articles of law.go.kr that use it. Our table `terms.jsonl`
says where a law defines the term and how far the definition reaches (이 법에서, 이 장에서, 이 조에서 ...). An article the
official list names for the term, in a law that defines it, but outside the reach of every definition of that law, is a
candidate. The 5.7 GB answer tree is streamed file by file; only the link fields are kept.
"""
from __future__ import annotations

import random
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.corpus import ids
from lawlean.llmops import lawgo
from lawlean.platform import view

from ..official_net.article_dates import Scope
from .common import (SEED, Board, Cache, MissingData, article_uid, as_items, emit, family_root, norm_term, pinned,
                     reservoir)

C = view.col
WIDE = {"law": 0, "law_after": 1, "division": 2, "article": 3, "paragraph": 4}   # widest definition first
KEEP = 30                                                                         # rows kept of an unlisted class

CLASSES = {
    "outside_division": ("the law defines the term for one chapter or section; the official list names an article of another one",
                         "정의가 장·절에 한정되는데 다른 장·절의 조문이 공식 목록에 있음"),
    "outside_article": ("the law defines the term for one article or paragraph (이 조, 이 항); the list names another article",
                        "정의가 해당 조·항에 한정되는데 다른 조문이 공식 목록에 있음"),
    "before_definition": ("the definition holds from its article on (이하 ...라 한다); the list names an earlier article of the law",
                          "정의 조문부터 효력이 있는데 앞선 조문이 공식 목록에 있음"),
    "family_definition_only": ("the using law has no definition of its own; its act, decree or rule of the family defines the term "
                               "(counted; a sample is kept)", "해당 법령에는 정의가 없고 같은 계열(법·영·규칙)이 정의함(건수와 표본만)"),
    "defined_in_other_family": ("the using law has no definition; only laws of other families define the term "
                                "(counted; a sample is kept)", "해당 법령에는 정의가 없고 다른 계열의 법령만 정의함(건수와 표본만)"),
}
LISTED = ("outside_division", "outside_article", "before_definition")


def scope_kind(scope: str) -> str:
    return scope if scope in WIDE else "law"


def load_defs(graph: Path, laws: dict) -> dict[str, list[dict]]:
    """{term key: definitions} from terms.jsonl (main and abbreviation forms of pinned laws)."""
    defs: dict[str, list[dict]] = defaultdict(list)
    for r in lawgo.jsonl(Path(graph) / "terms.jsonl"):
        if r.get("law_uid") in laws and r.get("form") in ("main", "abbr") and len(norm_term(r["term"])) >= 2:
            defs[norm_term(r["term"])].append({"law": r["law_uid"], "scope": scope_kind(str(r.get("scope", "law"))),
                                               "article": r.get("article"), "defined_in": r.get("defined_in"),
                                               "path": r.get("path") or {}, "term": r["term"]})
    return defs


def load_articles(units: Path) -> dict[str, dict]:
    """{article uid: {law, seq, path}} in the order of units.jsonl (the order of the law)."""
    out: dict[str, dict] = {}
    seq: Counter = Counter()
    for u in lawgo.jsonl(Path(units) / "units.jsonl"):
        if u.get("kind") == "article":
            seq[u["law_uid"]] += 1
            out[u["uid"]] = {"law": u["law_uid"], "seq": seq[u["law_uid"]], "path": u.get("path") or {},
                             "title": u.get("title") or ""}
    return out


def inside(d: dict, art: str, info: dict, arts: dict) -> str | None:
    """None when the article is inside the reach of definition d, else the class of the miss."""
    s = d["scope"]
    if s == "law":
        return None
    here = arts.get(d["article"]) or {}
    if s == "law_after":
        return None if art == d["article"] or info["seq"] >= here.get("seq", 0) else "before_definition"
    if s in ("article", "paragraph"):
        return None if art == d["article"] else "outside_article"
    mine = d["path"]
    return None if all(info["path"].get(k) == v for k, v in mine.items()) else "outside_division"


def links_of(doc) -> tuple[str, list[dict]] | None:
    s = doc.get("lstrmRltJoService") if isinstance(doc, dict) else None
    if not isinstance(s, dict):
        return None
    for t in as_items(s.get("법령용어")):
        name = str(t.get("법령용어명") or s.get("키워드") or "")
        return name, as_items(t.get("연계법령"))
    return None


def term_scope(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    laws, by_title = pinned(a.units)
    graph = Path(getattr(a, "graph", None) or a.units)
    board.step("definitions")
    defs = load_defs(graph, laws)
    if not defs:
        raise MissingData(f"no defined terms in {graph / 'terms.jsonl'}")
    board.step("articles")
    arts = load_articles(a.units)
    files = cache.files("lstrmRltJo", "*.json")
    if not files:
        raise MissingData(f"no cached lstrmRltJo answers in {cache.root}")
    board.step("links", len(files))
    rng = random.Random(SEED)
    stats: Counter = Counter()
    by_scope: Counter = Counter()           # (scope kind of the definitions, in/out)
    rows: list[dict] = []
    kept: dict[str, list] = defaultdict(list)
    offered: Counter = Counter()
    per_law: Counter = Counter()
    for i, f in enumerate(files):
        doc = cache.load(f)
        got = links_of(doc) if doc is not None else None
        if got is None:
            stats["answers_without_links"] += 1
            continue
        key = norm_term(got[0])
        stats["answers"] += 1
        ds = defs.get(key)
        if not ds:
            stats["terms_not_defined_in_pin"] += 1
            continue
        stats["terms_defined"] += 1
        in_law: dict[str, list[dict]] = defaultdict(list)
        for d in ds:
            in_law[d["law"]].append(d)
        done: set[tuple[str, str]] = set()
        for ln in got[1]:
            stats["links"] += 1
            law = by_title.get(ids.normalize_title(str(ln.get("법령명", ""))))
            if not law:
                stats["links_law_not_in_pin"] += 1
                continue
            art = article_uid(law, ln.get("조번호"), ln.get("조가지번호"))
            if (law, art) in done:                          # the list repeats an article once per paragraph
                stats["links_repeated"] += 1
                continue
            done.add((law, art))
            info = arts.get(art)
            if info is None:
                stats["links_article_not_in_pin"] += 1
                continue
            if not scope.has(law, laws[law]["title"]):
                continue
            own = in_law.get(law)
            if own:
                misses = [inside(d, art, info, arts) for d in own]
                if None in misses:
                    stats["in_scope"] += 1
                    by_scope[(min(own, key=lambda d: WIDE[d["scope"]])["scope"], "in")] += 1
                    continue
                d = min(own, key=lambda d: WIDE[d["scope"]])
                cls = misses[own.index(d)] or misses[0]
                by_scope[(d["scope"], "out")] += 1
            else:
                fam = family_root(laws, law)
                cls = "family_definition_only" if any(family_root(laws, x) == fam for x in in_law) else "defined_in_other_family"
                d = min([x for x in ds if family_root(laws, x["law"]) == fam] or ds, key=lambda x: WIDE[x["scope"]])
            stats[cls] += 1
            row = {"term": d["term"], "class": cls, "definition_scope": d["scope"], "defined_in": d["defined_in"],
                   "defined_law": laws[d["law"]]["title"], "used_article": art,
                   "used_law": laws[law]["title"], "used_title": info["title"], "official_role": ln.get("용어구분", "")}
            if cls in LISTED:
                rows.append(row)
                per_law[law] += 1
            else:
                offered[cls] += 1
                reservoir(kept[cls], offered[cls], row, KEEP, rng)
        board.tick(i + 1, len(files))
        board.peek(rows, {k: v for k, v in stats.items() if k in CLASSES})
    sampled = [r for c in ("family_definition_only", "defined_in_other_family") for r in kept[c]]
    rows.sort(key=lambda r: (list(CLASSES).index(r["class"]), r["used_article"], r["term"]))
    res = Result_("official_term_scope")
    res.step("definitions", "Defined terms of the pinned laws, with the reach of each definition",
             "정의어와 정의가 미치는 범위", [], {"terms": len(defs), "definitions": sum(len(v) for v in defs.values())})
    res.step("links", "Articles the official term list names, checked against the definitions",
             "공식 용어-조문 목록의 조문을 정의 범위와 대조", [], dict(stats))
    res.step("candidates", "Links outside the reach of the definition", "정의 범위 밖의 연결", rows,
             {"rows": len(rows), **{c: stats[c] for c in LISTED}})
    scope_rows = [{"definition_scope": s, "in_scope": by_scope[(s, "in")], "outside": by_scope[(s, "out")],
                   "share_outside": round(by_scope[(s, "out")] / max(1, by_scope[(s, "in")] + by_scope[(s, "out")]), 4)}
                  for s in WIDE]
    laws_rows = [{"law": u, "title": laws[u]["title"], "candidates": n} for u, n in per_law.most_common(300)]
    cols = [C("term", "Term", "text", "용어"), C("class", "Class", "text", "분류"),
            C("definition_scope", "Definition reach", "text", "정의 범위"), C("defined_law", "Defined in", "text", "정의한 법령"),
            C("defined_in", "Defining unit", "unit_id", "정의 단위"), C("used_law", "Used in", "text", "쓰인 법령"),
            C("used_article", "Article", "unit_id", "조문"), C("used_title", "Article title", "text", "조문 제목")]
    counts = {**dict(stats), "candidates": len(rows), **{f"scope.{r['definition_scope']}.{k}": r[k] for r in scope_rows for k in ("in_scope", "outside")}}
    emit(res, a, dest, cache, rows, cols, counts, METHOD,
         {"seed": SEED}, chart={"title": "Links outside the definition's reach, by class", "title_ko": "정의 범위 밖 연결, 분류별",
                                "points": [[c, stats[c]] for c in CLASSES]},
         extra={"by_scope": scope_rows, "per_law": laws_rows}, scope=scope,
         sample_rows=[*rows, *sampled])


def Result_(stage: str):
    from ..official_net.common import Result
    return Result(stage, "Defined terms used outside the scope of their definition", "정의 범위 밖에서 쓰인 정의어", CLASSES)


METHOD = [
    "Official side: `lstrmRltJo` (one answer per legal term, listing articles of law.go.kr that use it, with the role 선정용어 or 핵심용어).",
    "Our side: `terms.jsonl` (definitions of main and abbreviation form) and `units.jsonl` (article order and chapter path).",
    "A link is resolved by law title (normalised) and article number to an article of the pin; links to laws or articles outside the pin are counted.",
    "Reach of a definition (as `scope` of terms.jsonl): law = the whole law; law_after = from the defining article on; division = the same "
    "chapter or section path as the defining article; article and paragraph = the defining article only.",
    "A link is inside when any definition of the same law reaches it. Candidates (`outside_division`, `outside_article`, `before_definition`) "
    "are listed; links to a law without a definition of its own are counted by whether the family (act, decree, rule) defines the term, and a sample is kept.",
    "Caveats: the official list is by term name, not by sense, and a common word names many articles; a reach comes from the parsed scope "
    "words and may be guessed (`scope_guessed`); a decree may use a term of its act on purpose. Rows are review candidates, not errors.",
]
