# SPDX-License-Identifier: Apache-2.0
"""Review deadlines of administrative rules (LAWGO_ANALYSES N3).

Rules issued under the 훈령ㆍ예규 등의 발령 및 관리에 관한 규정 carry a 재검토기한 clause, in two shapes:
rolling ("2018년 1월 1일 기준으로 매 3년이 되는 시점(매 3년째의 12월 31일까지를 말한다)마다 그 타당성을 검토") or a fixed
date ("…조치를 하여야 하는 기한은 2017년 10월 22일까지로 한다"). The input is the pinned admrule-kr as the stage 01b
tables (docs_admrule.jsonl, units_admrule.jsonl). Per rule: the clause is found in the units, classified, and its
dates are compared with the reference date and the date of the rule's latest 발령. The rule kinds and ministries
are tabulated, also for the rules that have no clause.

A due date that has passed without a newer 발령 is a review candidate: the review may have ended without a change, a
rule may be exempt, and the clause may sit in a text the unit split did not reach.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from pathlib import Path

from .common import (C, Board, Cache, MissingData, Result, Scope, bar, emit, parse_date, read_jsonl, read_lines, share,
                     split_uid, uid_of)

CLASSES = {
    "rolling_ok": ("rolling clause; the rule was issued within the latest completed cycle, or no due date has passed yet",
                   "주기형 조항; 가장 최근에 끝난 주기 안에 발령되었거나 아직 기한이 지나지 않음"),
    "rolling_cycle_unamended": ("rolling clause; a due date has passed and the rule was last issued before the cycle it ended",
                                "주기형 조항; 기한이 지났고 그 주기가 시작되기 전 발령 이후 새 발령 없음"),
    "rolling_no_anchor": ("rolling period without a starting date in the clause", "주기는 있으나 기준일이 조항에 없음"),
    "fixed_pending": ("fixed deadline later than the reference date", "고정 기한이 기준일 이후"),
    "fixed_passed_not_reissued": ("fixed deadline passed and the rule was not issued again after it",
                                  "고정 기한이 지났고 그 뒤 발령 없음"),
    "fixed_passed_reissued": ("fixed deadline passed, the rule was issued again later but kept the old date",
                              "고정 기한이 지났고 그 뒤 발령되었으나 옛 기한이 남음"),
    "clause_unparsed": ("a review clause whose period or date the patterns do not read", "검토 조항은 있으나 주기·기한을 읽지 못함"),
    "no_clause": ("no review clause found in the units of the rule", "재검토기한 조항이 없음"),
}
RE_CUE = re.compile(r"재검토\s*기한|발령\s*및\s*관리에\s*관한\s*규정|타당성을\s*검토하여\s*개선")
RE_TITLE_CUE = re.compile(r"재검토\s*기한")
RE_ANCHOR = re.compile(r"(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일(?:을|에|부터)?\s*(?:기준|기산|부터)")
RE_ANCHOR_EFFECTIVE = re.compile(r"(?:시행일|발령일|고시일|공고일)(?:을|부터)?\s*(?:기준|기산)")
RE_PERIOD = re.compile(r"매\s*(\d+)\s*년|(\d+)\s*년\s*마다|(\d+)\s*년이\s*되는\s*시점[^.]{0,60}?마다")
RE_ONCE = re.compile(r"(\d+)\s*년이\s*되는\s*시점")
RE_ENDING = re.compile(r"(?:매\s*)?\d+\s*년째(?:의|에)?\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일")
RE_FIXED = re.compile(r"(\d{4})\s*년\s*(\d{1,2})\s*월\s*(\d{1,2})\s*일\s*까지")
RE_NEXT_ARTICLE = re.compile(r"제\s*\d+\s*조(?:의\d+)?\s*\(")
CLAUSE_CHARS = 420


def add_years(d: date, n: int) -> date:
    try:
        return d.replace(year=d.year + n)
    except ValueError:                              # 29 February
        return d.replace(year=d.year + n, day=28)


def make_date(y, m, d) -> date | None:
    try:
        return date(int(y), int(m), int(d))
    except ValueError:
        return None


def due_dates(anchor: date, years: int, ending: tuple[int, int] | None, ref: date):
    """Yield the due dates of the rolling cycle in order, until the first one after `ref` (that one is yielded too)."""
    for k in range(1, 60):
        due = add_years(anchor, years * k) - timedelta(days=1)
        if ending:
            for step in range(0, 400):              # the first day with the stated month and day
                cand = due + timedelta(days=step)
                if (cand.month, cand.day) == ending:
                    due = cand
                    break
        yield k, due
        if due > ref:
            return


def parse_clause(text: str, promulgated: date | None, ref: date, effective: date | None = None) -> dict:
    """The review clause of a rule as a row part: class, type and the dates the clause gives."""
    text = re.sub(r"\s+", " ", text).strip()
    period, anchor_m, end_m, fixed_m = RE_PERIOD.search(text), RE_ANCHOR.search(text), RE_ENDING.search(text), RE_FIXED.search(text)
    if period:
        years = int(period[1] or period[2] or period[3])
        anchor = make_date(*anchor_m.groups()) if anchor_m else effective if RE_ANCHOR_EFFECTIVE.search(text) else None
        out = {"clause_type": "rolling", "period_years": years, "anchor": anchor.isoformat() if anchor else ""}
        if not anchor or years < 1:
            return {**out, "class": "rolling_no_anchor"}
        ending = (int(end_m[1]), int(end_m[2])) if end_m else None
        last = prev = None
        nxt = None
        for k, due in due_dates(anchor, years, ending, ref):
            if due <= ref:
                prev, last = last, due
            else:
                nxt = due
        window_start = prev or anchor
        out |= {"last_due": last.isoformat() if last else "", "next_due": nxt.isoformat() if nxt else "",
                "days_since_last_due": (ref - last).days if last else None}
        if last and (promulgated is None or promulgated <= window_start):
            return {**out, "class": "rolling_cycle_unamended"}
        return {**out, "class": "rolling_ok"}
    if fixed_m:
        deadline = make_date(*fixed_m.groups())
        if deadline:
            out = {"clause_type": "fixed", "deadline": deadline.isoformat()}
            if deadline > ref:
                return {**out, "class": "fixed_pending"}
            out["days_since_deadline"] = (ref - deadline).days
            return {**out, "class": "fixed_passed_reissued" if promulgated and promulgated > deadline
                    else "fixed_passed_not_reissued"}
    return {"clause_type": "unparsed", "class": "clause_unparsed"}


def find_clauses(units_path: Path, cache: Cache, board: Board, wanted) -> tuple[dict[str, str], int]:
    """{rule uid: clause text}: the articles titled or worded as a review clause, with their paragraphs and items."""
    parts: dict[str, list[str]] = defaultdict(list)
    flagged: tuple[str, str] | None = None          # (rule, article) of an article whose title holds a cue
    n = 0
    for n, line in enumerate(read_lines(units_path, cache), 1):
        if n % 100000 == 0:
            board.tick(n)
        uid = uid_of(line)
        doc, art = split_uid(uid)
        if wanted is not None and doc not in wanted:
            continue
        under = flagged is not None and (doc, art) == flagged and uid.count(".") > 1
        if not under and not RE_CUE.search(line):
            continue
        u = json.loads(line)
        if u.get("deleted"):
            continue
        is_article = u.get("kind") == "article"
        if is_article:
            flagged = (doc, art) if RE_TITLE_CUE.search(str(u.get("title") or "")) else None
        text = str(u.get("text") or "")
        if is_article and RE_TITLE_CUE.search(str(u.get("title") or "")):
            text = f"{u.get('title')} {text}"
        if under or RE_CUE.search(text):
            parts[doc].append(text)
    return {d: " ".join(p) for d, p in parts.items()}, n


def clause_sentence(text: str) -> str:
    """The clause: from the first cue (재검토기한, the regulation's name, 타당성을 검토하여) to the next article or 420 characters."""
    text = re.sub(r"\s+", " ", text).strip()
    m = RE_CUE.search(text)
    if not m:
        return text[:CLAUSE_CHARS]
    start = m.start() if RE_TITLE_CUE.match(text, m.start()) else max(0, m.start() - 60)
    tail = text[start:start + CLAUSE_CHARS]
    nxt = RE_NEXT_ARTICLE.search(tail, 8)
    return (tail[:nxt.start()] if nxt else tail).strip()


def review_deadline(a, cache: Cache, board: Board, dest: Path) -> None:
    ref = parse_date(a.date)
    if ref is None:
        raise MissingData(f"--date {a.date!r} is not a date, expected YYYYMMDD")
    scope = Scope(a.laws)
    board.step("docs_admrule")
    docs = {}
    for d in read_jsonl(a.units / "docs_admrule.jsonl", cache):
        if scope.has(d.get("uid"), d.get("title")):
            docs[d["uid"]] = d
    if not docs:
        raise MissingData(f"no rules in docs_admrule.jsonl of {a.units}")
    board.step("units_admrule")
    clauses, n_units = find_clauses(a.units / "units_admrule.jsonl", cache, board, set(docs) if scope else None)
    board.step("classify", len(docs))
    rows, count = [], Counter()
    per_kind: dict[str, Counter] = defaultdict(Counter)
    per_ministry: dict[str, Counter] = defaultdict(Counter)
    for i, (uid, d) in enumerate(sorted(docs.items())):
        promulgated = parse_date(d.get("promulgated"))
        text = clauses.get(uid, "")
        if text:
            clause = clause_sentence(text)
            part = parse_clause(clause, promulgated, ref, parse_date(d.get("effective")))
            part["clause"] = clause
        else:
            part = {"clause_type": "none", "class": "no_clause"}
        kind, ministry = str(d.get("kind") or "(none)"), str(d.get("ministry") or d.get("issuer") or "(none)")
        row = {"uid": uid, "title": d.get("title", ""), "kind": kind, "ministry": ministry,
               "promulgated": str(d.get("promulgated") or ""), "effective": str(d.get("effective") or ""),
               "status": d.get("status", ""), **part}
        rows.append(row)
        count[part["class"]] += 1
        per_kind[kind][part["class"]] += 1
        per_ministry[ministry][part["class"]] += 1
        board.tick(i + 1)
        board.peek(rows, {k: v for k, v in count.items()})
    order = {c: n for n, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], r["ministry"], r["uid"]))

    def table(name: str, by: dict[str, Counter]) -> list[dict]:
        out = []
        for key, c in by.items():
            total = sum(c.values())
            with_clause = total - c["no_clause"]
            out.append({name: key, "rules": total, "with_clause": with_clause, "share_with_clause": share(with_clause, total),
                        **{k: c[k] for k in CLASSES}})
        return sorted(out, key=lambda r: (-r["rules"], r[name]))

    kind_rows, ministry_rows = table("kind", per_kind), table("ministry", per_ministry)
    candidates = ("rolling_cycle_unamended", "fixed_passed_not_reissued", "fixed_passed_reissued", "rolling_no_anchor",
                  "clause_unparsed")
    with_clause = len(rows) - count["no_clause"]
    coverage = {"rules": len(rows), "units_read": n_units, "reference_date": ref.isoformat(),
                "with_clause": with_clause, "share_with_clause": share(with_clause, len(rows))}
    res = Result("official_local_review_deadline", "Review deadlines of administrative rules", "행정규칙 재검토기한",
                 CLASSES, None)
    res.step("clauses", "Review clause text found per rule", "규칙별로 찾은 재검토 조항",
             [{"uid": u, "clause": clause_sentence(t)} for u, t in sorted(clauses.items())],
             {"rules_with_cue": len(clauses)})
    res.step("classify", "Class per rule", "규칙별 분류", rows, {k: count[k] for k in CLASSES if count[k]})
    res.step("per_kind", "Classes per rule kind", "행정규칙 종류별 분류", kind_rows, {"kinds": len(kind_rows)})
    res.step("per_ministry", "Classes per ministry", "부처별 분류", ministry_rows, {"ministries": len(ministry_rows)})
    emit(res, a, dest, cache, rows,
         [C("uid", "Rule", "text", "행정규칙"), C("title", "Title", "text", "행정규칙명"), C("kind", "Kind", "text", "종류"),
          C("ministry", "Ministry", "text", "소관부처"), C("promulgated", "Issued", "text", "발령일자"),
          C("class", "Class", "text", "분류"), C("clause", "Clause", "text", "조항")],
         {**{f"coverage.{k}": v for k, v in coverage.items() if isinstance(v, (int, float))},
          "candidates": sum(count[k] for k in candidates), "kinds": len(kind_rows), "ministries": len(ministry_rows)},
         ["Input: docs_admrule.jsonl and units_admrule.jsonl of stage 01b (the pinned admrule-kr); sizes and hashes are in snapshot.jsonl.",
          "Clause: the articles whose title or text holds 재검토, 타당성을 검토 or 폐지, 개정 등의 조치, with their paragraphs and items.",
          "Rolling: a period (`매 N년`, `N년마다`) and a starting date (`YYYY년 M월 D일 기준`); due dates are the starting date plus",
          "  k periods less a day (moved to the month and day named in `매 N년째의 M월 D일까지를 말한다`). `rolling_cycle_unamended`:",
          "  a due date has passed and the rule's 발령일자 is not later than the due date before it (or the starting date).",
          "Fixed: `YYYY년 M월 D일까지` when no period is given; passed deadlines split by whether the rule was issued again after it.",
          "A rule is read at its pinned version (admrule-kr HEAD); older versions are not looked at. The reference date is --date",
          f"  (default: the corpus pin date), here {ref.isoformat()}.",
          "kinds.jsonl, ministries.jsonl: per kind and per ministry the rule count, the share with a clause and the classes.",
          "`no_clause` is not a defect by itself: some kinds and subjects are outside the regulation that requires the clause."],
         {"coverage": coverage},
         chart={"title": "Rules by class", "title_ko": "분류별 규칙 수", "points": [[k, count[k]] for k in CLASSES if count[k]]},
         extra={"kinds": kind_rows, "ministries": ministry_rows},
         charts=[bar("share_by_kind", "Share of rules with a review clause, by kind", "종류별 재검토 조항 비율",
                     [[r["kind"], r["share_with_clause"]] for r in kind_rows[:20]], "bar", "share")],
         scope=scope)
