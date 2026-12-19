# SPDX-License-Identifier: Apache-2.0
"""N2: how long delegated legislation takes (wave 17).

lsDelegated lists, per statute article, the decree and rule articles it delegates to (위임구분 시행령, 시행규칙; 위임행정규칙 is a
notice that has no eflaw body). The eflaw bodies give every version of the statute and of the delegate. An *event* is a
statute version whose article has a delegation clause ("대통령령으로 정한다", "…부령으로 정하는") that the previous version did not
have (`added`) or has in another wording (`changed`). For each event and each delegated article:

  added     the first version of the delegate that holds the article; lag = its 시행일 - the statute version's 시행일
            (0 or less: the delegate was ready; none: `open`)
  changed   the first delegate version on or after the event whose article text differs from the one before it; none: `changed_not_followed`

Matching is by article number only: a delegate article that was renumbered is seen as new, one the statute never meant as
the implementation is not seen at all. A changed clause often needs no change of the decree. Rows are review candidates.
"""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llmops import lawgo

from . import common
from .common import (C, Board, Cache, Reader, Result, Stats, article_key, article_text, bar, days_between, emit, is_deleted, live_articles,
                     norm_text, text_hash)

CLASSES = {
    "implemented_in_time": ("the delegated article existed in the delegate by the statute version's 시행일", "시행일까지 하위 규정이 마련됨"),
    "implemented_late": ("the delegate got the article after the statute version's 시행일", "시행일 뒤에 하위 규정이 마련됨"),
    "scheduled": ("the delegate gets the article in a version not yet in force", "하위 규정의 해당 조문이 시행 예정"),
    "open": ("no version of the delegate holds the delegated article", "하위 규정에 해당 조문이 없음"),
    "changed_followed": ("the delegate article changed within a year of the changed clause", "위임 문구 변경 뒤 1년 안에 하위 조문이 바뀜"),
    "changed_not_followed": ("the delegate article did not change within a year of the changed clause", "위임 문구 변경 뒤 1년 안에 하위 조문이 바뀌지 않음"),
    "to_admin_rule": ("delegated to an administrative rule (no body to check)", "행정규칙(고시 등)에 위임: 본문 확인 불가"),
    "delegate_unresolved": ("the delegate's serial is not in eflawList", "위임 대상이 eflawList에 없음"),
    "no_target_article": ("lsDelegated names the delegate but not the article", "위임 대상 조문 번호가 없음"),
}
KINDS = ("시행령", "시행규칙")
FOLLOW_DAYS = 365
RE_DELEG = re.compile(r"(?:대통령령|총리령|[가-힣]{1,10}부령|[가-힣ㆍ]{1,12}령|대법원규칙|[가-힣ㆍ]{2,20}규칙|조례)(?:으로|에서)\s*정")
RE_SENT = re.compile(r"(?<=[.?!])\s+|\n")
LAG_BINS = ((0, "ready (0 or less)"), (30, "1-30 days"), (90, "31-90 days"), (180, "91-180 days"), (365, "181-365 days"),
            (730, "1-2 years"), (10 ** 9, "over 2 years"))


def clause_of(text: str) -> str:
    """The delegation sentences of an article text, normalised and joined ("" when it has none)."""
    out = [norm_text(s) for s in RE_SENT.split(text) if s.strip() and RE_DELEG.search(s)]
    return "|".join(out)


def snippet(text: str) -> str:
    return " ".join(s.strip() for s in RE_SENT.split(text) if s.strip() and RE_DELEG.search(s))[:400]


def circled(label) -> int:
    """1 for ①, 21 for ㉑ ...; 0 when the label is no circled number."""
    c = str(label or "").strip()[:1]
    for lo, hi, base in (("①", "⑳", 1), ("㉑", "㉟", 21), ("㊱", "㊿", 36)):
        if c and lo <= c <= hi:
            return ord(c) - ord(lo) + base
    return 0


def paragraphs(a: dict) -> dict[int, str]:
    """{paragraph number: text}: 0 is the article head with the items directly under it, n the paragraph ①, ②, ..."""
    head = [str(a.get("조문내용") or "")] + [t for ho in common.items(a.get("호")) for _, t in common.parts_of(ho, 2)]
    out = {0: "\n".join(t for t in head if t)}
    for i, h in enumerate(common.items(a.get("항")), 1):
        out[circled(h.get("항번호")) or i] = "\n".join(t for _, t in common.parts_of(h, 2) if t)
    return out


def link_paragraph(position: str) -> int | None:
    m = re.match(r"제\d+조(?:의\d+)*(?:제(\d+)항)?", position or "")
    return int(m[1]) if m and m[1] else None


def scan_statute(item: dict) -> tuple:
    """Worker, pass 1: the delegation-clause events of the wanted articles of one statute."""
    rd = Reader()
    law, wanted = item["law"], set(item["articles"])
    date = common.state()["date"]
    prev: dict[tuple, str] | None = None
    events, initial = [], 0
    for v in law["versions"]:
        if not v["rel"]:
            continue
        doc = rd.load(v["rel"])
        arts = live_articles(doc) if doc else []
        if not arts:
            continue
        cur, text_of = {}, {}
        for a in arts:
            key = article_key(a)
            if key in wanted:
                stub = is_deleted(article_text(a))
                for para, text in paragraphs(a).items():
                    cur[key, para] = "" if stub else clause_of(text)
                    text_of[key, para] = text
        enact = v["type"] in ("제정", "폐지제정")
        for (key, para), clause in cur.items():
            if not clause:
                continue
            before = None if prev is None else prev.get((key, para), "")
            if before == clause:
                continue
            if prev is None and not enact:
                initial += 1
                continue
            events.append({"article": key, "paragraph": para, "kind": "added" if not before else "changed", "mst": v["mst"],
                           "effective": v["effective"], "promulgated": v["promulgated"], "amendment": v["type"],
                           "clause": snippet(text_of[key, para]), "enactment": enact and prev is None})
        prev = {**(prev or {}), **cur}
    return rd.done({"uid": law["uid"], "events": events, "initial_not_enactment": initial})


def scan_delegate(item: dict) -> tuple:
    """Worker, pass 2: the change points of the wanted articles of one delegate: {article: [(effective, hash | None)]}."""
    rd = Reader()
    law, wanted = item["law"], set(item["articles"])
    last: dict[str, str | None] = {}
    points: dict[str, list] = {k: [] for k in wanted}
    for v in law["versions"]:
        if not v["rel"]:
            continue
        doc = rd.load(v["rel"])
        arts = live_articles(doc) if doc else []
        if not arts:
            continue
        cur: dict[str, str | None] = {k: None for k in wanted}
        for a in arts:
            key = article_key(a)
            if key in wanted:
                text = article_text(a)
                cur[key] = None if is_deleted(text) else text_hash(text)
        for key, h in cur.items():
            if key not in last or last[key] != h:
                points[key].append((v["effective"], h))
                last[key] = h
    return rd.done({"uid": law["uid"], "points": points})


def lag_bin(days: int | None) -> str:
    return "unknown" if days is None else next(label for top, label in LAG_BINS if days <= top)


def link_map(cache: Cache, board: Board, scope) -> dict[str, dict[str, list[dict]]]:
    """{statute uid: {article key: [distinct links of a delegate (type, serial, title, target_article, paragraph)]}}."""
    out: dict[str, dict[str, dict]] = {}
    for uid, docs in cache.law_docs("lsDelegated", board):
        if not scope.has(uid):
            continue
        for link in (x for d in docs for x in lawgo.delegated_links(d)):
            if link["type"] in KINDS or link["type"] == "위임행정규칙":
                k = (link["type"], link["serial"], link["target_article"], link["title"], link["position"])
                out.setdefault(uid, {}).setdefault(link["article"], {})[k] = {
                    "type": link["type"], "serial": link["serial"], "title": link["title"],
                    "target_article": link["target_article"], "paragraph": link_paragraph(link["position"])}
    return {u: {a: sorted(d.values(), key=lambda x: (x["type"], x["serial"], x["target_article"], x["paragraph"] or 0)) for a, d in arts.items()}
            for u, arts in out.items()}


def targets_of(links: dict, law: dict, ev: dict) -> list[dict]:
    """The links of the event's article that point at its paragraph (a link without a paragraph fits every paragraph)."""
    return [t for t in links[law["uid"]].get(ev["article"], ()) if t["paragraph"] in (None, ev["paragraph"])]


def delegation_lag(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = common.Scope(a.laws)
    board.step("eflawList")
    laws = common.law_versions(cache, board, common.Scope(None))
    by_uid = {x["uid"]: x for x in laws}
    mst_uid = {v["mst"]: x["uid"] for x in laws for v in x["versions"]}
    board.step("lsDelegated")
    links = link_map(cache, board, scope)
    stats = Stats()
    # pass 1: events of the statutes
    work = [{"law": by_uid[u], "articles": sorted(arts)} for u, arts in sorted(links.items()) if u in by_uid]
    stats["statutes_with_delegations"] = len(work)
    board.step("statute versions", len(work))
    events: list[tuple[dict, dict]] = []                          # (statute info, event)
    for res in common.run_units(cache, board, work, scan_statute, a.workers, "statutes", {"date": a.date}):
        stats["statutes_read"] += 1
        stats["initial_not_enactment"] += res["initial_not_enactment"]
        law = by_uid[res["uid"]]
        for ev in res["events"]:
            events.append((law, ev))
    stats["events"] = len(events)
    # pass 2: the delegates
    need: dict[str, set] = defaultdict(set)
    for law, ev in events:
        for t in targets_of(links, law, ev):
            duid = mst_uid.get(t["serial"])
            if t["type"] in KINDS and duid and t["target_article"]:
                need[duid].add(t["target_article"])
    work2 = [{"law": by_uid[u], "articles": sorted(arts)} for u, arts in sorted(need.items())]
    board.step("delegate versions", len(work2))
    points: dict[str, dict[str, list]] = {}
    for res in common.run_units(cache, board, work2, scan_delegate, a.workers, "delegates", {"date": a.date}):
        points[res["uid"]] = res["points"]
    rows = []
    for law, ev in sorted(events, key=lambda x: (x[0]["uid"], x[1]["effective"], x[1]["article"])):
        if ev["effective"] > a.date:
            stats["events_pending"] += 1
            continue
        found = targets_of(links, law, ev)
        stats["events_without_link"] += not found
        for t in found:
            duid = mst_uid.get(t["serial"])
            dlaw = by_uid.get(duid) if duid else None
            row = {"uid": law["uid"], "title": law["title"], "ministry": law["ministry"], "article": ev["article"], "paragraph": ev["paragraph"],
                   "event": ev["kind"], "enactment": ev["enactment"], "statute_mst": ev["mst"], "statute_effective": ev["effective"],
                   "year": ev["effective"][:4], "amendment": ev["amendment"], "delegate_type": t["type"],
                   "delegate_uid": duid or "", "delegate": t["title"], "delegate_ministry": dlaw["ministry"] if dlaw else "",
                   "delegate_article": t["target_article"], "delegate_effective": "", "lag_days": None, "lag_bin": "",
                   "clause": ev["clause"], "class": ""}
            if t["type"] not in KINDS:
                row["class"] = "to_admin_rule"
            elif not duid:
                row["class"] = "delegate_unresolved"
            elif not t["target_article"]:
                row["class"] = "no_target_article"
            else:
                cps = points.get(duid, {}).get(t["target_article"], [])
                if ev["kind"] == "added":
                    first = next((e for e, h in cps if h), "")
                    if not first:
                        row["class"] = "open"
                    else:
                        lag = days_between(ev["effective"], first)
                        row.update({"delegate_effective": first, "lag_days": lag, "lag_bin": lag_bin(lag)})
                        row["class"] = ("implemented_in_time" if lag <= 0 else "scheduled" if first > a.date else "implemented_late")
                else:
                    base = next((h for e, h in reversed(cps) if e < ev["effective"]), None)
                    hit = next((e for e, h in cps if e >= ev["effective"] and h and h != base), "")
                    lag = days_between(ev["effective"], hit) if hit else None
                    if hit:
                        row.update({"delegate_effective": hit, "lag_days": lag, "lag_bin": lag_bin(lag)})
                    row["class"] = "changed_followed" if hit and lag <= FOLLOW_DAYS else "changed_not_followed"
            rows.append(row)
        board.peek(rows, dict(stats))
    order = {c: i for i, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], r["uid"], r["statute_effective"], r["article"], r["delegate_uid"], r["delegate_article"]))
    added = [r for r in rows if r["event"] == "added" and r["class"] in ("implemented_in_time", "implemented_late", "scheduled", "open")]
    late_or_open = [r for r in added if r["class"] != "implemented_in_time"]
    stats.update({"rows": len(rows), "added_checkable": len(added), "added_not_ready": len(late_or_open),
                  "added_open": sum(r["class"] == "open" for r in added),
                  "share_not_ready_pct": round(100 * len(late_or_open) / len(added), 1) if added else None})
    lags = sorted(r["lag_days"] for r in added if r["lag_days"] is not None and r["lag_days"] > 0)
    stats["lag_days_median_of_late"] = lags[len(lags) // 2] if lags else None
    stats["lag_days_p90_of_late"] = lags[int(len(lags) * 0.9)] if lags else None

    def table(key: str) -> list[dict]:
        groups: dict[str, list] = defaultdict(list)
        for r in added:
            groups[r[key] or "(none)"].append(r)
        out = []
        for k, rs in groups.items():
            late = sorted(r["lag_days"] for r in rs if r["lag_days"] and r["lag_days"] > 0)
            out.append({key: k, "events": len(rs), "ready": sum(r["class"] == "implemented_in_time" for r in rs),
                        "late": sum(r["class"] == "implemented_late" for r in rs), "scheduled": sum(r["class"] == "scheduled" for r in rs),
                        "open": sum(r["class"] == "open" for r in rs),
                        "not_ready_pct": round(100 * sum(r["class"] != "implemented_in_time" for r in rs) / len(rs), 1),
                        "median_lag_late_days": late[len(late) // 2] if late else None})
        return sorted(out, key=lambda r: (-r["events"], str(r[key])))
    per_ministry, per_year, per_delegate_ministry = table("ministry"), sorted(table("year"), key=lambda r: r["year"]), table("delegate_ministry")
    dist = Counter(r["lag_bin"] for r in added if r["lag_bin"])
    order_bins = [b for _, b in LAG_BINS]
    open_rows = [r for r in rows if r["class"] == "open"]
    res_ = Result("official_delegation_lag", "Delegated legislation lag", "위임 입법의 지연", CLASSES)
    res_.step("events", "Delegation-clause events per kind", "위임 문구 사건 수",
              [{"event": k, "rows": sum(1 for r in rows if r["event"] == k)} for k in ("added", "changed")], dict(stats))
    res_.step("per_ministry", "Added delegations per ministry", "부처별 신규 위임", per_ministry)
    res_.step("per_year", "Added delegations per year of the statute version", "법률 버전 시행 연도별 신규 위임", per_year)
    res_.step("lag", "Lag distribution of added delegations", "신규 위임의 지연 분포",
              [{"lag_bin": b, "rows": dist.get(b, 0)} for b in order_bins])
    emit(res_, a, dest, cache, rows,
         [C("uid", "Statute", "law_id", "법령"), C("title", "Title", "text", "법령명"), C("article", "Article", "text", "조문"),
          C("event", "Event", "text", "사건"), C("statute_effective", "Statute effective", "date", "법령 시행일"),
          C("delegate", "Delegate", "text", "위임 대상"), C("delegate_article", "Delegate article", "text", "대상 조문"),
          C("delegate_effective", "Delegate effective", "date", "대상 시행일"), C("lag_days", "Lag (days)", "int", "지연(일)"),
          C("class", "Class", "text", "분류")],
         dict(sorted(stats.items())),
         ["Pass 1 reads every version of each statute that has a 시행령 / 시행규칙 / 위임행정규칙 row in lsDelegated and finds the versions in which an",
          "  article's delegation sentences (a sentence with `…령으로 정`, `…규칙으로 정`) were added or changed; the statute's first version is an event",
          "  only when it is a 제정 (`initial_not_enactment` counts the others). Versions not yet in force are left out (`events_pending`).",
          "Pass 2 reads every version of the delegates and notes where the delegated article appears or changes (by article number).",
          "`added` rows: lag = delegate 시행일 - statute 시행일; `implemented_in_time` is lag 0 or less. `open` = the delegate never held the article.",
          "`changed` rows: followed when the delegate article's text differs from the one before the event, within a year of the event's 시행일.",
          "An event is one paragraph of an article (the article head is paragraph 0); its delegates are the lsDelegated links of the article",
          "  whose position names that paragraph (or no paragraph); `events_without_link` counts events with no such link.",
          "Caveats: matching is by article number (renumbering shows as open/late); lsDelegated is the current state, so links to articles",
          "  that no longer exist are not listed; a delegation that the decree meets in another article is seen as open; 위임행정규칙 cannot be checked.",
          "Tables: per_ministry (of the statute), per_delegate_ministry, per_year (year of the statute version's 시행일), lag_distribution, open_delegations."],
         {"date": a.date},
         chart={"title": "Added delegations by class", "title_ko": "신규 위임의 분류별 건수",
                "points": [[c, sum(1 for r in added if r["class"] == c)] for c in ("implemented_in_time", "implemented_late", "scheduled", "open")]},
         extra={"per_ministry": per_ministry, "per_delegate_ministry": per_delegate_ministry, "per_year": per_year,
                "lag_distribution": [{"lag_bin": b, "rows": dist.get(b, 0)} for b in order_bins],
                "open_delegations": open_rows},
         charts=[bar("lag", "Lag of added delegations", "신규 위임의 지연 분포", [[b, dist.get(b, 0)] for b in order_bins], "bar"),
                 bar("not_ready", "Share not ready at the statute's 시행일 (%)", "시행일에 마련되지 않은 비율(%)",
                     [[r["year"], r["not_ready_pct"]] for r in per_year if r["year"].isdigit() and r["events"] >= 5], "line")],
         scope=scope)
