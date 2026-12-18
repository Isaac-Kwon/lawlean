# SPDX-License-Identifier: Apache-2.0
"""Law hierarchy: our parent links against the law.go.kr hierarchy tree lsStmd (LAWGO_ANALYSES A8).

Stage 01 links a decree or a rule to its act by title (`parent_by` empty or "title"); stage 02 adds links that law.go.kr
points at (`parent_by: "lawgo"`). Some laws, mostly non-statutes (court rules, commission regulations, old kinds), stay
parentless. lsStmd gives each law's place in the official tree. The analysis reports where the two agree, where only
one side has a parent, where they differ, and which parentless laws are of a kind that normally has an act above it.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from lawlean.lawmap.build import is_subordinate, lsstmd_parents
from lawlean.llmops import lawgo

from .article_dates import C, Scope, emit
from .common import Board, Cache, MissingData, Result

CLASSES = {
    "official_only": ("we have no parent; lsStmd names one", "우리 쪽에는 상위법이 없고 lsStmd에는 있음"),
    "parent_differs": ("both name a parent, but not the same law", "양쪽에 상위법이 있으나 서로 다름"),
    "ours_only": ("we link a parent; lsStmd shows none (the law is a root there)", "우리만 상위법을 이음(lsStmd에서는 최상위)"),
    "parentless_both": ("a decree or order kind with no parent on either side", "시행령·부령 종류인데 양쪽 모두 상위법이 없음"),
}


def tree_parent(cache: Cache, board: Board) -> tuple[dict[str, str | None], int]:
    """{law uid: parent uid or None} from the newest cached lsStmd answer of every law, and the number of files."""
    out: dict[str, str | None] = {}
    for uid, docs in cache.law_docs("lsStmd", board=board):
        if not docs:
            continue
        law_id = uid[1:]
        parent = next((p for d in docs for k, p in lsstmd_parents(d).items() if k == law_id), None)
        out[uid] = "L" + parent if parent else None
    return out, len(out)


def hierarchy(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    if not cache.files("lsStmd", "L*.json"):
        raise MissingData(f"no cached lsStmd answers in {cache.root}")
    laws = lawgo.laws_of(a.units)
    board.step("lsStmd")
    official, n_files = tree_parent(cache, board)
    board.step("compare", len(laws))
    rows, stats = [], Counter()
    by_kind: dict[str, Counter] = defaultdict(Counter)
    for i, (uid, law) in enumerate(sorted(laws.items())):
        if not scope.has(uid, law.get("law_id"), law.get("title")):
            continue
        kind = law.get("kind", "")
        mine = law.get("parent_uid") or None
        by = (law.get("parent_by") or "title") if mine else ""
        stats["laws"] += 1
        if uid not in official:
            stats["no_lsstmd_answer"] += 1
            by_kind[kind]["no_lsstmd"] += 1
            continue
        theirs = official[uid]
        if mine and theirs == mine:
            cls = ""
            stats["agree"] += 1
            by_kind[kind]["agree"] += 1
        elif mine and theirs:
            cls = "parent_differs"
        elif theirs:
            cls = "official_only"
        elif mine:
            cls = "ours_only"
        else:
            cls = "parentless_both" if is_subordinate(kind) else ""
            stats["parentless_both_" + ("subordinate_kind" if cls else "root_kind")] += 1
        if cls:
            by_kind[kind][cls] += 1
            rows.append({"uid": uid, "title": law.get("title", ""), "kind": kind, "ours": mine or "", "ours_by": by,
                         "official": theirs or "", "official_title": laws.get(theirs, {}).get("title", "") if theirs else "",
                         "official_in_corpus": bool(theirs and theirs in laws), "class": cls})
            stats[cls] += 1
        if not mine:
            stats["ours_parentless"] += 1
            by_kind[kind]["ours_parentless"] += 1
        board.tick(i + 1, len(laws))
        board.peek(rows)
    if not stats["laws"] and not scope:
        raise MissingData("no laws in laws.jsonl")
    rows.sort(key=lambda r: (list(CLASSES).index(r["class"]), r["kind"], r["uid"]))
    kinds = [{"kind": k, **{c: n for c, n in sorted(v.items())},
              "laws": sum(v[c] for c in ("agree", "no_lsstmd", *CLASSES))} for k, v in sorted(by_kind.items())]
    parentless = [{"kind": k, "ours_parentless": v["ours_parentless"], "official_only": v["official_only"],
                   "parentless_both": v["parentless_both"]} for k, v in sorted(by_kind.items(), key=lambda x: -x[1]["ours_parentless"])
                  if v["ours_parentless"]]
    stats["lsstmd_answers"] = n_files
    stats["lsstmd_missing_for_laws"] = stats["no_lsstmd_answer"]
    res = Result("official_hierarchy", "Law hierarchy against law.go.kr lsStmd", "법령 체계: 우리 상위법과 법제처 체계도", CLASSES, a)
    res.step("tree", "Parent of each law in the cached lsStmd trees (administrative rules ignored)", "체계도의 상위법",
             [{"uid": u, "official": p or ""} for u, p in sorted(official.items())][:2000], {"laws_with_answer": n_files})
    res.step("compare", "Compare our parent link with the official one", "우리 상위법과 법제처 상위법 비교", rows)
    res.step("kinds", "Counts per law kind", "법령 종류별 건수", kinds)
    res.step("parentless", "Parentless laws of ours by kind", "상위법이 없는 법령의 종류별 건수", parentless)
    emit(res, a, dest, cache, rows,
         [C("uid", "Law", "law_id", "법령"), C("title", "Title", "text", "법령명"), C("kind", "Kind", "text", "종류"),
          C("ours", "Our parent", "law_id", "우리 상위법"), C("ours_by", "Linked by", "text", "연결 방식"),
          C("official", "Official parent", "law_id", "법제처 상위법"), C("official_title", "Official parent title", "text", "법제처 상위법명"),
          C("class", "Class", "text", "분류")],
         dict(sorted(stats.items())),
         ["Our parent is `parent_uid` of laws.jsonl (title match of stage 01, plus `parent_by` when stage 02 added a law.go.kr link).",
          "The official parent is the law above it in the newest cached lsStmd answer of that law; administrative rules in the tree are skipped.",
          "A law with no lsStmd answer is counted (`no_lsstmd_answer`) and not compared; nothing here claims complete coverage.",
          "`parentless_both` lists decree, order and rule kinds (대통령령, 총리령, 부령 ...) that have no act above them on either side.",
          "Court rules, commission regulations and other kinds without an act above them are not candidates when they are roots in lsStmd.",
          "steps/parentless.jsonl is the table of our parentless laws by kind."],
         {}, extra={"kinds": kinds},
         chart={"title": "Our parentless laws by kind", "title_ko": "상위법이 없는 법령의 종류",
                "points": [[r["kind"], r["ours_parentless"]] for r in parentless[:20]]},
         scope=scope)
