# SPDX-License-Identifier: Apache-2.0
"""Who owns and who answers for the administrative rules (LAWGO_ANALYSES H3).

admrulList names the responsible body (`소관부처명`) of every rule; the cached bodies add the department that answers
for it (`담당부서기관명`) and an office telephone number. This is a statistic and viewer metadata. Names of persons
(`담당자명`) are not read.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path

from .article_dates import C, Scope, emit
from .common import Board, Cache, MissingData, Result

CLASSES = {
    "no_department": ("a current rule whose body names no department", "담당부서가 적혀 있지 않은 현행 행정규칙"),
    "no_phone": ("a current rule whose body has no telephone number", "전화번호가 없는 현행 행정규칙"),
    "ministry_differs_from_list": ("the body names another responsible body than the list",
                                  "본문과 목록의 소관부처가 다른 행정규칙"),
    "department_of_other_body": ("the department is written as another body's department",
                                 "담당부서가 다른 기관의 부서로 적혀 있음"),
}
RE_DEPT = re.compile(r"^\s*([^()]+?)\s*\(([^()]*)\)\s*$")


def share(n: int, total: int) -> float:
    return round(n / total, 4) if total else 0.0


def rule_owners(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    board.step("admrulList")
    listed: dict[str, dict] = {}
    for d in cache.list_docs("admrulList", board=board):
        if d.get("행정규칙일련번호"):
            listed[str(d["행정규칙일련번호"])] = d
    bodies = cache.files("admrul", "**/*.json")
    if not bodies:
        raise MissingData(f"no cached admrul bodies in {cache.root}")
    board.step("admrul", len(bodies))
    rows, stats = [], Counter()
    owners: dict[tuple, dict] = {}
    ministries: dict[str, Counter] = defaultdict(Counter)
    for i, path in enumerate(bodies):
        board.tick(i + 1, len(bodies))
        doc = cache.load(path)
        info = ((doc or {}).get("AdmRulService") or {}).get("행정규칙기본정보") if isinstance(doc, dict) else None
        if not isinstance(info, dict):
            continue
        serial, title = str(info.get("행정규칙일련번호") or path.stem), str(info.get("행정규칙명", ""))
        if not scope.has(serial, title):
            continue
        current = info.get("현행여부") == "Y"
        ministry, dept, phone = str(info.get("소관부처명") or ""), str(info.get("담당부서기관명") or "").strip(), \
            str(info.get("전화번호") or "").strip()
        stats["bodies"] += 1
        stats["current"] += current
        item = listed.get(serial)
        issues = []
        if current and not dept:
            issues.append("no_department")
        if current and not phone:
            issues.append("no_phone")
        if item and ministry and item.get("소관부처명") and ministry != item["소관부처명"]:
            issues.append("ministry_differs_from_list")
        m = RE_DEPT.match(dept)
        if current and m and ministry and m[1] != ministry and ministry not in m[1] and m[1] not in ministry:
            issues.append("department_of_other_body")
        for cls in issues:
            stats[cls] += 1
            rows.append({"serial": serial, "title": title, "kind": str(info.get("행정규칙종류", "")), "ministry": ministry,
                         "list_ministry": str((item or {}).get("소관부처명", "")), "department": dept, "phone": phone,
                         "current": current, "class": cls})
        if current:
            c = ministries[ministry or "(none)"]
            c["bodies"] += 1
            c["with_department"] += bool(dept)
            c["with_phone"] += bool(phone)
            o = owners.setdefault((ministry, dept), {"ministry": ministry, "department": dept, "rules": 0, "phones": set()})
            o["rules"] += 1
            if phone:
                o["phones"].add(phone)
        board.peek(rows, {k: v for k, v in stats.items() if k in CLASSES})
    current_listed = Counter(str(d.get("소관부처명") or "(none)") for d in listed.values() if d.get("현행연혁구분") == "현행")
    for m, n in current_listed.items():
        ministries[m]["listed_current"] = n
    ministry_rows = sorted(({"ministry": m, "listed_current": c["listed_current"], "bodies_current": c["bodies"],
                             "with_department": c["with_department"], "with_phone": c["with_phone"],
                             "share_with_department": share(c["with_department"], c["bodies"]),
                             "share_with_phone": share(c["with_phone"], c["bodies"])} for m, c in ministries.items()),
                           key=lambda r: (-r["listed_current"], r["ministry"]))
    owner_rows = sorted(({"ministry": o["ministry"], "department": o["department"], "rules": o["rules"],
                          "phones": sorted(o["phones"])[:5], "phone_numbers": len(o["phones"])} for o in owners.values()),
                        key=lambda r: (-r["rules"], r["ministry"], r["department"]))
    order = {c: n for n, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], r["ministry"], r["serial"]))
    res = Result("official_rule_owners", "Ownership and contacts of administrative rules", "행정규칙의 소관과 담당", CLASSES)
    res.step("list", "Responsible body per rule (admrulList)", "규정별 소관부처(admrulList)", [],
             {"listed": len(listed), "listed_current": sum(current_listed.values())})
    res.step("bodies", "Department and telephone from the cached bodies", "저장된 본문의 담당부서와 전화번호", owner_rows,
             {"bodies": stats["bodies"], "current": stats["current"], "departments": len(owner_rows)})
    res.step("per_ministry", "Coverage of the contact fields per ministry", "부처별 담당 정보 현황", ministry_rows,
             {"ministries": len(ministry_rows)})
    res.step("classify", "Rules with a gap or a mismatch", "정보가 없거나 어긋난 규정", rows)
    emit(res, a, dest, cache, rows,
         [C("serial", "Rule", "text", "행정규칙"), C("title", "Title", "text", "규정명"), C("ministry", "Ministry", "text", "소관부처"),
          C("department", "Department", "text", "담당부서"), C("phone", "Phone", "text", "전화번호"),
          C("list_ministry", "Ministry in the list", "text", "목록의 소관부처"), C("class", "Class", "text", "분류")],
         {"listed": len(listed), "bodies_read": stats["bodies"], "current_bodies": stats["current"],
          "ministries": len(ministry_rows), "departments": len(owner_rows)},
         ["List: admrulList (`소관부처명`, `현행연혁구분`). Bodies: `행정규칙기본정보` of the cached admrul answers",
          "  (`소관부처명`, `담당부서기관명`, `전화번호`, `현행여부`). Only about four fifths of the rules have a cached body.",
          "Gaps (no department, no phone) are reported for current rules only. The name of the person in charge is not read.",
          "A department written as `<body>(<unit>)` with another body than the responsible one is a candidate: the field",
          "  has no fixed format and agencies under a ministry are named in many ways.",
          "owners.jsonl: departments with their rule counts and office numbers; ministries.jsonl: coverage per ministry."],
         {}, extra={"owners": owner_rows, "ministries": ministry_rows},
         chart={"title": "Current rules per ministry", "title_ko": "부처별 현행 행정규칙 수",
                "points": [[r["ministry"], r["listed_current"]] for r in ministry_rows[:20]]},
         scope=scope)
