# SPDX-License-Identifier: Apache-2.0
"""Annex counts per law, rule and ordinance: tables against forms (LAWGO_ANALYSES F3).

licbyl, admbyl and ordinbyl list every annex (별표, 서식 ...) with its kind and number. Only the metadata is collected,
not the files. A 별표 is a table of the text; a 서식 (별지) is a form to fill in.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from .article_dates import C, Scope, emit
from .common import Board, Cache, MissingData, Result
from .versions import digits

TABLES = ("별표", "부표", "별도", "부속서")
FORMS = ("서식", "별지", "양식")
CLASSES = {
    "tables_only": ("the instrument has annex tables and no forms", "별표만 있는 규정"),
    "forms_only": ("the instrument has forms and no annex tables", "서식만 있는 규정"),
    "both": ("tables and forms", "별표와 서식이 모두 있는 규정"),
    "other_only": ("only annexes of another kind (별첨, 부록, 붙임 ...)", "그 밖의 종류의 첨부만 있는 규정"),
}
# corpus -> (target, instrument key, serial, title, owner)
CORPORA = {
    "law": ("licbyl", "관련법령ID", "관련법령일련번호", "관련법령명", "소관부처명"),
    "admrule": ("admbyl", "관련행정규칙일련번호", "관련행정규칙일련번호", "관련행정규칙명", "소관부처명"),
    "ordinance": ("ordinbyl", "관련자치법규일련번호", "관련자치법규일련번호", "관련자치법규명", "지자체기관명"),
}
BUCKETS = (("1", 1, 1), ("2-5", 2, 5), ("6-10", 6, 10), ("11-20", 11, 20), ("21-50", 21, 50), ("over 50", 51, 10**9))


def kind_group(kind: str) -> str:
    return "tables" if kind in TABLES else "forms" if kind in FORMS else "other"


def class_of(c: Counter) -> str:
    if c["tables"] and c["forms"]:
        return "both"
    return "tables_only" if c["tables"] else "forms_only" if c["forms"] else "other_only"


def annex_stats(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    rows, stats, kinds = [], Counter(), defaultdict(Counter)
    histogram: dict[str, Counter] = {}
    found = 0
    for corpus, (target, k_key, k_serial, k_title, k_owner) in CORPORA.items():
        if not cache.files(target, "all*.json"):
            stats[f"{corpus}.not_collected"] = 1
            continue
        found += 1
        board.step(target)
        latest: dict[str, int] = {}                  # per law id: the newest version's serial number
        found_rows = []
        for d in cache.list_docs(target, board=board):
            if not d.get("별표번호") or not d.get(k_key):
                continue
            found_rows.append(d)
            if corpus == "law":
                latest[str(d[k_key])] = max(latest.get(str(d[k_key]), 0), int(digits(d.get(k_serial)) or 0))
        per: dict[str, dict] = {}
        for d in found_rows:
            key = str(d[k_key])
            if corpus == "law" and int(digits(d.get(k_serial)) or 0) != latest[key]:
                stats[f"{corpus}.older_version_rows"] += 1
                continue
            title = str(d.get(k_title, ""))
            if not scope.has(key, ("L" + key) if corpus == "law" else key, title):
                continue
            inst = per.setdefault(key, {"title": title, "owner": str(d.get(k_owner, "")), "seen": set(),
                                        "count": Counter()})
            kind = str(d.get("별표종류", ""))
            if (kind, d["별표번호"]) in inst["seen"]:
                continue
            inst["seen"].add((kind, d["별표번호"]))
            inst["count"][kind_group(kind)] += 1
            kinds[corpus][kind or "(none)"] += 1
        board.step(f"{corpus}: count", len(per))
        hist = Counter()
        for i, (key, inst) in enumerate(sorted(per.items())):
            c = inst["count"]
            total = c["tables"] + c["forms"] + c["other"]
            cls = class_of(c)
            rows.append({"corpus": corpus, "key": key if corpus != "law" else "L" + key.zfill(6), "title": inst["title"],
                         "owner": inst["owner"], "tables": c["tables"], "forms": c["forms"], "other": c["other"],
                         "total": total, "class": cls})
            stats[f"{corpus}.instruments"] += 1
            stats[f"{corpus}.tables"] += c["tables"]
            stats[f"{corpus}.forms"] += c["forms"]
            stats[f"{corpus}.other"] += c["other"]
            stats[f"{corpus}.{cls}"] += 1
            hist[next(n for n, lo, hi in BUCKETS if lo <= total <= hi)] += 1
            board.tick(i + 1, len(per))
        histogram[corpus] = hist
        board.peek(rows, {k: v for k, v in stats.items() if k.endswith("instruments")})
    if not found:
        raise MissingData(f"no cached annex lists (licbyl, admbyl, ordinbyl) in {cache.root}")
    rows.sort(key=lambda r: (-r["total"], r["corpus"], r["key"]))
    by_corpus = [{"corpus": c, "instruments": stats[f"{c}.instruments"], "tables": stats[f"{c}.tables"],
                  "forms": stats[f"{c}.forms"], "other": stats[f"{c}.other"],
                  **{f"annexes_{n}": histogram[c][n] for n, _, _ in BUCKETS}} for c in histogram]
    res = Result("official_annex_stats", "Annex counts per instrument", "규정별 별표·서식 수", CLASSES)
    res.step("lists", "Annex lists (licbyl, admbyl, ordinbyl)", "별표 목록", [{"corpus": c, "kind": k, "annexes": n}
                                                                   for c, ks in kinds.items() for k, n in ks.most_common()],
             {f"{c}.kinds": len(ks) for c, ks in kinds.items()})
    res.step("count", "Count distinct annexes per instrument, tables against forms", "규정별 별표·서식 수 집계", rows)
    res.step("corpus", "Totals and distribution per corpus", "말뭉치별 합계와 분포", by_corpus)
    emit(res, a, dest, cache, rows,
         [C("key", "Instrument", "text", "규정"), C("title", "Title", "text", "규정명"), C("owner", "Owner", "text", "소관"),
          C("tables", "Tables (별표)", "int", "별표"), C("forms", "Forms (서식)", "int", "서식"),
          C("other", "Other", "int", "기타"), C("total", "Total", "int", "합계"), C("class", "Class", "text", "분류")],
         dict(sorted(stats.items())),
         ["Annex rows of licbyl, admbyl and ordinbyl: one annex is a distinct (kind, number) of an instrument.",
          "licbyl lists a law once per version listed; the rows of the newest version (largest serial number) are counted.",
          f"Tables: {', '.join(TABLES)}. Forms: {', '.join(FORMS)}. Everything else (별첨, 부록, 붙임 ...) is `other`;",
          "  the kind counts are in steps/lists.jsonl.",
          "Only laws, rules and ordinances that have at least one annex appear; the files themselves are not collected.",
          "by_corpus.jsonl holds the distribution of annex counts per corpus."],
         {}, extra={"by_corpus": by_corpus},
         chart={"title": "Instruments with the most annexes", "title_ko": "별표·서식이 가장 많은 규정",
                "points": [[f"{r['title']}", r["total"]] for r in rows[:20]]},
         charts=[{"id": "distribution", "title": "Instruments by number of annexes", "title_ko": "별표·서식 수별 규정 수",
                  "chart": "bar", "series": [{"name": c, "points": [[n, histogram[c][n]] for n, _, _ in BUCKETS]}
                                           for c in histogram]},
                 {"id": "form_vs_table", "title": "Tables against forms", "title_ko": "별표와 서식",
                  "chart": "bar", "series": [{"name": k, "points": [[c["corpus"], c[k]] for c in by_corpus]}
                                            for k in ("tables", "forms", "other")]}],
         scope=scope)
