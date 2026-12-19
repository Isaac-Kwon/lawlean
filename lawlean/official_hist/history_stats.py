# SPDX-License-Identifier: Apache-2.0
"""N7: amendment history statistics from every version of every law (wave 17).

Every cached eflaw version gives the text of every article at its 시행일. From the chain of versions of one law:

  survival      how long a wording lasts (time to the next change of the article's text) and how long an article lasts
                (first appearance to removal or to a 삭제 stub), Kaplan-Meier curves per kind of instrument
  quick fixes   own amendments (일부개정, 전부개정) within 90 days / 1 year of a 제정 or 전부개정, and the articles they touched
  penalties     the largest 벌금 amount and 징역 term of every article per version: raised, lowered, added, removed; and the
                stock of capped articles at every year end
  complexity    PA2's sentence, nesting, 다만 and parenthesis measures (lawlean.survey.complexity) per version and per year end

Only versions in force on the reference date are used (versions not yet in force are counted, not analysed). A law whose first
cached version is not a 제정 has an unknown start: its first wording is left out of the curves (`left_truncated`).
Rows are review candidates, not errors.
"""
from __future__ import annotations

import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.extract import sanction
from lawlean.platform import atomicio, iosafe
from lawlean.survey import complexity as cx

from . import common
from .common import (C, Board, Cache, Reader, Result, Stats, bar, days_between, emit, jsonl_write, live_articles, article_key,
                     parts_of, text_hash, is_deleted, REPEAL, OWN)

CLASSES = {
    "quick_fix_90d": ("an own amendment within 90 days of a 제정 or 전부개정", "제정·전부개정 후 90일 안의 자체 개정"),
    "quick_fix_1y": ("an own amendment 91 days to 1 year after a 제정 or 전부개정", "제정·전부개정 후 91일~1년 사이의 자체 개정"),
    "penalty_raised": ("the largest 벌금 amount or 징역 term of an article went up", "조문의 벌금 최고액·징역 최장 기간이 오름"),
    "penalty_lowered": ("the largest 벌금 amount or 징역 term of an article went down", "조문의 벌금 최고액·징역 최장 기간이 내림"),
    "penalty_added": ("an existing article gained a 벌금 or 징역 amount", "기존 조문에 벌금·징역이 새로 생김"),
    "penalty_removed": ("an article lost its 벌금 or 징역 amount", "조문에서 벌금·징역이 없어짐"),
}
GROUPS = ("법률", "대통령령", "부령", "기타")
BIN = 30                                             # days per survival bin
MAX_BIN = 400                                        # 30 * 400 = 33 years; longer spells are put in the last bin
FINE_EDGES = (1_000_000, 3_000_000, 5_000_000, 10_000_000, 30_000_000, 50_000_000, 100_000_000)
FINE_LABELS = ("under 1m", "1m-3m", "3m-5m", "5m-10m", "10m-30m", "30m-50m", "50m-100m", "100m and over")
PRISON_EDGES = (12, 36, 60, 120)
PRISON_LABELS = ("up to 1y", "1-3y", "3-5y", "5-10y", "over 10y")
FIRST_YEAR = 1970
RE_SPLIT = re.compile(r"(?<=[.?!])\s+")


def group_of(kind: str) -> str:
    if kind in ("법률", "대통령령"):
        return kind
    return "부령" if kind.endswith("부령") or kind == "총리령" else "기타"


def bucket(value: float, edges: tuple) -> int:
    return next((i for i, e in enumerate(edges) if value < e), len(edges))


def penalties_of(text: str) -> tuple[int, int]:
    """(largest 벌금 amount in won, longest 징역 term in months) of an article text."""
    fine = term = 0
    for s in cx.sentences(" ".join(text.split())) or [text]:
        if "벌금" in s:
            fine = max([fine, *(x["won"] for x in sanction.amounts_of(s) if x["kind"] == "won" and x.get("bound") in (None, "이하", "이상"))])
        if "징역" in s:
            term = max([term, *(x["months"] for x in sanction.amounts_of(s) if x["kind"] == "term" and x.get("sort") == "징역")])
    return fine, term


def measure(arts: list[dict]) -> tuple[dict, dict]:
    """({article key: (hash, deleted, fine, term)}, complexity totals) of the live articles of one version."""
    state, acc = {}, cx.new_acc()
    deleted = branch = 0
    for a in arts:
        key = article_key(a)
        text = common.article_text(a)
        gone = is_deleted(text)
        fine, term = (0, 0) if gone else penalties_of(text)
        state[key] = (text_hash(text), gone, fine, term)
        deleted += gone
        branch += "_" in key
        for depth, t in parts_of(a):
            acc["n_units"] += 1
            cx.fold(acc, {"uid": "x." + ".".join(["a"] * depth), "text": t})
    acc["articles"], acc["deleted"], acc["branch"] = len(arts), deleted, branch
    return state, acc


def day_no(d: str) -> int:
    t = common.to_date(d)
    return t.toordinal() if t else 0


def scan_law(law: dict) -> tuple:
    """Worker: everything N7 needs from the versions of one law."""
    rd = Reader()
    date = common.state()["date"]
    group = group_of(law["kind"])
    versions = [v for v in law["versions"] if v["effective"] and v["effective"] <= date and v["rel"]]
    pending = sum(1 for v in law["versions"] if v["effective"] > date)
    spells: Counter = Counter()                       # (kind, bin, event) -> n
    quick, changes, per_version = [], [], []
    stock: Counter = Counter()                        # (year, "fine"|"prison", bucket) -> n
    cx_year: dict[int, dict] = {}
    left_truncated = 0
    prev: dict | None = None
    open_wording: dict[str, int] = {}                 # key -> day number the wording started
    open_article: dict[str, int] = {}
    first_seen: dict[str, str] = {}
    states: list[tuple[dict, dict, dict]] = []        # (version, state, complexity) per version, kept for year ends
    end_day = day_no(date)
    repealed = bool(law["versions"]) and law["versions"][-1]["type"] in REPEAL and law["versions"][-1]["effective"] <= date
    if repealed:
        end_day = day_no(law["versions"][-1]["effective"])

    def close(table: dict, key: str, day: int, event: int, kind: str) -> None:
        start = table.pop(key)
        spells[(kind, min((day - start) // BIN, MAX_BIN), event)] += 1

    base = {"uid": law["uid"], "title": law["title"], "ministry": law["ministry"], "law_kind": law["kind"]}
    for i, v in enumerate(versions):
        doc = rd.load(v["rel"])
        arts = live_articles(doc) if doc else []
        if not arts:
            continue
        state, acc = measure(arts)
        day = day_no(v["effective"])
        enact = v["type"] in ("제정", "폐지제정")
        if prev is None:
            if not enact:
                left_truncated += 1
            for key, cur in state.items():
                if cur[1]:
                    continue
                if enact:
                    open_wording[key], open_article[key] = day, day
                else:                                     # start unknown: tracked, but not a spell with a true start
                    open_wording[key] = open_article[key] = -day - 1
                first_seen[key] = v["effective"]
        else:
            for key in list(open_wording):
                cur = state.get(key)
                if cur is None or cur[1]:
                    start = open_wording[key]
                    if start >= 0:
                        close(open_wording, key, day, 1, "wording")
                    else:
                        open_wording.pop(key)
                    start = open_article[key]
                    if start >= 0:
                        close(open_article, key, day, 1, "article")
                    else:
                        open_article.pop(key)
                elif cur[0] != prev[key][0]:
                    start = open_wording[key]
                    if start >= 0:
                        close(open_wording, key, day, 1, "wording")
                    open_wording[key] = day
            for key, cur in state.items():
                if key not in prev and not cur[1]:
                    open_wording[key], open_article[key] = day, day
                    first_seen[key] = v["effective"]
                elif key in prev and prev[key][1] and not cur[1]:       # a deleted number is filled again
                    open_wording[key], open_article[key] = day, day
                if key in prev:
                    for idx, field, label in ((2, "fine_won", "fine"), (3, "prison_months", "prison")):
                        old, new = prev[key][idx], cur[idx]
                        if old == new:
                            continue
                        cls = ("penalty_added" if not old else "penalty_removed" if not new
                               else "penalty_raised" if new > old else "penalty_lowered")
                        changes.append({**base, "class": cls, "article": key, "field": field, "old": old, "new": new,
                                        "ratio": round(new / old, 3) if old and new else None, "mst": v["mst"],
                                        "effective": v["effective"], "promulgated": v["promulgated"], "amendment": v["type"],
                                        "year": v["effective"][:4]})
        prev = state
        per_version.append({**base, "mst": v["mst"], "effective": v["effective"], "amendment": v["type"],
                            "articles": acc["articles"], "deleted_shells": acc["deleted"], "branch_articles": acc["branch"],
                            "units": acc["n_units"], "chars": acc["n_chars"], "sentences": acc["n_sentences"],
                            "mean_sentence_len": round(acc["sum_len"] / acc["n_sentences"], 2) if acc["n_sentences"] else 0,
                            "max_sentence_len": acc["max_sentence_len"], "max_depth": acc["max_depth"],
                            "dampi": acc["dampi"], "igyeongu": acc["igyeongu"], "danseo": acc["danseo"],
                            "max_paren_depth": acc["paren_depth"], "quotes": acc["quotes"]})
        states.append((v, state, acc))
    for key in list(open_wording):                    # still standing at the end: censored
        if open_wording[key] >= 0:
            close(open_wording, key, end_day, 0, "wording")
    for key in list(open_article):
        if open_article[key] >= 0:
            close(open_article, key, end_day, 0, "article")
    # quick fixes: own amendments soon after a 제정 or 전부개정
    for i, v in enumerate(versions):
        if v["type"] not in ("제정", "전부개정") or not v["effective"]:
            continue
        day = day_no(v["effective"])
        observable = day + 365 <= day_no(date)
        fixes = [w for w in versions[i + 1:] if w["type"] in OWN and 0 < day_no(w["effective"]) - day <= 365]
        row = {**base, "baseline_mst": v["mst"], "baseline": v["effective"], "baseline_type": v["type"],
               "year": v["effective"][:4], "observable": observable, "fixes_1y": len(fixes),
               "first_fix": fixes[0]["effective"] if fixes else "",
               "days_to_first_fix": day_no(fixes[0]["effective"]) - day if fixes else None, "articles_touched": None,
               "articles_baseline": None, "class": ""}
        if fixes:
            st0 = next((s for vv, s, _ in states if vv["mst"] == v["mst"]), None)
            st1 = next((s for vv, s, _ in states if vv["mst"] == fixes[-1]["mst"]), None)
            if st0 is not None and st1 is not None:
                row["articles_baseline"] = len(st0)
                row["articles_touched"] = sum(1 for k in set(st0) | set(st1)
                                              if (st0.get(k) or (None,))[0] != (st1.get(k) or (None,))[0])
            row["class"] = "quick_fix_90d" if row["days_to_first_fix"] <= 90 else "quick_fix_1y"
        quick.append(row)
    # state at every year end: penalty stock and complexity
    for i, (v, state, acc) in enumerate(states):
        nxt = states[i + 1][0]["effective"] if i + 1 < len(states) else (law["versions"][-1]["effective"] if repealed else "99991231")
        if v["type"] in REPEAL:
            continue
        y0, y1 = max(int(v["effective"][:4]), FIRST_YEAR), min(int(nxt[:4]), int(date[:4]))
        for y in range(y0, y1 + 1):
            end = f"{y}1231"
            if not (v["effective"] <= end < nxt) or end > date:
                continue
            cx_year[y] = acc
            for fine, term in ((s[2], s[3]) for s in state.values()):
                if fine:
                    stock[(y, "fine", bucket(fine, FINE_EDGES))] += 1
                if term:
                    stock[(y, "prison", bucket(term, PRISON_EDGES))] += 1
    year_cx = {y: {k: acc.get(k, 0) for k in ("articles", "n_units", "n_chars", "n_sentences", "sum_len", "max_sentence_len",
                                             "max_depth", "dampi", "igyeongu", "danseo", "paren_depth", "quotes", "deleted",
                                             "branch")} for y, acc in cx_year.items()}
    return rd.done({"uid": law["uid"], "group": group, "versions": len(law["versions"]), "analysed": len(versions),
                    "pending": pending, "missing": law["missing"], "left_truncated": left_truncated, "repealed": repealed,
                    "spells": dict(spells), "quick": quick, "changes": changes, "per_version": per_version,
                    "stock": dict(stock), "year_cx": year_cx})


def km(counts: Counter) -> list[dict]:
    """Kaplan-Meier points from {(bin, event): n} (bins of BIN days; a censored spell stays at risk through its bin)."""
    total = sum(counts.values())
    at_risk, s, out = total, 1.0, []
    for b in range(MAX_BIN + 1):
        d, c = counts.get((b, 1), 0), counts.get((b, 0), 0)
        if at_risk <= 0:
            break
        if d:
            s *= 1 - d / at_risk
        out.append({"days": (b + 1) * BIN, "at_risk": at_risk, "events": d, "censored": c, "survival": round(s, 5)})
        at_risk -= d + c
    return out


def at_years(curve: list[dict], years=(1, 2, 3, 5, 10, 20)) -> dict:
    out = {}
    for y in years:
        pts = [p for p in curve if p["days"] <= y * 365.25 + BIN]
        out[f"{y}y"] = pts[-1]["survival"] if pts else None
    med = next((p["days"] for p in curve if p["survival"] <= 0.5), None)
    out["median_days"] = med
    return out


def history_stats(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = common.Scope(a.laws)
    board.step("eflawList")
    laws = common.law_versions(cache, board, scope)
    board.step("eflaw bodies", len(laws))
    spells: dict[str, Counter] = defaultdict(Counter)           # f"{kind}|{group}" -> {(bin, event): n}
    quick, changes = [], []
    stock: Counter = Counter()
    ycx: dict[tuple, Counter] = defaultdict(Counter)
    stats = Stats()
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    pv_path, n_pv = dest / "complexity_per_version.jsonl", 0
    iosafe.check_output_name(pv_path)
    with atomicio.open_text(pv_path) as pv:
        for res in common.run_units(cache, board, laws, scan_law, a.workers, "bodies", {"date": a.date}):
            stats["laws"] += 1
            stats["versions"] += res["versions"]
            stats["versions_analysed"] += res["analysed"]
            stats["versions_pending"] += res["pending"]
            stats["versions_without_body"] += res["missing"]
            stats["laws_left_truncated"] += bool(res["left_truncated"])
            stats["laws_repealed"] += bool(res["repealed"])
            for (kind, b, ev), n in res["spells"].items():
                spells[f"{kind}|{res['group']}"][(b, ev)] += n
                spells[f"{kind}|all"][(b, ev)] += n
            quick += res["quick"]
            changes += res["changes"]
            for k, n in res["stock"].items():
                stock[tuple(k)] += n
            for y, m in res["year_cx"].items():
                for g in (res["group"], "all"):
                    ycx[(y, g)].update(m)
                    ycx[(y, g)]["laws"] += 1
            for r in res["per_version"]:
                pv.write(json.dumps(r, ensure_ascii=False) + "\n")
                n_pv += 1
            board.peek(changes, dict(stats))
    stats["complexity_versions"] = n_pv
    # curves
    curves = []
    for key in sorted(spells):
        kind, group = key.split("|")
        pts = km(spells[key])
        n = sum(spells[key].values())
        curves.append({"kind": kind, "group": group, "spells": n, "events": sum(c for (b, e), c in spells[key].items() if e),
                       **at_years(pts)})
    curve_points = [{"kind": k.split("|")[0], "group": k.split("|")[1], **p} for k in sorted(spells) for p in km(spells[k])
                    if (p["days"] // BIN) % 12 == 0]
    # quick fixes per year
    qy: dict[str, Counter] = defaultdict(Counter)
    for r in quick:
        c = qy[r["year"]]
        if r["observable"]:
            c["baselines"] += 1
            c["fix_90d"] += r["class"] == "quick_fix_90d"
            c["fix_1y"] += bool(r["class"])
        else:
            c["not_observable"] += 1
    quick_years = [{"year": y, "baselines": c["baselines"], "fix_90d": c["fix_90d"], "fix_1y": c["fix_1y"],
                    "share_1y": round(c["fix_1y"] / c["baselines"], 4) if c["baselines"] else None,
                    "not_observable": c["not_observable"]} for y, c in sorted(qy.items())]
    by_type: dict[str, Counter] = defaultdict(Counter)
    for r in quick:
        if r["observable"]:
            by_type[f"{r['baseline_type']}|{r['law_kind']}"]["baselines"] += 1
            by_type[f"{r['baseline_type']}|{r['law_kind']}"]["fixed_1y"] += bool(r["class"])
    quick_kinds = [{"baseline_type": k.split("|")[0], "law_kind": k.split("|")[1], **c,
                    "share_1y": round(c["fixed_1y"] / c["baselines"], 4)} for k, c in sorted(by_type.items()) if c["baselines"]]
    # penalties per year
    py: dict[str, Counter] = defaultdict(Counter)
    for r in changes:
        py[r["year"]][f"{r['field']}.{r['class']}"] += 1
    pen_years = [{"year": y, **dict(sorted(c.items()))} for y, c in sorted(py.items())]
    pen_stock = []
    for y in sorted({k[0] for k in stock}):
        pen_stock.append({"year": y,
                          **{f"fine.{FINE_LABELS[i]}": stock.get((y, "fine", i), 0) for i in range(len(FINE_LABELS))},
                          **{f"prison.{PRISON_LABELS[i]}": stock.get((y, "prison", i), 0) for i in range(len(PRISON_LABELS))}})
    # complexity per year end
    cx_years = []
    for (y, g), c in sorted(ycx.items()):
        ns = c["n_sentences"]
        cx_years.append({"year": y, "group": g, "laws": c["laws"], "articles": c["articles"],
                         "mean_sentence_len": round(c["sum_len"] / ns, 2) if ns else None,
                         "mean_law_max_sentence_len": round(c["max_sentence_len"] / c["laws"], 1),
                         "mean_law_max_depth": round(c["max_depth"] / c["laws"], 2),
                         "dampi_per_100_articles": round(100 * c["dampi"] / c["articles"], 2) if c["articles"] else None,
                         "quotes_per_sentence": round(c["quotes"] / ns, 4) if ns else None,
                         "mean_law_max_paren_depth": round(c["paren_depth"] / c["laws"], 2),
                         "branch_share": round(c["branch"] / c["articles"], 4) if c["articles"] else None})
    rows = [*[x for x in quick if x["class"]], *changes]
    return _finish(a, cache, dest, rows, curves, curve_points, quick_years, quick_kinds, pen_years, pen_stock, cx_years,
                   stats, n_pv, scope)


def _finish(a, cache, dest, rows, curves, curve_points, quick_years, quick_kinds, pen_years, pen_stock, cx_years, stats,
            n_pv, scope) -> None:
    order = {c: i for i, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], r["uid"], r.get("effective") or r.get("baseline"), r.get("article", "")))
    stats["quick_fix_baselines"] = len(quick_years) and sum(r["baselines"] for r in quick_years)
    for c in CLASSES:
        stats[f"rows.{c}"] = sum(1 for r in rows if r["class"] == c)
    res = Result("official_history_stats", "Amendment history statistics", "개정 이력 통계", CLASSES)
    res.step("survival", "Survival of wordings and articles (Kaplan-Meier)", "조문 문구와 조문의 생존 곡선", curves)
    res.step("quick_fixes", "Own amendments within a year of 제정 or 전부개정, per year", "제정·전부개정 후 1년 내 자체 개정, 연도별", quick_years)
    res.step("penalty_changes", "Changes of the largest 벌금 amount and 징역 term, per year", "벌금·징역 상한 변경, 연도별", pen_years)
    res.step("penalty_stock", "Capped articles at year end by size of the cap", "연말 기준 상한이 있는 조문 수", pen_stock)
    res.step("complexity", "PA2 measures of the text in force at year end", "연말 시행 중인 본문의 PA2 지표", cx_years)
    km_all = [p for p in curve_points if p["group"] == "all"]
    emit(res, a, dest, cache, rows,
         [C("uid", "Law", "law_id", "법령"), C("title", "Title", "text", "법령명"), C("class", "Class", "text", "분류"),
          C("article", "Article", "text", "조문"), C("field", "Field", "text", "항목"), C("old", "Old", "int", "이전"),
          C("new", "New", "int", "이후"), C("effective", "Effective", "date", "시행일"), C("baseline", "Baseline", "date", "기준 버전"),
          C("days_to_first_fix", "Days to first fix", "int", "첫 개정까지(일)"), C("fixes_1y", "Fixes in 1y", "int", "1년 내 개정 수")],
         dict(sorted(stats.items())),
         ["Reads every cached eflaw version in force on the reference date (versions not yet in force are only counted), per law in a process pool.",
          "Article identity is its number (제N조, 제N조의M); a renumbered article counts as removed and new. A text is compared without spaces",
          "  and without amendment notes (`<개정 2014.12.30>`, `[본조신설 ...]`); a 삭제 stub ends an article.",
          "Survival: a wording spell runs from the version that brought the text to the version that changed or removed it; an article spell",
          "  from its first appearance to removal. Spells still standing at the end are censored at the reference date (or at the repeal).",
          "  Kaplan-Meier in bins of 30 days, per kind of instrument (법률, 대통령령, 부령 incl. 총리령, other). A law whose first cached version",
          "  is not a 제정 has an unknown start; its first spells are left out (`laws_left_truncated`).",
          "Quick fixes: for every version of kind 제정 or 전부개정, own amendments (일부개정, 전부개정) within 365 days; the class is 90 days or 1 year;",
          "  baselines less than a year before the reference date are not observable and are left out of the shares. 타법개정 is not a fix.",
          "Penalties: the largest `이하` 벌금 amount (lawlean.extract.money) in a sentence that has 벌금 and the longest 징역 term of a sentence",
          "  that has 징역, per article. A change between consecutive versions is a row; amounts are not converted for inflation.",
          "Complexity: lawlean.survey.complexity (sentence length, nesting depth, 다만, parentheses, 「」) over the article head, paragraphs, items",
          "  and sub-items of each version; complexity_per_version.jsonl has one row per version, the yearly table the state at year end.",
          "Rows are the quick-fix baselines and the penalty changes; the other tables are steps and outputs."],
         {"date": a.date},
         chart={"title": "Rows per class", "title_ko": "분류별 행 수",
                "points": [[c, stats[f"rows.{c}"]] for c in CLASSES]},
         extra={"survival": curves, "survival_points": curve_points, "quick_fixes_by_year": quick_years,
                "quick_fixes_by_kind": quick_kinds, "penalty_changes_by_year": pen_years, "penalty_stock": pen_stock,
                "complexity_by_year": cx_years},
         charts=[bar("survival_all", "Survival of article wordings (all instruments)", "조문 문구의 생존율(전체)",
                     [[round(p["days"] / 365.25, 2), p["survival"]] for p in km_all if p["kind"] == "wording"], "line"),
                 bar("quick_fix_share", "Share amended within a year of 제정 or 전부개정", "제정·전부개정 후 1년 내 개정된 비율",
                     [[r["year"], r["share_1y"]] for r in quick_years if r["share_1y"] is not None], "line"),
                 bar("penalty_changes", "Penalty cap changes per year", "벌금·징역 상한 변경 건수",
                     [[r["year"], sum(v for k, v in r.items() if k != "year")] for r in pen_years], "bar"),
                 bar("sentence_len", "Mean sentence length of the text in force at year end", "연말 시행 본문의 평균 문장 길이",
                     [[r["year"], r["mean_sentence_len"]] for r in cx_years if r["group"] == "all"], "line")],
         scope=scope, streamed={"complexity_per_version": n_pv})
