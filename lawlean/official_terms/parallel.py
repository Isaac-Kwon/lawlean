# SPDX-License-Identifier: Apache-2.0
"""Korean-English parallel articles (C3) and glossary candidates for Lean identifiers.

An elaw body holds articles (`joNo`, `joBrNo`, `joTtl`, `joCts`); the same numbers give the uid of the article in the pin.
Pairs of titles over many laws give a glossary candidate list. It is an input for the naming discussion (N1.2), not a decision.
"""
from __future__ import annotations

import re
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llmops import lawgo
from lawlean.platform import view

from ..official_net.article_dates import Scope
from ..official_net.common import Result
from .common import Board, Cache, MissingData, article_uid, emit, english_latest, norm_term, pinned, slug

C = view.col
CLASSES = {
    "aligned": ("the article uid exists in the pin and both texts are alive (counted; a sample is kept)",
                "조문 uid가 고정본에 있고 양쪽 본문이 살아 있음(건수와 표본)"),
    "english_only": ("the English article has no live Korean article of that number in the pin",
                     "영문 조문에 대응하는 고정본의 살아 있는 조문이 없음"),
    "deleted_mismatch": ("one side is deleted and the other is not", "한쪽만 삭제 조문"),
    "numbering_mismatch": ("the English text names another article number than `joNo`", "영문 본문의 조번호가 joNo와 다름"),
    "length_outlier": ("the length ratio English/Korean is far from the median of all pairs", "한영 길이 비가 중앙값에서 크게 벗어남"),
}
RE_NO = re.compile(r"^\s*Articles?\s+(\d+)(?:\s*-\s*(\d+))?")
RE_DEL = re.compile(r"\bDeleted\b", re.I)
NULL = {"", "null", "None"}


def head(text: str, n: int = 160) -> str:
    return " ".join(str(text).split())[:n]


def parallel(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    laws, _ = pinned(a.units)
    board.step("elaw")
    english = english_latest(cache, board, laws, lambda u: scope.has(u, laws[u]["title"]))
    if not english:
        raise MissingData("no English law of the selection")
    board.step("units")
    ko: dict[str, dict] = {}
    total: Counter = Counter()                # characters of an article with everything below it (paragraphs, items)
    for u in lawgo.jsonl(Path(a.units) / "units.jsonl"):
        if u.get("law_uid") in english:
            total[".".join(u["uid"].split(".")[:2])] += len(u.get("text") or "")
            if u.get("kind") == "article":
                ko[u["uid"]] = u
    board.step("align", len(english))
    pairs: list[dict] = []
    per_law: list[dict] = []
    stats: Counter = Counter()
    for i, (uid, ev) in enumerate(sorted(english.items())):
        n = Counter()
        for jo in ev["jos"]:
            if jo.get("joYn") == "N":                       # a chapter, section or part heading, not an article
                n["headings"] += 1
                continue
            art = article_uid(uid, jo.get("joNo"), jo.get("joBrNo"))
            text, k = str(jo.get("joCts", "")), ko.get(art)
            en_del = bool(RE_DEL.search(text)) and len(text) < 220
            n["english_articles"] += 1
            row = {"uid": art, "law": uid, "title": laws[uid]["title"], "english_no": f"{jo.get('joNo')}-{jo.get('joBrNo')}",
                   "ko_title": (k or {}).get("title", ""), "en_title": str(jo.get("joTtl") or ""),
                   "ko_chars": total[art] if k else 0, "en_chars": len(text),
                   "ko_head": head((k or {}).get("text", "")), "en_head": head(text)}
            m = RE_NO.match(text)
            if k is None:
                row["class"] = "deleted_both" if en_del else "english_only"
            elif bool(k.get("deleted")) and en_del:
                row["class"] = "deleted_both"
            elif bool(k.get("deleted")) != en_del:
                row["class"] = "deleted_mismatch"
            elif m and (int(m.group(1)), int(m.group(2) or 0)) != (lawgo.number(jo.get("joNo")), lawgo.number(jo.get("joBrNo"))):
                row["class"] = "numbering_mismatch"
            else:
                row["class"] = "aligned"
            n[row["class"]] += 1
            pairs.append(row)
        per_law.append({"law": uid, "title": laws[uid]["title"], "english_announced": ev["announced"],
                        "korean_promulgated": str(laws[uid].get("promulgated", "")).replace("-", ""), **n})
        stats.update(n)
        board.tick(i + 1, len(english))
    live = [p for p in pairs if p["class"] == "aligned" and p["ko_chars"] >= 150 and p["en_chars"] > 0]
    med = statistics.median(p["en_chars"] / p["ko_chars"] for p in live) if live else 0
    for p in live:
        r = p["en_chars"] / p["ko_chars"]
        p["ratio"] = round(r, 2)
        if med and not (0.4 * med <= r <= 2.5 * med):
            p["class"] = "length_outlier"
            stats["aligned"] -= 1
            stats["length_outlier"] += 1
    rows = [p for p in pairs if p["class"] not in ("aligned", "deleted_both")]
    order = list(CLASSES)
    rows.sort(key=lambda r: (order.index(r["class"]), r["law"], r["uid"]))
    live_total = stats["english_articles"] - stats["deleted_both"]
    glossary = glossary_of([p for p in pairs if p["class"] in ("aligned", "length_outlier")])
    counts = {**dict(stats), "laws_with_english": len(english), "median_length_ratio": round(med, 3),
              "alignment_rate": round(stats["aligned"] / live_total, 4) if live_total else None,
              "uid_alignment_rate": round((stats["aligned"] + stats["length_outlier"] + stats["numbering_mismatch"]) / live_total, 4)
              if live_total else None, "glossary_candidates": len(glossary)}
    res = Result("official_parallel_articles", "Korean-English parallel articles", "한영 대응 조문", CLASSES)
    res.step("english", "English articles of the newest cached version of each law", "법령별 최신 영문 조문", [],
             {"laws": len(english), "articles": stats["english_articles"]})
    res.step("align", "Articles paired by article uid, with the classes of the pairs", "조문 uid로 짝짓고 분류", rows, counts)
    res.step("glossary", "Title pairs seen in two or more laws", "둘 이상의 법령에서 나온 제목 짝", glossary, {"rows": len(glossary)})
    cols = [C("uid", "Article", "unit_id", "조문"), C("title", "Law", "text", "법령"), C("class", "Class", "text", "분류"),
            C("ko_title", "Korean title", "text", "한글 제목"), C("en_title", "English title", "text", "영문 제목"),
            C("ko_chars", "Korean chars", "int", "한글 글자 수"), C("en_chars", "English chars", "int", "영문 글자 수")]
    emit(res, a, dest, cache, rows, cols, counts,
         ["English side: the newest cached elaw body of each law; articles carry `joNo` and `joBrNo`, the same numbers as the Korean article uid.",
          "Korean side: the article units of the pin. Pairs are made by uid; a pair is `aligned` when both are alive, the English text names the same article number, and the length ratio is near the median.",
          "`pairs.jsonl` holds every pair (heads of both texts, 160 characters); `rows.jsonl` only the classes that need a look; `per_law.jsonl` the counts per law.",
          "`glossary.jsonl`: Korean article titles that two or more laws pair with English titles; `identifier_candidate` is a lower_snake form of the most common English title. "
          "It is an input candidate for Lean naming (N1.2), not a decision.",
          "Caveats: the English text may translate an older Korean promulgation, so numbers can drift (see official-english-lag). Rows are review candidates, not errors."],
         {}, chart={"title": "English articles by alignment class", "title_ko": "분류별 영문 조문 수",
                    "points": [[c, stats[c]] for c in (*CLASSES, "deleted_both", "headings")]},
         extra={"pairs": pairs, "per_law": per_law, "glossary": glossary}, scope=scope,
         sample_rows=[p for p in pairs if p["class"] != "deleted_both"])


def glossary_of(pairs: list[dict]) -> list[dict]:
    by: dict[str, dict] = {}
    for p in pairs:
        ko, en = norm_term(p["ko_title"]), " ".join(p["en_title"].split())
        if ko in NULL or en in NULL or not ko or not en or ko.startswith("삭제") or re.match(r"Articles?\s+\d", en):
            continue
        g = by.setdefault(ko, {"korean": p["ko_title"], "en": Counter(), "laws": defaultdict(set)})
        g["en"][en] += 1
        g["laws"][en].add(p["law"])
    out = []
    for ko, g in by.items():
        n_laws = len(set().union(*g["laws"].values()))
        if n_laws < 2:
            continue
        en, c = g["en"].most_common(1)[0]
        total = sum(g["en"].values())
        out.append({"korean": g["korean"], "english": en, "count": c, "total": total, "share": round(c / total, 3),
                    "laws": len(g["laws"][en]), "alternatives": [e for e, _ in g["en"].most_common(4)[1:]],
                    "identifier_candidate": slug(en), "source": "article_title", "class": "glossary_candidate"})
    out.sort(key=lambda r: (-r["laws"], r["korean"]))
    return out
