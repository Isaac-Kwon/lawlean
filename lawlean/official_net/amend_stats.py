# SPDX-License-Identifier: Apache-2.0
"""Amendment statistics from eflawList (LAWGO_ANALYSES B8): per law, per ministry, per year, by kind of amendment.

Every version of every statute is a row of eflawList with its `제개정구분명` (제정, 일부개정, 전부개정, 타법개정, 일괄개정,
폐지 ...). `자법타법여부` is empty in every row, so 타법개정 (a change made by another law) is read from `제개정구분명`.
Versions whose effective date is after the reference date are counted apart: the pin holds 349 laws not yet in force.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llmops import lawgo_net

from .article_dates import C, Scope, bar, emit
from .common import Board, Cache, Result
from .versions import digits

TYPES = ("제정", "일부개정", "전부개정", "타법개정", "일괄개정", "폐지", "타법폐지", "일괄폐지", "폐지제정")
TYPE_EN = {"제정": "enactment", "일부개정": "partial", "전부개정": "whole", "타법개정": "other_law", "일괄개정": "bulk",
           "폐지": "repeal", "타법폐지": "repeal_by_other_law", "일괄폐지": "bulk_repeal", "폐지제정": "repeal_and_enact",
           "기타": "other"}
OWN = ("일부개정", "전부개정")

CLASSES = {
    "bulk_amended": ("the law was changed by a 일괄개정 at least once", "일괄개정을 거친 법령"),
    "mostly_other_law": ("at least half of its amendments are 타법개정", "개정의 절반 이상이 타법개정인 법령"),
    "mostly_own": ("at least half of its amendments are 일부개정 or 전부개정", "개정의 절반 이상이 일부개정·전부개정인 법령"),
    "other_mix": ("none of the above", "그 밖의 법령"),
    "never_amended": ("only the enactment is listed", "제정만 있는 법령"),
}


def kind_of(value: str) -> str:
    return value if value in TYPES else "기타"


def amendment_stats(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    board.step("eflawList")
    law: dict[str, dict] = {}
    by_year: dict[str, Counter] = defaultdict(Counter)
    by_ministry: dict[str, Counter] = defaultdict(Counter)
    ministry_laws: dict[str, set] = defaultdict(set)
    versions = pending = 0
    for d in cache.list_docs("eflawList", board=board):
        if not d.get("법령ID") or not d.get("법령일련번호"):
            continue
        uid, name = lawgo_net.law_id(d["법령ID"]), str(d.get("법령명한글", ""))
        if not scope.has(uid, name):
            continue
        kind, promulgated, effective = kind_of(str(d.get("제개정구분명", ""))), digits(d.get("공포일자")), digits(d.get("시행일자"))
        ministry = str(d.get("소관부처명") or "(none)")
        not_yet = bool(effective) and effective > a.date
        versions += 1
        pending += not_yet
        row = law.setdefault(uid, {"law": uid, "title": name, "ministry": ministry, "kind": str(d.get("법령구분명", "")),
                                   "versions": 0, "first_promulgated": "", "last_promulgated": "",
                                   **{TYPE_EN[t]: 0 for t in (*TYPES, "기타")}, "pending": 0, "_latest": ""})
        row["versions"] += 1
        row[TYPE_EN[kind]] += 1
        row["pending"] += not_yet
        if promulgated:
            row["first_promulgated"] = min(row["first_promulgated"] or promulgated, promulgated)
            row["last_promulgated"] = max(row["last_promulgated"], promulgated)
        if (effective, promulgated) >= (row["_latest"], ""):                 # the newest version names the law
            row.update({"_latest": effective, "title": name, "ministry": ministry})
        year = ("pending" if not_yet else (promulgated[:4] or "unknown"))
        by_year[year][kind] += 1
        by_year[year]["total"] += 1
        by_ministry[ministry][kind] += 1
        by_ministry[ministry]["total"] += 1
        ministry_laws[ministry].add(uid)
    board.step("classify", len(law))
    rows = []
    for uid, row in sorted(law.items()):
        row.pop("_latest")
        changes = row["versions"] - row["enactment"]
        own = row["partial"] + row["whole"]
        if row["bulk"]:
            cls = "bulk_amended"
        elif not row["partial"] + row["whole"] + row["other_law"]:
            cls = "never_amended"
        elif row["other_law"] * 2 >= changes and changes:
            cls = "mostly_other_law"
        elif own * 2 >= changes and changes:
            cls = "mostly_own"
        else:
            cls = "other_mix"
        row["amendments"] = row["partial"] + row["whole"] + row["other_law"] + row["bulk"]
        rows.append({**row, "class": cls})
    board.peek(rows, dict(Counter(r["class"] for r in rows)), force=True)
    rows.sort(key=lambda r: (-r["amendments"], r["law"]))
    years = [{"year": y, **{TYPE_EN[t]: c[t] for t in (*TYPES, "기타")}, "total": c["total"]}
             for y, c in sorted(by_year.items(), key=lambda kv: (kv[0] == "pending", kv[0]))]
    ministries = sorted(({"ministry": m, "laws": len(ministry_laws[m]), **{TYPE_EN[t]: c[t] for t in (*TYPES, "기타")},
                          "total": c["total"]} for m, c in by_ministry.items()),
                        key=lambda r: (-r["total"], r["ministry"]))
    totals = Counter()
    for c in by_year.values():
        for t in (*TYPES, "기타"):
            totals[TYPE_EN[t]] += c[t]
    res = Result("official_amend_stats", "Amendment statistics", "개정 통계", CLASSES)
    res.step("versions", "Every version of every law with its kind of amendment", "모든 법령의 모든 버전과 제개정 구분",
             [{"kind": TYPE_EN[t], "versions": totals[TYPE_EN[t]]} for t in (*TYPES, "기타")],
             {"laws": len(law), "versions": versions, "not_yet_in_force": pending})
    res.step("per_law", "Count per law", "법령별 집계", rows)
    res.step("per_year", "Count per promulgation year (versions not yet in force apart)", "공포 연도별 집계(시행 전 버전은 따로)", years,
             {"years": len(years)})
    res.step("per_ministry", "Count per ministry", "부처별 집계", ministries, {"ministries": len(ministries)})
    year_points = [r for r in years if r["year"].isdigit()]
    emit(res, a, dest, cache, rows,
         [C("law", "Law", "law_id", "법령"), C("title", "Title", "text", "법령명"), C("ministry", "Ministry", "text", "소관부처"),
          C("versions", "Versions", "int", "버전 수"), C("amendments", "Amendments", "int", "개정 수"),
          C("partial", "Partial", "int", "일부개정"), C("other_law", "By other law", "int", "타법개정"),
          C("whole", "Whole", "int", "전부개정"), C("bulk", "Bulk", "int", "일괄개정"),
          C("last_promulgated", "Last promulgated", "text", "마지막 공포"), C("class", "Class", "text", "분류")],
         {"laws": len(law), "versions": versions, "not_yet_in_force": pending, "ministries": len(ministries),
          **{f"kind.{k}": n for k, n in totals.items()}},
         ["Rows of eflawList (every version of every statute); the kind of amendment is `제개정구분명`.",
          "`자법타법여부` is empty in every row, so 타법개정 is the kind read from `제개정구분명`; the amending law is not named.",
          "Years are promulgation years. Versions whose effective date is after the reference date are counted in `pending`,",
          "  not in a year: the pin holds 349 laws whose text is not yet in force.",
          "Ministry is `소관부처명` of the newest version (joint responsibility stays as written).",
          "Per-law class: bulk_amended, else never_amended, else the majority of the amendments (other law / own / mix).",
          "by_year.jsonl and by_ministry.jsonl hold the tables behind the charts."],
         {"date": a.date},
         chart={"title": "Versions per ministry", "title_ko": "부처별 버전 수",
                "points": [[m["ministry"], m["total"]] for m in ministries[:20]]},
         extra={"by_year": years, "by_ministry": ministries},
         charts=[bar("per_year", "Versions per promulgation year", "공포 연도별 버전 수",
                     [[y["year"], y["total"]] for y in year_points], "line"),
                 bar("kind_share", "Versions by kind of amendment", "제개정 구분별 버전 수",
                     [[k, n] for k, n in totals.most_common()], "bar")],
         scope=scope)
