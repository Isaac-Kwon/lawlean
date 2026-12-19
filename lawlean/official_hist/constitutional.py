# SPDX-License-Identifier: Apache-2.0
"""N1: constitutional decisions cited by amendments (wave 17).

An amendment's 개정문 and 제개정이유 often say that the text was changed because the Constitutional Court held a
provision 헌법불합치, 위헌 or 한정위헌. This stage reads those two texts of every version of every law (eflaw bodies),
finds the decision words, the case numbers (2019헌마1234), the decision date, and a quoted deadline ("2024. 12. 31.까지
개정"), and gives the lag in days from the decision to the amending version's 공포일 and to its 시행일.

Matching is by words and is deliberately narrow: "위헌의 소지" (a doubt) is not a decision; "위헌결정", "위헌으로 결정",
"헌법불합치", "한정위헌" are. One decision text is one event, however many words it repeats. The same amendment appears in
several versions when its 시행일 is staggered; they are folded into the earliest one (`versions_folded`).
Rows are review candidates, not errors.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.platform import view

from . import common
from .common import Stats, C, Board, Cache, Reader, Result, bar, days_between, digits, emit, flat

CLASSES = {
    "later_note": ("a decision dated after the amendment (an editorial note that a provision became void)",
                   "개정보다 늦은 날짜의 결정(효력 상실을 알리는 편집 주기)"),
    "nonconforming": ("헌법불합치 decision cited", "헌법불합치 결정을 인용"),
    "limited_unconstitutional": ("한정위헌 decision cited", "한정위헌 결정을 인용"),
    "unconstitutional": ("위헌 decision (위헌결정, 위헌으로 결정) cited", "위헌 결정을 인용"),
}
PRIORITY = ("nonconforming", "limited_unconstitutional", "unconstitutional")
RE_KIND = [("nonconforming", re.compile(r"헌법\s*불합치")),
           ("limited_unconstitutional", re.compile(r"한정\s*위헌")),
           ("unconstitutional", re.compile(r"위헌\s*(?:법률\s*)?(?:결정|판결|으로\s*결정|이라는\s*결정|선언|심판)|위헌법률(?:조항|심판)|위헌으로\s*(?:선고|결정)"))]
RE_CASE = re.compile(r"(?<!\d)(\d{4}|\d{2})\s*헌\s*([가-힣])\s*(\d{1,5})")
RE_DATE = re.compile(r"(\d{4})\s*[.·년]\s*(\d{1,2})\s*[.·월]\s*(\d{1,2})\s*일?\s*\.?\s*(?:자\s*)?(선고|결정)?")
RE_UNTIL = re.compile(r"(\d{4})\s*[.·년]\s*(\d{1,2})\s*[.·월]\s*(\d{1,2})\s*일?\s*\.?\s*(?:까지|이내)")
RE_DEADLINE_WORD = re.compile(r"개선\s*입법|입법|개정|시한|잠정|효력|적용")
WINDOW = 320
LAG_BINS = ((0, "0 or before"), (30, "1-30 days"), (90, "31-90 days"), (180, "91-180 days"), (365, "181-365 days"),
            (730, "1-2 years"), (1825, "2-5 years"), (10 ** 9, "over 5 years"))


def ymd(m) -> str:
    y, mo, d = int(m[1]), int(m[2]), int(m[3])
    return f"{y:04d}{mo:02d}{d:02d}" if 1900 < y < 2100 and 1 <= mo <= 12 and 1 <= d <= 31 else ""


def events_of(text: str, promulgated: str = "") -> list[dict]:
    """The decisions a text cites: [{kind, kinds, cases, decision_date, deadline, deadline_text, snippet}]."""
    spans = sorted((m.start(), m.end(), kind) for kind, rx in RE_KIND for m in rx.finditer(text))
    groups: list[list] = []
    for s, e, kind in spans:                                # matches within one window are one event
        if groups and s - groups[-1][1] <= WINDOW:
            groups[-1][1], groups[-1][2].add(kind), groups[-1][3].append((s, e))
        else:
            groups.append([s, e, {kind}, [(s, e)]])
    out = []
    for s, e, kinds, hits in groups:
        lo, hi = max(0, s - WINDOW), min(len(text), e + WINDOW)
        ctx = text[lo:hi]
        cases = sorted({f"{m[1] if len(m[1]) == 4 else '19' + m[1]}헌{m[2]}{m[3]}" for m in RE_CASE.finditer(ctx)})
        dated = []
        for m in RE_DATE.finditer(ctx):
            d = ymd(m)
            if not d:
                continue
            until = bool(re.match(r"\s*(?:까지|이내)", ctx[m.end():m.end() + 4]))
            dated.append((0 if m[4] else 1, abs((lo + m.start()) - s), d, until))
        decided = sorted(x for x in dated if not x[3])
        decision_date = decided[0][2] if decided else ""
        later = bool(decision_date and promulgated and decision_date > promulgated)
        deadline, deadline_text = "", ""
        for m in RE_UNTIL.finditer(ctx):
            d = ymd(m)
            near = ctx[max(0, m.start() - 80):m.end() + 60]
            if d and RE_DEADLINE_WORD.search(near) and d >= (decision_date or "0") and not later:
                deadline, deadline_text = d, near.strip()
                break
        kind = next(k for k in PRIORITY if k in kinds)
        out.append({"kind": kind, "later_note": later, "kinds": [k for k in PRIORITY if k in kinds], "cases": cases,
                    "decision_date": decision_date, "deadline": deadline, "deadline_text": deadline_text,
                    "snippet": re.sub(r"\s+", " ", ctx).strip()})
    return out


def scan_law(law: dict) -> tuple:
    """Worker: the decision events of every version of one law."""
    rd = Reader()
    events = []
    for v in law["versions"]:
        if not v["rel"]:
            continue
        doc = rd.load(v["rel"])
        body = doc.get("법령") if isinstance(doc, dict) else None
        if not isinstance(body, dict):
            continue
        info = body.get("기본정보") or {}
        promulgated = digits(info.get("공포일자")) or v["promulgated"]
        for source, key in (("제개정이유", "제개정이유"), ("개정문", "개정문")):
            found = events_of(flat(body.get(key)), promulgated)
            for ev in found:
                events.append({**ev, "source": source, "mst": v["mst"], "promulgated": promulgated,
                               "effective": v["effective"], "amendment": v["type"],
                               "number": str(info.get("공포번호") or v["number"])})
    return rd.done({"uid": law["uid"], "title": law["title"], "ministry": law["ministry"], "kind": law["kind"],
                    "events": events, "versions": len(law["versions"])})


def lag_bin(days: int | None) -> str:
    if days is None:
        return "unknown"
    return next(label for top, label in LAG_BINS if days <= top)


def constitutional(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = common.Scope(a.laws)
    board.step("eflawList")
    laws = common.law_versions(cache, board, scope)
    board.step("eflaw bodies", len(laws))
    rows, stats = [], Stats()
    per_law: dict[str, Counter] = defaultdict(Counter)
    for res in common.run_units(cache, board, laws, scan_law, a.workers, "bodies"):
        stats["laws"] += 1
        stats["versions"] += res["versions"]
        merged: dict[tuple, dict] = {}
        for ev in res["events"]:
            key = (ev["number"] or ev["promulgated"], ev["kind"], tuple(ev["cases"]), ev["source"])
            old = merged.get(key)
            if old is None:
                merged[key] = {**ev, "versions_folded": 1}
            else:
                old["versions_folded"] += 1
                if (ev["effective"], ev["mst"]) < (old["effective"], old["mst"]):
                    merged[key] = {**ev, "versions_folded": old["versions_folded"]}
        # the same decision text of one amendment may be in both 제개정이유 and 개정문: keep the reason
        by_amend: dict[tuple, dict] = {}
        for ev in merged.values():
            k = (ev["number"] or ev["promulgated"], ev["kind"], tuple(ev["cases"]))
            if k not in by_amend or ev["source"] == "제개정이유":
                by_amend[k] = ev
        for ev in sorted(by_amend.values(), key=lambda e: (e["promulgated"], e["mst"], e["kind"])):
            lag = None if ev["later_note"] else days_between(ev["decision_date"], ev["promulgated"])
            lag_eff = None if ev["later_note"] else days_between(ev["decision_date"], ev["effective"])
            met = (ev["promulgated"] <= ev["deadline"]) if ev["deadline"] and ev["promulgated"] else None
            row = {"uid": res["uid"], "title": res["title"], "ministry": res["ministry"], "law_kind": res["kind"],
                   "class": "later_note" if ev["later_note"] else ev["kind"], "decision_kind": ev["kind"], "kinds": ev["kinds"], "cases": ev["cases"], "decision_date": ev["decision_date"],
                   "mst": ev["mst"], "amendment": ev["amendment"], "promulgated": ev["promulgated"],
                   "effective": ev["effective"], "year": ev["promulgated"][:4], "source": ev["source"],
                   "lag_days": lag, "lag_to_effective_days": lag_eff, "lag_bin": lag_bin(lag),
                   "deadline": ev["deadline"], "deadline_met": met, "deadline_text": ev["deadline_text"],
                   "versions_folded": ev["versions_folded"], "text": ev["snippet"]}
            rows.append(row)
            if ev["kind"] and not ev["later_note"]:
                per_law[res["uid"]]["events"] += 1
        board.peek(rows, dict(stats))
    stats["events"] = len(rows)
    stats["later_notes"] = len(rows) - sum(1 for r in rows if r["class"] != "later_note")
    rows.sort(key=lambda r: (r["promulgated"], r["uid"], r["mst"], r["class"]))
    real = [r for r in rows if r["class"] != "later_note"]            # a later_note is not a citation by the amendment
    by_year = Counter(r["year"] for r in real if r["year"])
    cases = Counter(c for r in real for c in r["cases"])
    lags = [r["lag_days"] for r in real if r["lag_days"] is not None and r["lag_days"] >= 0]
    lag_dist = Counter(r["lag_bin"] for r in real)
    law_rows = sorted(({"uid": u, "title": next(r["title"] for r in real if r["uid"] == u), "events": c["events"]}
                       for u, c in per_law.items()), key=lambda r: (-r["events"], r["uid"]))
    deadlines = [r for r in real if r["deadline"]]
    stats.update({"events_with_case_number": sum(1 for r in real if r["cases"]),
                  "events_with_decision_date": sum(1 for r in real if r["decision_date"]),
                  "events_with_deadline": len(deadlines), "deadline_met": sum(1 for r in deadlines if r["deadline_met"]),
                  "deadline_missed": sum(1 for r in deadlines if r["deadline_met"] is False),
                  "distinct_cases": len(cases), "laws_citing": len(per_law),
                  "lag_days_median": sorted(lags)[len(lags) // 2] if lags else None,
                  "lag_days_max": max(lags) if lags else None})
    years = [{"year": y, "events": n} for y, n in sorted(by_year.items())]
    order = [label for _, label in LAG_BINS] + ["unknown"]
    res_ = Result("official_constitutional", "Constitutional decisions cited by amendments", "개정이 인용한 헌법재판소 결정", CLASSES)
    res_.step("per_law", "Events per law", "법령별 건수", law_rows, {"laws": len(law_rows)})
    res_.step("per_year", "Events per promulgation year", "공포 연도별 건수", years, {"years": len(years)})
    res_.step("lag", "Lag from decision to promulgation", "결정에서 공포까지의 기간",
              [{"lag_bin": b, "events": lag_dist.get(b, 0)} for b in order])
    res_.step("cases", "Case numbers cited", "인용된 사건번호",
              [{"case": c, "events": n} for c, n in cases.most_common()], {"cases": len(cases)})
    emit(res_, a, dest, cache, rows,
         [C("uid", "Law", "law_id", "법령"), C("title", "Title", "text", "법령명"), C("class", "Decision", "text", "결정 종류"),
          C("cases", "Cases", "text", "사건번호"), C("decision_date", "Decided", "date", "결정일"),
          C("promulgated", "Promulgated", "date", "공포일"), C("lag_days", "Lag (days)", "int", "기간(일)"),
          C("deadline", "Deadline", "date", "시한"), C("deadline_met", "Met", "bool", "시한 준수"),
          C("text", "Text", "text", "인용 문구")],
         dict(sorted(stats.items())),
         ["Reads 제개정이유 and 개정문 of every cached eflaw version (all 170k when the whole cache is there), in a process pool.",
          "A decision is a match of 헌법불합치, 한정위헌 or 위헌결정/위헌으로 결정 and the like; a doubt such as `위헌의 소지` is not.",
          "Matches within 320 characters are one event; case numbers are `YYYY헌X N`; the decision date is the date nearest the match",
          "  that is not later than the promulgation (`선고`/`결정` dates first); a quoted deadline is `date까지` near a word of",
          "  improvement, legislation, revision or application. `lag_days` = promulgation - decision; `deadline_met` = promulgated by it.",
          "Versions of one amendment (same 공포번호) with the same decision text are folded into the earliest; text in both reason and",
          "  amending text counts once. Omnibus amendments repeat their text in every law they change, so counts per law are not counts of decisions:",
          "  `distinct_cases` counts case numbers. A decision dated after the amendment is class `later_note`: law.go.kr adds notes such as",
          "  `[위헌법률조항] ... 위헌결정(1997·5·29)으로 효력상실` to old versions; it is not a citation by the amendment and has no lag."],
         {"date": getattr(a, "date", common.PIN_DATE)},
         chart={"title": "Events per decision kind", "title_ko": "결정 종류별 건수",
                "points": [[k, sum(1 for r in rows if r["class"] == k)] for k in (*PRIORITY, "later_note")]},
         extra={"per_law": law_rows, "per_year": years, "lag_distribution": [{"lag_bin": b, "events": lag_dist.get(b, 0)} for b in order]},
         charts=[bar("per_year", "Events per promulgation year", "공포 연도별 건수", [[y["year"], y["events"]] for y in years], "line"),
                 bar("lag", "Lag from decision to promulgation", "결정에서 공포까지의 기간",
                     [[b, lag_dist.get(b, 0)] for b in order], "bar")],
         scope=scope)
