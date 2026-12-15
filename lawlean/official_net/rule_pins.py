# SPDX-License-Identifier: Apache-2.0
"""Pin freshness of administrative rules and ordinances (LAWGO_ANALYSES B9).

The pinned admrule-kr and ordinance-kr hold one text per rule or ordinance. admrulList and ordinList say which version
law.go.kr lists now (`발령일자` or `공포일자`, `시행일자`, serial number). A listed version that is later than the pin
makes the pin a stale-pin candidate, as the statute check of F7.1 does for statutes.
"""
from __future__ import annotations

import re
from collections import Counter
from datetime import datetime
from pathlib import Path

from lawlean.llmops import lawgo

from .article_dates import C, Scope, bar, emit
from .common import Board, Cache, MissingData, Result
from .versions import digits

CLASSES = {
    "stale_pin": ("law.go.kr lists a later version than the pin", "국가법령정보에 고정본보다 나중 버전이 있음"),
    "effective_differs": ("same promulgation date, different effective date", "발령일은 같고 시행일이 다름"),
    "pin_newer_than_list": ("the pin is later than the list (the list may be older than the corpus)",
                            "고정본이 목록보다 나중임(목록이 말뭉치보다 오래되었을 수 있음)"),
    "not_in_list": ("the pinned rule is not in the list", "고정된 규정이 목록에 없음"),
}
# corpus -> (docs file, list target, list-row keys: id, serial, promulgated, name, issuer)
CORPORA = {
    "admrule": ("docs_admrule.jsonl", "admrulList", ("행정규칙ID", "행정규칙일련번호", "발령일자", "행정규칙명", "소관부처명")),
    "ordinance": ("docs_ordinance.jsonl", "ordinList", ("자치법규ID", "자치법규일련번호", "공포일자", "자치법규명", "지자체기관명")),
}
RE_DUP = re.compile(r"_\d+$")


def gap_days(early: str, late: str) -> int | None:
    try:
        return (datetime.strptime(late, "%Y%m%d") - datetime.strptime(early, "%Y%m%d")).days
    except ValueError:
        return None


def rule_pins(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    rows, unpinned, stats = [], [], Counter()
    sizes: dict[str, dict] = {}
    for corpus, (docs_file, target, (k_id, k_serial, k_date, k_name, k_issuer)) in CORPORA.items():
        path = a.units / docs_file
        if not path.is_file():
            stats[f"{corpus}.pin_table_missing"] = 1
            continue
        board.step(f"{corpus}: pinned table")
        pinned: dict[str, dict] = {}
        for d in lawgo.jsonl(path):
            key = RE_DUP.sub("", d["uid"]).lstrip("RO")
            old = pinned.get(key)
            if old is None or digits(d.get("promulgated")) >= digits(old.get("promulgated")):
                pinned[key] = d
        board.step(f"{corpus}: {target}")
        listed: dict[str, dict] = {}
        for d in cache.list_docs(target, board=board):
            if not d.get(k_id):
                continue
            mark = (digits(d.get(k_date)), digits(d.get("시행일자")), str(d.get(k_serial, "")))
            if str(d[k_id]) not in listed or mark > listed[str(d[k_id])]["_mark"]:
                listed[str(d[k_id])] = {**d, "_mark": mark}
        board.step(f"{corpus}: compare", len(pinned))
        for i, (key, doc) in enumerate(sorted(pinned.items())):
            title = doc.get("title", "")
            if not scope.has(doc["uid"], key, title):
                continue
            stats[f"{corpus}.pinned"] += 1
            pin_prom, pin_eff = digits(doc.get("promulgated")), digits(doc.get("effective"))
            row = {"corpus": corpus, "uid": doc["uid"], "title": title,
                   "issuer": doc.get("issuer") or doc.get("ministry") or "", "pin_promulgated": pin_prom,
                   "pin_effective": pin_eff, "list_promulgated": "", "list_effective": "", "list_serial": "",
                   "days_behind": None, "class": ""}
            item = listed.get(key)
            if item is None:
                row["class"] = "not_in_list"
            else:
                lp, le = item["_mark"][0], item["_mark"][1]
                row.update({"list_promulgated": lp, "list_effective": le, "list_serial": item["_mark"][2],
                            "days_behind": gap_days(pin_prom, lp) if pin_prom and lp else None})
                if lp > pin_prom:
                    row["class"] = "stale_pin"
                elif lp < pin_prom:
                    row["class"] = "pin_newer_than_list"
                elif le != pin_eff and le and pin_eff:
                    row["class"] = "effective_differs"
            stats[f"{corpus}.{row['class'] or 'same'}"] += 1
            if row["class"]:
                rows.append(row)
            board.tick(i + 1, len(pinned))
            board.peek(rows, {k: v for k, v in stats.items() if not k.endswith("pinned")})
        unpinned += [{"corpus": corpus, "id": k, "title": d.get(k_name, ""), "issuer": d.get(k_issuer, ""),
                      "promulgated": d["_mark"][0], "serial": d["_mark"][2]}
                     for k, d in sorted(listed.items()) if k not in pinned and scope.has(k, d.get(k_name))]
        stats[f"{corpus}.listed"] = len(listed)
        stats[f"{corpus}.listed_not_pinned"] = sum(u["corpus"] == corpus for u in unpinned)
        sizes[corpus] = {"pinned": len(pinned), "listed": len(listed)}
    if not sizes:
        raise MissingData(f"no pinned rule table (docs_admrule.jsonl, docs_ordinance.jsonl) in {a.units}")
    order = {c: n for n, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], r["corpus"], -(r["days_behind"] or 0), r["uid"]))
    behind = [r["days_behind"] for r in rows if r["class"] == "stale_pin" and r["days_behind"] is not None]
    buckets = Counter()
    for d in behind:
        buckets["under 1 year" if d < 365 else "1-3 years" if d < 1095 else "over 3 years"] += 1
    res = Result("official_rule_pins", "Pin freshness of rules and ordinances", "행정규칙·자치법규 고정본의 최신성", CLASSES)
    res.step("pins", "Pinned rules and ordinances (docs tables of stage 01b)", "고정된 규정(01b 문서 표)", [],
             {f"{c}.pinned": s["pinned"] for c, s in sizes.items()})
    res.step("lists", "Latest listed version per rule (admrulList, ordinList)", "규정별 최신 목록 버전", [],
             {f"{c}.listed": s["listed"] for c, s in sizes.items()})
    res.step("compare", "Compare dates per rule id", "규정 ID별 날짜 비교", rows)
    res.step("unpinned", "Listed rules the pin does not hold", "목록에는 있으나 고정본에 없는 규정", unpinned,
             {"listed_not_pinned": len(unpinned)})
    emit(res, a, dest, cache, rows,
         [C("uid", "Rule", "text", "규정"), C("title", "Title", "text", "규정명"), C("issuer", "Issuer", "text", "발령 기관"),
          C("pin_promulgated", "Pinned promulgation", "text", "고정본 발령일"),
          C("list_promulgated", "Listed promulgation", "text", "목록 발령일"),
          C("days_behind", "Days behind", "int", "뒤처진 일수"), C("class", "Class", "text", "분류")],
         dict(sorted(stats.items())),
         ["Pinned side: `docs_admrule.jsonl` and `docs_ordinance.jsonl` of stage 01b (uid R<행정규칙ID>, O<자치법규ID>).",
          "Listed side: admrulList and ordinList, the row with the latest promulgation date per id.",
          "Compared by id and dates, not by serial number: the pinned tables do not carry the serial number.",
          "Dates are promulgation (`발령일자`, `공포일자`) first, then `시행일자`. The list is a snapshot of one day; a rule",
          "  amended since the list was taken is not stale in this sense.",
          "listed_not_pinned (steps/unpinned.jsonl) are rules the pin does not hold at all."],
         {},
         charts=[bar("behind", "Stale pins by how far behind they are", "뒤처진 정도별 고정본",
                     [[k, buckets.get(k, 0)] for k in ("under 1 year", "1-3 years", "over 3 years")], "bar")],
         chart={"title": "Pin freshness per corpus", "title_ko": "말뭉치별 고정본 최신성",
                "points": [[f"{c}: {k}", n] for c in sizes for k in CLASSES for n in [stats[f"{c}.{k}"]] if n]},
         scope=scope)
