# SPDX-License-Identifier: Apache-2.0
"""Duties that are sanctioned through an annex (LAWGO_ANALYSES F2), from annex titles only.

Our sanction map follows the penalty articles of the text. Many statutes leave the amounts and grades to an annex of
the decree or the rule (과태료의 부과기준, 행정처분 기준). The article of the statute then says only that the
amounts are "대통령령으로 정한다". A duty article that the unsanctioned-duty list (stage 03) holds, in a law that
has a sanction-like annex itself or in a subordinate regulation, is a "sanctioned via annex" candidate.
Only the annex titles (licbyl) are read: the annex files are not collected, so no table is checked.
"""
from __future__ import annotations

import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llmops import lawgo

from .article_dates import C, Scope, emit
from .common import Board, Cache, MissingData, Result
from .versions import digits

CLASSES = {
    "annex_fine_table": ("the law has an annex on fines or surcharges (과태료, 과징금 ...), amounts are in the annex",
                         "과태료·과징금 등 금액을 정한 별표가 있는 법령의 의무 조문"),
    "annex_disposition": ("the law has an annex of disposition standards (행정처분 기준 ...)",
                          "행정처분 기준 별표가 있는 법령의 의무 조문"),
    "annex_other_sanction": ("the law has another sanction-like annex (벌칙, 제재, 징계 ...)",
                             "벌칙·제재·징계 등 다른 제재성 별표가 있는 법령의 의무 조문"),
}
PATTERNS = (("annex_fine_table", re.compile(r"과태료|과징금|부과기준|부과\s*기준|가산금|과료")),
            ("annex_disposition", re.compile(r"처분\s*기준|행정처분|영업정지|자격정지|등록취소|허가취소")),
            ("annex_other_sanction", re.compile(r"벌칙|제재|징계|벌금|위반행위")))
ORDER = {k: i for i, (k, _) in enumerate(PATTERNS)}


def annex_class(title: str) -> str | None:
    return next((k for k, p in PATTERNS if p.search(title or "")), None)


def sanction_annexes(cache: Cache, board: Board) -> dict[str, list[tuple[str, str]]]:
    """{law uid: [(class, annex title)]} of the newest version of every law in licbyl."""
    rows, latest = [], {}
    for d in cache.list_docs("licbyl", board=board):
        if not d.get("관련법령ID") or not d.get("별표명"):
            continue
        key = str(d["관련법령ID"])
        latest[key] = max(latest.get(key, 0), int(digits(d.get("관련법령일련번호")) or 0))
        rows.append(d)
    out: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for d in rows:
        key = str(d["관련법령ID"])
        if int(digits(d.get("관련법령일련번호")) or 0) != latest[key]:
            continue
        cls = annex_class(str(d["별표명"]))
        if cls and (cls, str(d["별표명"])) not in out["L" + key.zfill(6)]:
            out["L" + key.zfill(6)].append((cls, str(d["별표명"])))
    return out


def read_unsanctioned(path: Path) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def annex_sanctions(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    path = Path(a.graph or a.units) / "analysis" / "unsanctioned_duties.csv"
    if not path.is_file():
        raise MissingData(f"no unsanctioned_duties.csv (stage 03 analysis) at {path}")
    if not cache.files("licbyl", "all*.json"):
        raise MissingData(f"no cached licbyl annex list in {cache.root}")
    laws = lawgo.laws_of(a.units)
    board.step("licbyl")
    annexes = sanction_annexes(cache, board)
    children: dict[str, list[str]] = defaultdict(list)
    for uid, l in laws.items():
        if l.get("parent_uid"):
            children[l["parent_uid"]].append(uid)
    board.step("unsanctioned duties")
    duties = read_unsanctioned(path)
    rows, stats, by_law = [], Counter(), {}
    for i, d in enumerate(duties):
        uid = d["article"].split(".")[0]
        law = laws.get(uid, {})
        if not scope.has(uid, law.get("law_id"), law.get("title"), d.get("law")):
            continue
        stats["unsanctioned_duties"] += 1
        found = [("own", uid, c, t) for c, t in annexes.get(uid, [])]
        found += [("subordinate", sub, c, t) for sub in sorted(children.get(uid, [])) for c, t in annexes.get(sub, [])]
        if not found:
            stats["no_sanction_annex"] += 1
            continue
        found.sort(key=lambda f: (ORDER[f[2]], f[0] != "own", f[3]))
        cls = found[0][2]
        rows.append({"uid": d["article"], "law": d.get("law") or law.get("title", ""), "article_title": d.get("title", ""),
                     "class": cls, "annex_in": found[0][0], "annex_law": found[0][1],
                     "annex_law_title": laws.get(found[0][1], {}).get("title", ""), "annex": found[0][3],
                     "annexes": len(found), "other_annexes": [f[3] for f in found[1:4]]})
        stats[f"via_{found[0][0]}"] += 1
        by_law.setdefault(uid, Counter())[cls] += 1
        board.tick(i + 1, len(duties))
        board.peek(rows)
    rows.sort(key=lambda r: (ORDER[r["class"]], r["law"], r["uid"]))
    laws_with = [{"law": uid, "title": laws.get(uid, {}).get("title", ""), "duties_with_annex": sum(c.values()),
                  **{k: c[k] for k in CLASSES}} for uid, c in sorted(by_law.items(), key=lambda x: -sum(x[1].values()))]
    stats["laws_with_sanction_annex"] = len(annexes)
    stats["laws_with_candidates"] = len(by_law)
    stats["unsanctioned_in_laws_without_annex"] = stats["no_sanction_annex"]
    res = Result("official_annex_sanctions", "Duties sanctioned through an annex", "별표를 통해 제재되는 의무", CLASSES)
    res.step("annexes", "Annexes with sanction-like titles (newest version of each law)", "제재성 제목의 별표",
             [{"law": u, "title": laws.get(u, {}).get("title", ""), "class": c, "annex": t}
              for u, xs in sorted(annexes.items()) for c, t in xs],
             {"laws": len(annexes), "annexes": sum(len(x) for x in annexes.values())})
    res.step("duties", "Unsanctioned duty articles of stage 03", "제재가 없는 의무 조문(03 단계)",
             [{"uid": d["article"], "law": d.get("law", "")} for d in duties[:1000]], {"duties": len(duties)})
    res.step("match", "Match duties to annexes of their law and its subordinate regulations", "의무 조문과 별표의 연결", rows)
    emit(res, a, dest, cache, rows,
         [C("uid", "Article", "unit_id", "조문"), C("law", "Law", "text", "법령"), C("article_title", "Article title", "text", "조문 제목"),
          C("class", "Class", "text", "분류"), C("annex_in", "Annex of", "text", "별표 위치"),
          C("annex_law_title", "Annex law", "text", "별표가 있는 법령"), C("annex", "Annex title", "text", "별표명"),
          C("annexes", "Annexes", "int", "별표 수")],
         dict(sorted(stats.items())),
         ["Takes the unsanctioned duty articles of the stage 03 analysis (statutes only) and the annex titles of licbyl.",
          "An annex counts as sanction-like when its title has a word of the table in annex_sanctions.py (과태료, 과징금, 처분기준 ...);",
          "  the first class in that order names the row. The newest version of each law is read (as in annex-stats).",
          "A duty is a candidate when its law, or a decree or rule under it (parent link of stage 01), has such an annex.",
          "Only titles are read: the annex files are not collected, so whether the annex really covers the duty is not checked.",
          f"Duties with no sanction-like annex in their law family stay unsanctioned: {stats['no_sanction_annex']:,}."],
         {}, extra={"annex_laws": laws_with},
         chart={"title": "Candidates per law", "title_ko": "법령별 후보 수",
                "points": [[r["title"], r["duties_with_annex"]] for r in laws_with[:20]]},
         scope=scope)
