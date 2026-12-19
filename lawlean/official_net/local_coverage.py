# SPDX-License-Identifier: Apache-2.0
"""Local implementation coverage (LAWGO_ANALYSES A5): for each statute article that delegates to ordinances, how many
local governments have an ordinance that law.go.kr links to it.

Inputs: lsDelegated (which articles delegate: 위임구분 위임자치법규), lnkLsOrdJo (statute article <-> ordinance article,
loaded with the loader of A4), ordinList (ordinance -> `지자체기관명`). The ordinance data is partial (§4 of the plan: most
ordinance histories and part of the bodies are not collected), so every figure is a count in the data in hand and the
run reports how much of the input it covers. "Delegated but no ordinance here" is a review candidate, not a finding.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from pathlib import Path

from lawlean.platform import view

from .article_dates import bar, patch_view
from .common import Board, Cache, MissingData, Result, Scope
from .delegation import covered_laws, delegated, official_class, ordinance_links
from .versions import law_rows

C = view.col
THIN, WIDE = 0.1, 0.5            # share of the governments: below THIN is thin, from WIDE on is wide

CLASSES = {
    "no_linked_government": ("a delegating article that no ordinance of any listed government is linked to",
                             "연결된 자치법규가 어느 지자체에도 없는 위임 조문"),
    "thin": (f"linked in under {THIN:.0%} of the governments", f"지자체의 {THIN:.0%} 미만에서 연결됨"),
    "partial": (f"linked in {THIN:.0%} to under {WIDE:.0%} of the governments", f"지자체의 {THIN:.0%} 이상 {WIDE:.0%} 미만에서 연결됨"),
    "wide": (f"linked in {WIDE:.0%} or more of the governments (the governments without a link are listed)",
             f"지자체의 {WIDE:.0%} 이상에서 연결됨(연결이 없는 지자체를 별도 표로 냄)"),
    "single_government": ("a delegating article whose law is linked to ordinances of one government only (a law of one region); the share of all governments says nothing here",
                          "해당 법령의 연결이 한 지자체에만 있는 위임 조문(한 지역에 적용되는 법령); 전체 지자체 대비 비율은 의미가 없음"),
    "linked_not_listed_as_delegating": ("an article with ordinance links that lsDelegated does not list as delegating",
                                       "위임 목록에는 없으나 자치법규 연결이 있는 조문"),
}


def level(government: str) -> str:
    """광역 (one word, e.g. a metropolitan city or province) or 기초 (two words: province and city/county)."""
    return "basic" if len(government.split()) >= 2 else "upper"


def share(n: int, total: int) -> float:
    return round(n / total, 4) if total else 0.0


def local_coverage(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    scope = Scope(a.laws, pin)
    board.step("ordinList")
    gov_of: dict[str, str] = {}
    kind_of: dict[str, str] = Counter()
    listed_n = 0
    for d in cache.list_docs("ordinList", board=board):
        if d.get("자치법규ID"):
            listed_n += 1
            gov_of["O" + str(d["자치법규ID"])] = str(d.get("지자체기관명") or "")
            kind_of[str(d.get("자치법규종류") or "")] += 1
    governments = sorted({g for g in gov_of.values() if g})
    if not governments:
        raise MissingData(f"no local governments in the cached ordinList answers in {cache.root}")
    board.step("lsDelegated")
    delegating: dict[tuple[str, str], set[str]] = defaultdict(set)
    for x in delegated(cache, board, scope):
        if "인용" not in x["type"] and official_class(x) == "위임자치법규":
            delegating[x["law"], x["article"]].add(x["title"])
    board.step("lnkLsOrdJo")
    links = ordinance_links(cache, board, scope)
    if not links and not scope:
        raise MissingData("no statute-to-ordinance links (lnkLsOrdJo) in the cache")
    by_article: dict[tuple[str, str], dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
    unlisted = set()
    for x in links:
        gov = gov_of.get(x["ordinance"], "")
        if not gov:
            unlisted.add(x["ordinance"])
            gov = "(not in ordinList)"
        by_article[x["law"], x["article"]][gov].add(x["ordinance"])
    board.step("count", len(delegating) + len(by_article))
    title = {u: p.get("title", "") for u, p in pin.items()}
    for x in links:
        title.setdefault(x["law"], x["law_title"])
    total = len(governments)
    law_govs: dict[str, set[str]] = defaultdict(set)     # law -> governments linked anywhere in the law
    for (law_, _), by_gov in by_article.items():
        law_govs[law_] |= {g for g in by_gov if g in set(governments)}
    rows, cells, missing, count = [], [], [], Counter()
    for i, key in enumerate(sorted(set(delegating) | set(by_article))):
        law, art = key
        linked = by_article.get(key, {})
        have = sorted(g for g in linked if g in set(governments))
        n = len(have)
        if key not in delegating:
            cls = "linked_not_listed_as_delegating"
        else:
            cls = ("no_linked_government" if n == 0 else "single_government" if len(law_govs[law]) == 1 and total > 1 else
                   "thin" if n / total < THIN else "partial" if n / total < WIDE else "wide")
        count[cls] += 1
        rows.append({"uid": f"{law}.A{art}", "law_title": title.get(law, ""), "delegating": key in delegating,
                     "governments_linked": n, "governments_total": total, "share": share(n, total),
                     "ordinances_linked": sum(len(v) for v in linked.values()), "law_governments": len(law_govs[law]),
                     "single_government": len(law_govs[law]) == 1, "class": cls})
        for g in have:
            cells.append({"uid": f"{law}.A{art}", "government": g, "ordinances": len(linked[g])})
        if cls == "wide":
            have_set = set(have)
            missing += [{"uid": f"{law}.A{art}", "law_title": title.get(law, ""), "government": g, "level": level(g),
                         "class": "missing_here"} for g in governments if g not in have_set]
        board.tick(i + 1)
        board.peek(rows, dict(count))
    order = {c: k for k, c in enumerate(CLASSES)}
    rows.sort(key=lambda r: (order[r["class"]], -r["governments_linked"], r["uid"]))
    per_gov: dict[str, dict] = {g: {"government": g, "level": level(g), "articles": set(), "ordinances": set()} for g in governments}
    for r in cells:
        per_gov[r["government"]]["articles"].add(r["uid"])
    for key, by_gov in by_article.items():
        for g, oids in by_gov.items():
            if g in per_gov:
                per_gov[g]["ordinances"] |= oids
    delegating_uids = {f"{law}.A{art}" for law, art in delegating}
    gov_rows = sorted(({"government": g["government"], "level": g["level"], "articles_linked": len(g["articles"]),
                        "delegating_articles_linked": len(g["articles"] & delegating_uids),
                        "share_of_delegating_articles": share(len(g["articles"] & delegating_uids), len(delegating_uids)),
                        "ordinances_linked": len(g["ordinances"])} for g in per_gov.values()),
                      key=lambda r: (-r["delegating_articles_linked"], r["government"]))
    linked_ids = {x["ordinance"] for x in links}
    coverage = {"ordinances_listed": listed_n, "governments_listed": total, "ordinance_kinds": dict(kind_of),
                "link_rows": len(links), "linked_ordinances": len(linked_ids),
                "linked_ordinances_not_in_list": len(unlisted),
                "delegating_articles": len(delegating), "laws_with_delegation_answer": len(covered_laws(cache)),
                "laws_in_pin": len(pin), "complete": False}
    extra = {"governments": gov_rows, "matrix": cells, "missing": missing}
    res = Result("official_local_coverage", "Local implementation coverage of delegating statute articles",
                 "조례로 위임한 법령 조문의 지자체별 시행 현황", CLASSES, a, scope)
    res.step("ordinances", "ordinList: ordinance to local government", "자치법규 목록: 자치법규와 지자체", gov_rows[:0],
             {"ordinances_listed": listed_n, "governments": total})
    res.step("delegating", "lsDelegated: articles that delegate to ordinances", "위임 목록: 조례에 위임하는 조문",
             [{"uid": f"{law}.A{art}", "targets": sorted(t)[:5]} for (law, art), t in sorted(delegating.items())],
             {"delegating_articles": len(delegating)})
    res.step("links", "lnkLsOrdJo: article to ordinance links", "연결 목록: 조문과 자치법규", [], {"links": len(links)})
    res.step("count", "Governments linked per article", "조문별 연결된 지자체 수", rows, dict(count))
    res.step("per_government", "Articles linked per government", "지자체별 연결된 조문 수", gov_rows, {"governments": len(gov_rows)})
    res.write(dest, cache, rows,
              [C("uid", "Statute article", "unit_id", "법령 조문"), C("law_title", "Law", "text", "법령명"),
               C("governments_linked", "Governments linked", "int", "연결된 지자체"),
               C("governments_total", "Governments listed", "int", "목록의 지자체"),
               C("share", "Share", "percent", "비율"), C("ordinances_linked", "Ordinances linked", "int", "연결된 자치법규"),
               C("law_governments", "Governments of the law", "int", "법령 전체의 연결 지자체 수"),
               C("single_government", "One government only", "text", "한 지자체만"), C("class", "Class", "text", "분류")],
              {**{f"coverage.{k}": v for k, v in coverage.items() if isinstance(v, (int, float))},
               "delegating_articles": len(delegating), "articles_with_links": len(by_article),
               "articles_with_links_not_delegating": count["linked_not_listed_as_delegating"], "missing_cells": len(missing)},
              ["Delegating articles: lsDelegated entries with 위임구분 위임자치법규 (인용법령 and the other classes left out).",
               "Links: lnkLsOrdJo rows (A4 loader), one per statute article and ordinance; the government of an ordinance is",
               "  `지자체기관명` of ordinList. An ordinance missing from ordinList counts under `(not in ordinList)` and not as a government.",
               f"Class by the share of the listed governments linked: thin < {THIN:.0%} <= partial < {WIDE:.0%} <= wide;",
               "  no_linked_government is a delegating article without any link in the data in hand.",
               "`articles_with_links` counts every article with a link; it exceeds `delegating_articles` by the articles in",
               "  `linked_not_listed_as_delegating` (linked, but not listed as delegating in lsDelegated).",
               "`single_government`: every link of the law goes to one government (data-based; a law with very few links can look so);",
               "  such articles are not classed thin, because the share of all governments does not apply to a law of one region.",
               "governments.jsonl: per government the articles linked; matrix.jsonl: the linked cells (article x government,",
               "  absent cell = no link); missing.jsonl: for wide articles, the governments without a link (review candidates).",
               "**The input is partial.** ordinList, lnkLsOrdJo and lsDelegated cover only what was collected; ordinance",
               "  histories and part of the bodies are not collected (LAWGO_ANALYSES §4). A missing link may be a gap in the data",
               "  or in law.go.kr's linking, so these counts are lower bounds and completeness is not claimed.",
               "The governments are the distinct `지자체기관명` of the list (upper level: one word; basic level: province and city/county)."],
              {"coverage": coverage}, chart=None,
              extra=extra)
    patch_view(dest, {k: len(v) for k, v in extra.items()}, charts=[bar("coverage", "Delegating articles by number of governments linked",
                                 "연결된 지자체 수별 위임 조문", [[k, v] for k, v in sorted(count.items())]),
                             bar("by_government", "Delegating articles linked per government (top 30)", "지자체별 연결된 위임 조문(상위 30)",
                                 [[g["government"], g["delegating_articles_linked"]] for g in gov_rows[:30]])])
