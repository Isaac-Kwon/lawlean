# SPDX-License-Identifier: Apache-2.0
"""Delegations as law.go.kr lists them, against our graph and each other (LAWGO_ANALYSES A2, A3, A4, A6, A10, A12).

lsDelegated: per law and article the instruments it delegates to (위임구분 시행령, 시행규칙, 위임행정규칙, 위임자치법규,
위임규정, 조약) and the laws it cites (인용법령); lnkLsOrdJo: statute article to ordinance article. Our side is the stage 02
graph: `delegation` edges (the words "대통령령으로 정한다" …) and `ref` edges. Rows are review candidates, not errors.
"""
from __future__ import annotations

import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.extract import gosi
from lawlean.llmops import lawgo, lawgo_net
from lawlean.platform import config, view

from .common import Board, Cache, MissingData, Result, Scope
from .versions import law_rows

C = view.col

KNOWN = ("시행령", "시행규칙", "위임행정규칙", "위임자치법규", "위임규정", "조약")
BY_KIND = {"law": "시행령", "admrule": "위임행정규칙", "ordinance": "위임자치법규", "rule": "위임규정", "treaty": "조약"}
JOIN = {"위임규정": "위임행정규칙"}            # the graph words only know "rule": 위임규정 is joined with the notices


def official_class(x: dict) -> str:
    return x["type"] if x["type"] in KNOWN else BY_KIND.get(x["kind"], x["kind"])


def graph_class(to: str) -> str | None:
    """The delegation class of a `delegation` edge's word; None for 정관 (an instrument the API does not link)."""
    if to == "정관":
        return None
    if to == "대통령령":
        return "시행령"
    return {"law": "시행규칙", "ordinance": "위임자치법규", "rule": "위임행정규칙"}[lawgo.delegation_class(to)]


def article_of(unit: str) -> str:
    return lawgo_net.article_of(unit)


class Directory:
    """lawList: serial number (MST) and normalised title -> law uid, and the kind of each law."""

    def __init__(self, cache: Cache, board: Board, pin: dict[str, dict]) -> None:
        board.step("lawList")
        self.by_mst: dict[str, str] = {}
        self.by_title: dict[str, str] = {}
        self.kind: dict[str, str] = {}
        self.title: dict[str, str] = {}
        for d in cache.list_docs("lawList", board=board):
            if not d.get("법령ID"):
                continue
            uid = lawgo_net.law_id(d["법령ID"])
            self.by_mst[str(d.get("법령일련번호", ""))] = uid
            self.by_title[lawgo.norm_title(str(d.get("법령명한글", "")))] = uid
            self.kind[uid] = str(d.get("법령구분명", ""))
            self.title[uid] = str(d.get("법령명한글", ""))
        for uid, p in pin.items():
            self.kind.setdefault(uid, str(p.get("kind", "")))
            self.title.setdefault(uid, str(p.get("title", "")))
            self.by_title.setdefault(lawgo.norm_title(str(p.get("title", ""))), uid)

    def law(self, serial: str, title: str) -> str:
        return self.by_mst.get(str(serial)) or self.by_title.get(lawgo.norm_title(title)) or ""


def delegated(cache: Cache, board: Board, scope: Scope) -> list[dict]:
    """Every distinct link of lsDelegated: lawgo.delegated_links plus the law it is in."""
    out, seen = [], set()
    for uid, docs in cache.law_docs("lsDelegated", board):
        if not scope.ok(uid):
            continue
        for x in (x for d in docs for x in lawgo.delegated_links(d)):
            key = (uid, *sorted(x.items()))
            if key not in seen:
                seen.add(key)
                out.append({**x, "law": uid})
    return out


def covered_laws(cache: Cache) -> set[str]:
    return {m[1] for f in cache.files("lsDelegated", "L*.json") if (m := lawgo_net.RE_FILE.fullmatch(f.name))}


def graph_edges(graph: Path, kinds: tuple[str, ...]):
    for e in lawgo.jsonl(graph / "edges.jsonl"):
        if e.get("kind") in kinds:
            yield e


def sort_rows(rows: list[dict], *keys: str) -> list[dict]:
    return sorted(rows, key=lambda r: tuple(str(r.get(k, "")) for k in keys))


def cut(rows: list[dict], n: int = 500) -> list[dict]:
    return rows[:n]


# ── A2 ───────────────────────────────────────────────────────────────────────────────────────────────

AGREE_CLASSES = {
    "api_only": ("law.go.kr lists a delegation of this class for the article; the graph has none of that class",
                 "법제처 위임 목록에는 있으나 그래프에는 그 유형의 위임이 없음"),
    "graph_only": ("the graph has a delegation of this class for the article; law.go.kr lists none, "
                   "though it answered for the law", "그래프에는 있으나 법제처가 답한 법령인데도 목록에 없는 위임"),
}


def agreement(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    scope = Scope(a.laws, pin)
    board.step("lsDelegated")
    links = delegated(cache, board, scope)
    asked = covered_laws(cache)
    api: dict[tuple, list] = defaultdict(list)
    for x in links:
        if "인용" in x["type"]:
            continue
        cls = official_class(x)
        api[x["law"], x["article"], JOIN.get(cls, cls)].append(x["title"])
    board.step("edges")
    mine: dict[tuple, list] = defaultdict(list)
    for e in graph_edges(a.graph, ("delegation",)):
        cls, law, art = graph_class(e.get("to", "")), e["src"].split(".")[0], article_of(e["src"])
        if cls and art and law in asked and scope.ok(law):
            mine[law, art, cls].append(f"{e.get('to', '')} ({e.get('surface', '')})")
    board.step("join", len(set(api) | set(mine)))
    classes_at: dict[tuple, set] = defaultdict(set)
    for law, art, cls in set(api) | set(mine):
        classes_at[law, art].add(cls)
    stats: dict[str, Counter] = defaultdict(Counter)
    rows = []
    for i, key in enumerate(sorted(set(api) | set(mine))):
        law, art, cls = key
        both = key in api and key in mine
        st = "both" if both else "api_only" if key in api else "graph_only"
        stats[cls][st] += 1
        if both:
            continue
        rows.append({"uid": f"{law}.A{art}", "law": law, "law_title": pin.get(law, {}).get("title", ""),
                     "delegation_class": cls, "class": st,
                     "official": "; ".join(sorted(set(api.get(key, [])))[:5]),
                     "graph": "; ".join(sorted(set(mine.get(key, [])))[:5]),
                     "other_classes_at_article": ", ".join(sorted(classes_at[law, art] - {cls}))})
        board.tick(i + 1)
        board.peek(rows, {k: sum(v[k] for v in stats.values()) for k in ("both", "api_only", "graph_only")})
    table = []
    for cls in sorted(stats):
        s = stats[cls]
        g, o = s["both"] + s["graph_only"], s["both"] + s["api_only"]
        table.append({"delegation_class": cls, "both": s["both"], "api_only": s["api_only"], "graph_only": s["graph_only"],
                      "precision": round(s["both"] / g, 4) if g else None, "recall": round(s["both"] / o, 4) if o else None})
    res = Result("official_delegation_agreement", "Delegation agreement per class", "위임 유형별 일치도", AGREE_CLASSES, a, scope)
    res.step("official", "Delegations of lsDelegated per article and class", "조문·유형별 법제처 위임",
             [{"uid": f"{k[0]}.A{k[1]}", "delegation_class": k[2], "targets": sorted(set(v))[:5]} for k, v in sorted(api.items())],
             {"keys": len(api)})
    res.step("graph", "Delegation edges of the graph per article and class", "조문·유형별 그래프 위임 문구",
             [{"uid": f"{k[0]}.A{k[1]}", "delegation_class": k[2], "words": sorted(set(v))[:5]} for k, v in sorted(mine.items())],
             {"keys": len(mine)})
    res.step("join", "Join and count per class", "조인과 유형별 집계", table)
    res.step("residue", "Articles on one side only", "한쪽에만 있는 조문", rows)
    res.write(dest, cache, rows,
              [C("uid", "Article", "unit_id", "조문"), C("law_title", "Law", "text", "법령명"),
               C("delegation_class", "Delegation class", "text", "위임 유형"), C("official", "law.go.kr", "text", "법제처 목록"),
               C("graph", "Graph", "text", "그래프"), C("other_classes_at_article", "Other classes here", "text", "같은 조문의 다른 유형"),
               C("class", "Class", "text", "분류")],
              {"keys_official": len(api), "keys_graph": len(mine), **{f"{r['delegation_class']}.{k}": r[k] for r in table
                                                                     for k in ("both", "api_only", "graph_only")}},
              ["Key: law, article, class. Official class: 위임구분 of lsDelegated (인용법령 left out; 위임규정 joined with 위임행정규칙).",
               "Graph class: the word of a `delegation` edge (대통령령 = 시행령; 총리령, 부령 and constitutional-body rules = 시행규칙;",
               "  조례 and 교육규칙 = 위임자치법규; 고시 and other rules = 위임행정규칙). 정관 is left out: the API does not link it.",
               "Graph keys count only for laws law.go.kr answered for. Precision = both / (both + graph only);",
               "  recall = both / (both + official only). The rows are the residue; agreeing keys are only counted.",
               "A word of the text may name a class that law.go.kr files under another: see the column of other classes."],
              {}, chart={"title": "Recall per delegation class", "title_ko": "위임 유형별 재현율",
                         "points": [[r["delegation_class"], r["recall"]] for r in table if r["recall"] is not None]},
              extra={"class_agreement": table})


# ── A3 ───────────────────────────────────────────────────────────────────────────────────────────────

NOTICE_CLASSES = {
    "resolved_serial": ("the listed rule is a file of admrule-kr by serial number", "행정규칙일련번호로 admrule-kr 파일에 연결됨"),
    "resolved_name": ("resolved by its title (one rule of that title)", "제명으로 연결됨(같은 제명 하나)"),
    "ambiguous_name": ("several rules of that title in admrule-kr", "같은 제명의 행정규칙이 여럿"),
    "not_in_corpus": ("not in admrule-kr", "admrule-kr에 없음"),
    "text_only": ("the text delegates to a 고시 or 공고 but law.go.kr lists no rule for the article",
                  "본문은 고시·공고에 위임하나 법제처 목록에 그 조문의 행정규칙이 없음"),
}


def admrule_heads(root: Path) -> list[dict]:
    if not root.is_dir():
        raise MissingData(f"no admrule-kr checkout at {root}")
    return [gosi.head_of(p) for p in sorted(root.rglob("본문.md"))]


def notices(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    scope = Scope(a.laws, pin)
    board.step("admrule-kr")
    index = gosi.admrule_index(admrule_heads(a.admrule or config.load().data / "admrule-kr"))
    board.step("admrulList")
    listed: dict[str, str] = {}
    names: dict[str, str] = {}
    if cache.files("admrulList", "all*.json"):
        for d in cache.list_docs("admrulList", board=board):
            state = "current" if d.get("현행연혁구분") == "현행" else "past_version"
            listed[str(d.get("행정규칙일련번호", ""))] = state
            if state == "current":
                names[lawgo.norm_title(str(d.get("행정규칙명", "")))] = state
    board.step("lsDelegated")
    links = [x for x in delegated(cache, board, scope) if x["kind"] == "admrule"]
    asked = covered_laws(cache)
    board.step("resolve", len(links))
    rows, count, with_row = [], Counter(), set()
    for i, x in enumerate(links):
        r = gosi.resolve(x, index)
        with_row.add((x["law"], x["article"]))
        cls = ("resolved_" + r["resolved_by"]) if r["status"] == "decided" else (
            "ambiguous_name" if r["why"] == "several_admin_rules_of_that_name" else "not_in_corpus")
        count[cls] += 1
        known = listed.get(x["serial"]) or names.get(lawgo.norm_title(x["title"]), "") or "not_listed"
        rows.append({"uid": f"{x['law']}.A{x['article']}", "law": x["law"], "law_title": pin.get(x["law"], {}).get("title", ""),
                     "target_title": x["title"], "serial": x["serial"], "target": r.get("dst_law") or "",
                     "target_kind": r.get("target_kind") or "", "in_admrul_list": known, "link": x["link"], "class": cls})
        board.tick(i + 1)
        board.peek(rows, dict(count))
    board.step("text")
    text_only, seen = [], set()
    for e in graph_edges(a.graph, ("delegation",)):
        law, art = e["src"].split(".")[0], article_of(e["src"])
        if (e.get("to") not in ("고시", "공고") and e.get("via") != "delegation_notice") or not art:
            continue
        if law not in asked or not scope.ok(law) or (law, art) in with_row or (law, art) in seen:
            continue
        seen.add((law, art))
        text_only.append({"uid": e["src"], "law": law, "law_title": pin.get(law, {}).get("title", ""), "target_title": "",
                          "serial": "", "target": "", "target_kind": "", "in_admrul_list": "", "link": e.get("surface", ""),
                          "class": "text_only"})
    rows += text_only
    resolved = count["resolved_serial"] + count["resolved_name"]
    res = Result("official_notice_delegation", "Delegations to admin rules (고시) and their resolution",
                 "행정규칙(고시) 위임과 연결 결과", NOTICE_CLASSES, a, scope)
    res.step("official", "Delegation links to admin rules in lsDelegated", "lsDelegated의 행정규칙 위임",
             [{"uid": f"{x['law']}.A{x['article']}", "title": x["title"], "serial": x["serial"]} for x in links],
             {"links": len(links)})
    res.step("resolve", "Resolve against admrule-kr (serial, then title)", "admrule-kr에 연결(일련번호, 제명)", rows[:len(links)])
    res.step("text", "Notice delegations of the text with no official row at the article", "법제처 행에 없는 본문의 고시 위임", text_only)
    res.write(dest, cache, rows,
              [C("uid", "Article", "unit_id", "조문"), C("law_title", "Law", "text", "법령명"),
               C("target_title", "Rule", "text", "행정규칙"), C("serial", "Serial", "text", "일련번호"),
               C("target", "admrule-kr file", "text", "admrule-kr 파일"), C("in_admrul_list", "In admrulList", "text", "목록 상태"),
               C("class", "Class", "text", "분류")],
              {"official_links": len(links), "resolved": resolved,
               "resolution_rate": round(resolved / len(links), 4) if links else None, "text_only_articles": len(text_only),
               **{f"links.{k}": v for k, v in count.items()}},
              ["Rows of lsDelegated with 위임구분 위임행정규칙 (one per article and rule), resolved with the same rule as the",
               "  graph build (lawlean.extract.gosi): serial number against admrule-kr front matter, else a unique title.",
               "in_admrul_list: whether admrulList knows the serial (current or a past version) or the title (current).",
               "not_in_corpus is a rule law.go.kr lists that the pinned admrule-kr does not hold (often a past version).",
               "text_only: a `delegation` edge of the text to 고시 or 공고 in an article where law.go.kr lists no admin rule,",
               "  only for laws it answered for. The wording may restate an older delegation or point at a notice not listed."],
              {}, chart={"title": "Official admin-rule delegations by resolution", "title_ko": "행정규칙 위임의 연결 결과",
                         "points": [[k, v] for k, v in sorted(count.items())]})


# ── A4 ───────────────────────────────────────────────────────────────────────────────────────────────

ORDINANCE_CLASSES = {
    "cites_article": ("the ordinance article cites the linked article of the statute", "조례 조문이 연결된 법령 조문을 인용함"),
    "cites_law_other_article": ("it cites the statute, but other articles", "그 법령을 인용하나 다른 조문임"),
    "names_law_only": ("the ordinance names the statute and cites no article here", "법령은 적었으나 이 조문의 인용은 없음"),
    "short_form_only": ("only 법 or 영 제N조 matches and the ordinance never names the statute",
                        "법·영 제N조만 맞고 조례에 법령 이름이 없음"),
    "no_citation": ("no citation of the statute in the linked article", "연결된 조문에 그 법령의 인용이 없음"),
    "ordinance_not_in_corpus": ("the ordinance is not in ordinance-kr", "ordinance-kr에 없는 자치법규"),
    "article_not_in_ordinance": ("the linked article is not in the ordinance text", "연결된 조문이 조례 본문에 없음"),
    "text_only": ("the ordinance names the statute article; law.go.kr has no link for the pair",
                  "조례가 법령 조문을 인용하나 법제처 연결이 없음"),
}
RE_NO = re.compile(r"제(\d+)조(?:의(\d+))?")
RE_NAMED = re.compile(r"「(?P<name>[^」]{2,80})」\s*(?:제(?P<n>\d+)조(?:의(?P<b>\d+))?)?")
RE_SHORT = re.compile(r"(?<![가-힣])(?:같은\s*)?(?:법|영)\s*제(?P<n>\d+)조(?:의(?P<b>\d+))?")
WHOLE = "전체"


def number_key(n: str, b: str | None) -> str:
    return f"{int(n)}_{int(b)}" if b else str(int(n))


class Citations:
    """What the ordinance articles cite: named {(ordinance, article): {(law, article or "")}}, short-form numbers,
    and the laws each ordinance names anywhere."""

    def __init__(self, titles: dict[str, str]) -> None:
        self.titles = titles
        self.named: dict[tuple, set] = defaultdict(set)
        self.short: dict[tuple, set] = defaultdict(set)
        self.laws: dict[str, set] = defaultdict(set)
        self.articles: dict[str, set] = defaultdict(set)

    def add(self, oid: str, art: str, text: str) -> None:
        self.articles[oid].add(art)
        if "「" in text:
            for m in RE_NAMED.finditer(text):
                law = self.titles.get(lawgo.norm_title(m["name"]))
                if law:
                    self.named[oid, art].add((law, number_key(m["n"], m["b"]) if m["n"] else ""))
                    self.laws[oid].add(law)
        for m in RE_SHORT.finditer(text):
            self.short[oid, art].add(number_key(m["n"], m["b"]))


def read_ordinance_units(path: Path, cites: Citations, wanted: set[str] | None, board: Board) -> None:
    if not path.is_file():
        raise MissingData(f"no units_ordinance.jsonl at {path.parent}")
    with path.open(encoding="utf-8") as fh:
        for n, line in enumerate(fh):
            if n % 100000 == 0:
                board.tick(n)
            u = json.loads(line)
            parts = str(u.get("uid", "")).split(".")
            if len(parts) < 2 or not parts[1].startswith("A") or u.get("deleted"):
                continue
            if wanted is not None and parts[0] not in wanted:
                continue
            cites.add(parts[0], parts[1][1:], u.get("text") or "")


def ordinance_links(cache: Cache, board: Board, scope: Scope) -> list[dict]:
    out, seen = [], set()
    for d in cache.list_docs("lnkLsOrdJo", board=board):
        if not d.get("법령ID") or not d.get("자치법규ID"):
            continue
        law = lawgo_net.law_id(d["법령ID"])
        if not scope.ok(law):
            continue
        m, o = RE_NO.search(str(d.get("법령조번호", ""))), RE_NO.search(str(d.get("자치법규조번호", "")))
        row = {"law": law, "law_title": str(d.get("법령명한글", "")), "article": number_key(m[1], m[2]) if m else "",
               "ordinance": "O" + str(d["자치법규ID"]), "ordinance_title": str(d.get("자치법규명", "")),
               "ordinance_article": number_key(o[1], o[2]) if o else WHOLE, "serial": str(d.get("자치법규일련번호", ""))}
        key = tuple(row.values())
        if row["article"] and key not in seen:
            seen.add(key)
            out.append(row)
    return out


def ordinances(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    scope = Scope(a.laws, pin)
    board.step("lnkLsOrdJo")
    links = ordinance_links(cache, board, scope)
    if not links:
        raise MissingData("no statute-to-ordinance links (lnkLsOrdJo) in the cache")
    titles = {lawgo.norm_title(p["title"]): u for u, p in pin.items()}
    for x in links:
        titles.setdefault(lawgo.norm_title(x["law_title"]), x["law"])
    board.step("units_ordinance")
    cites = Citations(titles)
    read_ordinance_units(a.units / "units_ordinance.jsonl", cites, None, board)
    board.step("compare", len(links))
    rows, count, linked = [], Counter(), set()
    for i, x in enumerate(links):
        oid, art, law, n = x["ordinance"], x["ordinance_article"], x["law"], x["article"]
        linked.add((law, n, oid))
        if oid not in cites.articles:
            cls = "ordinance_not_in_corpus"
            where: list[str] = []
        elif art != WHOLE and art not in cites.articles[oid]:
            cls, where = "article_not_in_ordinance", []
        else:
            where = sorted(cites.articles[oid]) if art == WHOLE else [art]
            named = {c for w in where for c in cites.named.get((oid, w), ())}
            shorts = {s for w in where for s in cites.short.get((oid, w), ())}
            about = {k for u, k in named if u == law}
            if n in about:
                cls = "cites_article"
            elif any(u == law for u, _ in named) and (about - {""}):
                cls = "cites_law_other_article"
            elif n in shorts and law in cites.laws[oid]:
                cls = "cites_article"
            elif n in shorts:
                cls = "short_form_only"
            elif any(u == law for u, _ in named) or law in cites.laws[oid]:
                cls = "names_law_only"
            else:
                cls = "no_citation"
        count[cls] += 1
        rows.append({"uid": f"{law}.A{n}", "law_title": x["law_title"], "ordinance": oid,
                     "ordinance_title": x["ordinance_title"], "ordinance_article": art, "class": cls})
        board.tick(i + 1)
        board.peek(rows, dict(count))
    board.step("text_only")
    extra, seen = [], set()
    for (oid, art), found in sorted(cites.named.items()):
        for law, n in sorted(found):
            if n and scope.ok(law) and (law, n, oid) not in linked and (oid, art, law, n) not in seen:
                seen.add((oid, art, law, n))
                extra.append({"uid": f"{law}.A{n}", "law_title": pin.get(law, {}).get("title", ""), "ordinance": oid,
                              "ordinance_title": "", "ordinance_article": art, "class": "text_only"})
    count["text_only"] = len(extra)
    rows = sort_rows(rows, "class", "uid", "ordinance") + extra
    judged = sum(count[k] for k in ("cites_article", "cites_law_other_article", "names_law_only", "short_form_only", "no_citation"))
    res = Result("official_ordinance_delegation", "Statute articles and the ordinance articles law.go.kr links to them",
                 "법령 조문과 법제처가 연결한 조례 조문", ORDINANCE_CLASSES, a, scope)
    res.step("links", "lnkLsOrdJo: statute article to ordinance article", "법령 조문과 조례 조문의 연결", links, {"links": len(links)})
    res.step("compare", "Look for the citation in the linked ordinance article", "연결된 조례 조문에서 인용 찾기",
             [r for r in rows if r["class"] != "text_only"])
    res.step("text_only", "Citations in ordinance-kr without a law.go.kr link", "법제처 연결이 없는 조례의 인용", extra)
    res.write(dest, cache, rows,
              [C("uid", "Statute article", "unit_id", "법령 조문"), C("law_title", "Law", "text", "법령명"),
               C("ordinance", "Ordinance", "text", "자치법규"), C("ordinance_title", "Ordinance title", "text", "자치법규명"),
               C("ordinance_article", "Ordinance article", "text", "조례 조문"), C("class", "Class", "text", "분류")],
              {"links": len(links), "agreeing_share": round(count["cites_article"] / judged, 4) if judged else None,
               **{f"links.{k}": v for k, v in count.items()}},
              ["Links: lnkLsOrdJo rows (statute article, ordinance article; 전체 = the whole ordinance), one per pair.",
               "Citation: a 「name」 resolved to a pinned law (title match) with 제N조(의M) of the linked statute article;",
               "  `법 제N조` or `영 제N조` counts when the ordinance names the statute anywhere.",
               "text_only: a named citation with an article in an ordinance for which law.go.kr links no article of that law",
               "  to that ordinance. Many ordinances restate a statute without being delegated by it.",
               "The text of an ordinance article is the unit text of units_ordinance.jsonl; deleted units are skipped."],
              {}, chart={"title": "Linked articles by what the ordinance text shows", "title_ko": "조례 본문에서 확인된 정도",
                         "points": [[k, v] for k, v in sorted(count.items())]})


# ── A6 ───────────────────────────────────────────────────────────────────────────────────────────────

CHAIN_CLASSES = {
    "redelegation": ("the act delegates the article to the decree only; the decree article delegates onward",
                     "법률 조문은 시행령에만 위임하고 시행령 조문이 다시 하위에 위임함"),
    "named_by_act": ("the act article also names that class of instrument", "법률 조문이 그 유형도 직접 위임함"),
}
ONWARD = ("시행규칙", "위임행정규칙", "위임자치법규", "위임규정")


def redelegation(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    scope = Scope(a.laws, pin)
    names = Directory(cache, board, pin)
    board.step("lsDelegated")
    every = delegated(cache, board, Scope(None, pin))
    by_article: dict[tuple, list[dict]] = defaultdict(list)
    for x in every:
        if "인용" not in x["type"]:
            by_article[x["law"], x["article"]].append(x)
    board.step("edges")
    graph_at: dict[tuple, set] = defaultdict(set)
    for e in graph_edges(a.graph, ("delegation",)):
        cls = graph_class(e.get("to", ""))
        if cls:
            graph_at[e["src"].split(".")[0], article_of(e["src"])].add(JOIN.get(cls, cls))
    board.step("chains")
    chains, unknown, rows = [], Counter(), []
    acts = [x for x in every if x["type"] == "시행령" and x["kind"] == "law" and scope.ok(x["law"])]
    for i, x in enumerate(acts):
        decree = names.law(x["serial"], x["title"])
        d = x["target_article"]
        if not decree:
            unknown["decree_not_resolved"] += 1
            continue
        if d in ("", "0"):
            unknown["decree_article_unknown"] += 1
            continue
        act_classes = {JOIN.get(official_class(y), official_class(y)) for y in by_article[x["law"], x["article"]]} \
            | graph_at[x["law"], x["article"]]
        for y in by_article.get((decree, d), ()):
            cls = official_class(y)
            if cls not in ONWARD or y["kind"] == "treaty":
                continue
            named = JOIN.get(cls, cls) in act_classes
            row = {"uid": f"{x['law']}.A{x['article']}", "law": x["law"], "law_title": pin.get(x["law"], {}).get("title", ""),
                   "decree": decree, "decree_title": x["title"], "decree_article": d, "onward_class": cls,
                   "onward_title": y["title"], "act_classes": ", ".join(sorted(act_classes)),
                   "class": "named_by_act" if named else "redelegation"}
            chains.append(row)
        board.tick(i + 1, len(acts))
        board.peek(chains, dict(Counter(r["class"] for r in chains)))
    chains = sort_rows(list({(r["uid"], r["decree"], r["decree_article"], r["onward_class"], r["onward_title"]): r
                             for r in chains}.values()), "uid", "decree_article", "onward_title")
    rows = [r for r in chains if r["class"] == "redelegation"]
    res = Result("official_redelegation", "Re-delegation candidates", "재위임 후보", CHAIN_CLASSES, a, scope)
    res.step("chains", "Act article, decree article and the instrument the decree delegates to", "법률 조문, 시행령 조문, 그 아래 위임",
             chains, {"chains": len(chains), **unknown})
    res.step("candidates", "Chains whose act article does not name that class", "법률 조문이 그 유형을 정하지 않은 연결", rows)
    res.write(dest, cache, rows,
              [C("uid", "Act article", "unit_id", "법률 조문"), C("law_title", "Law", "text", "법령명"),
               C("decree_title", "Decree", "text", "시행령"), C("decree_article", "Decree article", "text", "시행령 조문"),
               C("onward_class", "Onward class", "text", "하위 유형"), C("onward_title", "Onward instrument", "text", "하위 규정"),
               C("act_classes", "Named by the act", "text", "법률이 정한 유형"), C("class", "Class", "text", "분류")],
              {"chains": len(chains), "redelegation": len(rows), "named_by_act": len(chains) - len(rows), **unknown},
              ["Chain: lsDelegated of the act gives article -> decree (위임구분 시행령) with the decree article; lsDelegated",
               "  of the decree gives that article's delegations to 시행규칙, 위임행정규칙, 위임자치법규 and 위임규정.",
               "The act names the class when lsDelegated lists it for the same article or the graph has a delegation edge of",
               "  that class there. Only chains with a known decree article are judged; the others are counted.",
               "A candidate is a place to read: the act may delegate the details to the decree on purpose (정해진 범위 안의 재위임)."],
              {})


# ── A10 ──────────────────────────────────────────────────────────────────────────────────────────────

DEPTH_CLASSES = {f"depth_{n}": (f"longest delegation chain below the law has {n} step(s)", f"위임 사슬의 최대 길이 {n}단계")
                 for n in (1, 2, 3)}
DEPTH_CLASSES["depth_4_plus"] = ("longest chain has four or more steps", "위임 사슬의 최대 길이 4단계 이상")


def node_of(x: dict, names: Directory) -> tuple[str, str, str]:
    """(node id, kind label, title) of a delegation target."""
    if x["kind"] == "law":
        uid = names.law(x["serial"], x["title"])
        return (uid or f"law?:{lawgo.norm_title(x['title'])}"), names.kind.get(uid, "법령"), names.title.get(uid) or x["title"]
    key = x["serial"] or lawgo.norm_title(x["title"])
    return f"{x['kind']}:{key}", {"admrule": "행정규칙", "ordinance": "자치법규", "rule": "규정"}.get(x["kind"], x["kind"]), x["title"]


def depth_stats(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    scope = Scope(a.laws, pin)
    names = Directory(cache, board, pin)
    board.step("lsDelegated")
    out: dict[str, dict[str, tuple[str, str]]] = defaultdict(dict)     # node -> child -> (kind label, title)
    label: dict[str, tuple[str, str]] = {}
    for x in delegated(cache, board, Scope(None, pin)):
        if "인용" in x["type"] or x["kind"] == "treaty":
            continue
        child, kind, title = node_of(x, names)
        if child != x["law"]:
            out[x["law"]][child] = (kind, title)
            label[child] = (kind, title)
    board.step("lnkLsOrdJo")
    if cache.files("lnkLsOrdJo", "all*.json"):
        for x in ordinance_links(cache, board, Scope(None, pin)):
            out[x["law"]].setdefault("ordinance:" + x["serial"], ("자치법규", x["ordinance_title"]))
            label["ordinance:" + x["serial"]] = ("자치법규", x["ordinance_title"])
    targets = {c for kids in out.values() for c in kids if c in out}
    roots = sorted(u for u in out if u not in targets and scope.ok(u))
    board.step("depth", len(roots))
    memo: dict[str, tuple[int, list[str]]] = {}
    cycles: Counter = Counter()

    def longest(node: str, path: frozenset) -> tuple[int, list[str]]:
        if node in memo:
            return memo[node]
        best = (0, [])
        for child in sorted(out.get(node, ())):
            if child in path or child == node:
                cycles[node] += 1
                continue
            d, p = longest(child, path | {child})
            if d + 1 > best[0]:
                best = (d + 1, [child, *p])
        memo[node] = best
        return best

    def reach(node: str) -> set[str]:
        seen, stack = set(), [node]
        while stack:
            for child in out.get(stack.pop(), ()):
                if child not in seen:
                    seen.add(child)
                    stack.append(child)
        return seen - {node}

    rows = []
    for i, uid in enumerate(roots):
        depth, path = longest(uid, frozenset({uid}))
        found = reach(uid)
        kinds = Counter(label[c][0] for c in found if c in label)
        rows.append({"law": uid, "law_title": names.title.get(uid) or pin.get(uid, {}).get("title", ""),
                     "law_kind": names.kind.get(uid, ""), "depth": depth, "direct": len(out[uid]), "reach": len(found),
                     "by_level": ", ".join(f"{k}:{n}" for k, n in sorted(kinds.items())),
                     "longest_chain": " > ".join(label[c][1] if c in label else c for c in path),
                     "class": f"depth_{depth}" if depth < 4 else "depth_4_plus"})
        board.tick(i + 1)
        board.peek(rows, dict(Counter(r["class"] for r in rows)))
    dist = Counter(r["depth"] for r in rows)
    fan = sorted(({"law": u, "law_title": names.title.get(u, ""), "law_kind": names.kind.get(u, ""), "direct": len(k)}
                  for u, k in out.items() if scope.ok(u)), key=lambda r: (-r["direct"], r["law"]))
    rows.sort(key=lambda r: (-r["depth"], -r["reach"], r["law"]))
    res = Result("official_delegation_depth", "Delegation chain depth and fan-out", "위임 사슬의 깊이와 팬아웃",
                 DEPTH_CLASSES, a, scope)
    res.step("edges", "Delegation edges: law to the instruments it delegates to", "법령에서 위임받은 규정으로 가는 간선",
             [{"law": u, "targets": len(k)} for u, k in sorted(out.items())], {"delegating_laws": len(out)})
    res.step("depth", "Longest chain and reach per root law", "최상위 법령별 최장 사슬과 도달 수", rows)
    res.step("fanout", "Widest delegators (direct targets)", "직접 위임 대상이 많은 법령", cut(fan))
    res.write(dest, cache, rows,
              [C("law", "Law", "law_id", "법령"), C("law_title", "Name", "text", "법령명"), C("law_kind", "Kind", "text", "종류"),
               C("depth", "Depth", "int", "깊이"), C("direct", "Direct targets", "int", "직접 위임 수"),
               C("reach", "Reached", "int", "도달 수"), C("by_level", "By level", "text", "유형별"),
               C("longest_chain", "Longest chain", "text", "최장 사슬"), C("class", "Class", "text", "분류")],
              {"root_laws": len(rows), "delegating_laws": len(out), "cycles_cut": sum(cycles.values()),
               **{f"depth.{d}": n for d, n in sorted(dist.items())}},
              ["Edges: every non-citation row of lsDelegated (law to the statute, rule, notice or ordinance it delegates to;",
               "  treaties left out) and every ordinance of lnkLsOrdJo. A target law is resolved by serial number, else title.",
               "Roots: laws that delegate and are not delegated to by another law. Depth: edges on the longest chain",
               "  (a chain that returns to a law on its path is cut and counted). Reach: instruments reachable below the root.",
               "Admin rules and ordinances have no lsDelegated answer here, so they end a chain."],
              {}, chart={"title": "Root laws by delegation depth", "title_ko": "최대 위임 깊이별 법령 수",
                         "points": [[f"depth {d}", n] for d, n in sorted(dist.items())]},
              extra={"fanout": cut(fan, 1000)})


# ── A12 ──────────────────────────────────────────────────────────────────────────────────────────────

CITE_CLASSES = {
    "not_cited_in_graph": ("law.go.kr marks a citation of the law in the article; the graph cites it nowhere in the source law",
                           "법제처는 인용으로 표시했으나 그래프에는 그 법령을 인용한 곳이 없음"),
    "cited_elsewhere": ("the graph cites the law from other articles of the source law, not this one",
                        "그래프는 같은 법령의 다른 조문에서만 인용함"),
    "other_target_article": ("the graph cites the law from this article but not the article law.go.kr names",
                             "그래프가 이 조문에서 그 법령은 인용하나 법제처가 든 조문과 다름"),
    "target_not_in_corpus": ("the cited law is not in the pinned corpus", "인용된 법령이 고정 말뭉치에 없음"),
}


def citations(a, cache: Cache, board: Board, dest: Path) -> None:
    pin = law_rows(a.units / "laws.jsonl")
    scope = Scope(a.laws, pin)
    names = Directory(cache, board, pin)
    board.step("lsDelegated")
    marked = [x for x in delegated(cache, board, scope) if x["kind"] == "law" and "인용" in x["type"]]
    board.step("edges")
    here: dict[tuple, set] = defaultdict(set)          # (law, article, cited law) -> cited articles
    anywhere: dict[tuple, set] = defaultdict(set)      # (law, cited law) -> source articles
    for e in graph_edges(a.graph, ("ref",)):
        if not e.get("dst"):
            continue
        law, dst, art = e["src"].split(".")[0], e["dst"].split(".")[0], article_of(e["src"])
        if law != dst and scope.ok(law):
            here[law, art, dst].add(article_of(e["dst"]))
            anywhere[law, dst].add(art)
    board.step("compare", len(marked))
    rows, count, groups = [], Counter(), set()
    for i, x in enumerate(marked):
        cited = names.law(x["serial"], x["title"])
        key = (x["law"], x["article"], cited)
        if not cited:
            count["target_unresolved"] += 1
            continue
        if cited == x["law"]:
            continue
        if key in groups and x["target_article"] in ("", "0"):
            continue
        groups.add(key)
        want = x["target_article"] if x["target_article"] not in ("", "0") else ""
        if cited not in pin:
            cls = "target_not_in_corpus"
        elif key not in here:
            cls = "cited_elsewhere" if (x["law"], cited) in anywhere else "not_cited_in_graph"
        elif want and want not in here[key] and "" not in here[key] and any(here[key]):
            cls = "other_target_article"
        else:
            count["agree"] += 1
            continue
        count[cls] += 1
        rows.append({"uid": f"{x['law']}.A{x['article']}", "law_title": pin.get(x["law"], {}).get("title", ""), "cited": cited,
                     "cited_title": names.title.get(cited) or x["title"], "official_article": want,
                     "graph_articles": ", ".join(sorted(a_ for a_ in here.get(key, ()) if a_)[:8]),
                     "graph_source_articles": ", ".join(sorted(anywhere.get((x["law"], cited), ()))[:8]),
                     "link": x["link"], "class": cls})
        board.tick(i + 1)
        board.peek(rows, dict(count))
    rows = sort_rows(rows, "class", "uid", "cited")
    res = Result("official_citation_marks", "Citations marked in the delegation answers", "위임 답변이 표시한 인용 법령",
                 CITE_CLASSES, a, scope)
    res.step("marked", "Citation rows (인용법령) of lsDelegated", "lsDelegated의 인용법령 행",
             [{"uid": f"{x['law']}.A{x['article']}", "title": x["title"], "target_article": x["target_article"]} for x in marked],
             {"marked": len(marked)})
    res.step("compare", "Compare with the citations of the graph", "그래프의 인용과 비교", rows)
    res.write(dest, cache, rows,
              [C("uid", "Citing article", "unit_id", "인용한 조문"), C("law_title", "Law", "text", "법령명"),
               C("cited_title", "Cited law", "text", "인용된 법령"), C("official_article", "law.go.kr article", "text", "법제처 조문"),
               C("graph_articles", "Graph articles", "text", "그래프 조문"), C("link", "Wording", "text", "인용 문구"),
               C("class", "Class", "text", "분류")],
              {"marked": len(marked), "agree": count["agree"], "target_unresolved": count["target_unresolved"],
               **{f"rows.{k}": v for k, v in count.items() if k not in ("agree", "target_unresolved")}},
              ["Rows of lsDelegated with 위임구분 인용법령 (law to a cited law, per article), the cited law found by serial",
               "  number (lawList), else title. Graph: `ref` edges to another law, by source article and cited law.",
               "Agreement is at article and cited-law level; when law.go.kr names a target article, the graph's cited",
               "  articles must include it (law-level cites without an article count as agreeing).",
               "Citations the graph has and law.go.kr does not mark are not listed: the API marks only some of them.",
               "A cited law absent from lawList (repealed, renamed) is counted as unresolved."],
              {}, chart={"title": "Marked citations by agreement", "title_ko": "표시된 인용의 일치 정도",
                         "points": [[k, v] for k, v in sorted(count.items())]})
