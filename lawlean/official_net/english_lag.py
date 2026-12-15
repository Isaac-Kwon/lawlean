# SPDX-License-Identifier: Apache-2.0
"""How far the English versions lag the Korean text (LAWGO_ANALYSES C4).

An elaw body says which Korean promulgation it translates (`InfSection.ancYd`, `ancNo`). eflawList lists every Korean
version of the same law (`lsId` = 법령ID). The lag is the time and the number of Korean versions between the two.
Caveat data for the viewer: an English text is a translation of an older Korean text, not the law in force.
"""
from __future__ import annotations

import statistics
from collections import Counter, defaultdict
from datetime import datetime
from pathlib import Path

from lawlean.llmops import lawgo_net

from .article_dates import C, Scope, emit
from .common import Board, Cache, MissingData, Result
from .versions import digits, eflaw_versions, repeal_of

CLASSES = {
    "behind_under_1y": ("the newest Korean version is less than a year later than the translated one",
                        "번역한 한글 버전보다 최신 한글 버전이 1년 미만 뒤"),
    "behind_1_to_3y": ("one to three years later", "1년 이상 3년 미만 뒤"),
    "behind_over_3y": ("three years or more later", "3년 이상 뒤"),
    "english_newer": ("the translated promulgation is later than any Korean version listed",
                      "번역한 공포일이 목록의 모든 한글 버전보다 늦음"),
    "ko_repealed": ("the Korean law is repealed; the English text remains", "한글 법령은 폐지되었으나 영문이 남아 있음"),
    "ko_missing": ("eflawList has no Korean version of this law id", "eflawList에 이 법령ID의 한글 버전이 없음"),
}


def days(early: str, late: str) -> int:
    return (datetime.strptime(late, "%Y%m%d") - datetime.strptime(early, "%Y%m%d")).days


def english_versions(cache: Cache, board: Board) -> dict[str, list[dict]]:
    """{law uid: [English versions]} from elawList, with `ancYd` and `ancNo` of the body where it is cached."""
    out: dict[str, list[dict]] = defaultdict(list)
    for d in cache.list_docs("elawList", board=board):
        if d.get("법령ID") and d.get("법령일련번호"):
            out[lawgo_net.law_id(d["법령ID"])].append({
                "mst": str(d["법령일련번호"]), "name": str(d.get("법령명한글", "")), "english": str(d.get("법령명영문", "")),
                "code": str(d.get("현행연혁코드", "")), "announced": digits(d.get("공포일자")), "number": str(d.get("공포번호", "")),
                "from_body": False})
    board.step("elaw")
    bodies = {f.stem: f for f in cache.files("elaw", "*.json")}
    for i, (uid, versions) in enumerate(sorted(out.items())):
        for v in versions:
            doc = cache.load(bodies[v["mst"]]) if v["mst"] in bodies else None
            info = ((doc or {}).get("Law") or {}).get("InfSection") or {}
            if digits(info.get("ancYd")):
                v.update({"announced": digits(info["ancYd"]), "number": str(info.get("ancNo", v["number"])), "from_body": True,
                          "english": str(info.get("lsNmEng") or v["english"])})
        board.tick(i + 1, len(out))
    return out


def english_lag(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    board.step("elawList")
    english = english_versions(cache, board)
    board.step("eflawList")
    korean = eflaw_versions(cache, board)
    board.step("compare", len(english))
    rows, stats, lags = [], Counter(), []
    for i, (uid, versions) in enumerate(sorted(english.items())):
        newest = max(versions, key=lambda v: (v["announced"], v["mst"]))
        if not scope.has(uid, newest["name"]):
            continue
        ko = [v for v in korean.get(uid, []) if v["promulgated"] and v["promulgated"] <= a.date]
        latest = max(ko, key=lambda v: (v["promulgated"], v["effective"]), default=None)
        newer = [v for v in ko if v["promulgated"] > newest["announced"]]
        gap = days(newest["announced"], latest["promulgated"]) if newest["announced"] and latest else None
        stats["laws"] += 1
        stats["from_body"] += newest["from_body"]
        if not korean.get(uid):
            cls = "ko_missing"
        elif repeal_of(korean[uid], a.date) and repeal_of(korean[uid], a.date)[0] == "repealed":
            cls = "ko_repealed"
        elif latest is None or not newest["announced"]:
            cls = "ko_missing"
        elif not newer:
            cls = "english_newer" if newest["announced"] > latest["promulgated"] else "up_to_date"
        else:
            cls = "behind_under_1y" if gap < 365 else "behind_1_to_3y" if gap < 1095 else "behind_over_3y"
        stats[cls] += 1
        if cls.startswith("behind"):
            lags.append(gap)
        if cls != "up_to_date":
            rows.append({"law": uid, "title": newest["name"], "english_title": newest["english"],
                         "english_announced": newest["announced"], "english_number": newest["number"],
                         "korean_latest": latest["promulgated"] if latest else "", "korean_versions_after": len(newer),
                         "lag_days": gap, "english_versions": len(versions), "from_body": newest["from_body"], "class": cls})
        board.tick(i + 1, len(english))
        board.peek(rows, {k: v for k, v in stats.items() if k not in ("laws", "from_body")})
    if not stats["laws"]:
        raise MissingData("no English law of the selection")
    order = {c: n for n, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], -(r["lag_days"] or 0), r["law"]))
    res = Result("official_english_lag", "Lag of the English versions", "영문본의 지연", CLASSES)
    res.step("english", "English versions and the Korean promulgation they follow", "영문 버전과 따르는 한글 공포",
             [{"law": u, "mst": v["mst"], "announced": v["announced"], "number": v["number"], "from_body": v["from_body"]}
              for u, vs in sorted(english.items()) for v in vs], {"laws": len(english)})
    res.step("korean", "Korean versions promulgated up to the reference date", "기준일까지 공포된 한글 버전", [],
             {"laws_with_versions": len(korean)})
    res.step("compare", "Lag per law", "법령별 지연", rows, {k: v for k, v in stats.items()})
    buckets = Counter({"up to date": stats["up_to_date"], "under 1 year": stats["behind_under_1y"],
                       "1-3 years": stats["behind_1_to_3y"], "over 3 years": stats["behind_over_3y"]})
    emit(res, a, dest, cache, rows,
         [C("law", "Law", "law_id", "법령"), C("title", "Title", "text", "법령명"), C("english_title", "English title", "text", "영문명"),
          C("english_announced", "English follows promulgation", "text", "영문이 따르는 공포일"),
          C("korean_latest", "Latest Korean promulgation", "text", "최신 한글 공포일"),
          C("korean_versions_after", "Korean versions since", "int", "그 뒤 한글 버전 수"),
          C("lag_days", "Lag (days)", "int", "지연(일)"), C("class", "Class", "text", "분류")],
         {**dict(stats), "median_lag_days": int(statistics.median(lags)) if lags else 0,
          "max_lag_days": max(lags, default=0)},
         ["English side: elawList (one row per translated version); the promulgation it follows is `ancYd` of the elaw body,",
          "  else the list's `공포일자` (`from_body` in the rows says which).",
          "Korean side: eflawList versions promulgated on or before the reference date.",
          "Lag = days from the translated promulgation to the newest Korean promulgation; behind = a Korean version exists after it.",
          "Laws whose English text is up to date are counted, not listed.",
          "An English text may be revised later than its source date says; a lag is a caution for the reader, not a fault."],
         {"date": a.date},
         chart={"title": "Laws by how far the English version lags", "title_ko": "영문본 지연 정도별 법령 수",
                "points": [[k, buckets[k]] for k in ("up to date", "under 1 year", "1-3 years", "over 3 years")]},
         scope=scope)
