# SPDX-License-Identifier: Apache-2.0
"""Topic statistics from the titles of list-only ministry interpretations (LAWGO_ANALYSES E7).

For two ministries (moef, nts) only the list of interpretations is collected, not the bodies. A list row has the
title (안건명), the case number, the date and the body's name. A pinned keyword table (vocab/list_topics.tsv) assigns
topics to titles; the counts per ministry, topic and year show what these interpretations are about.
"""
from __future__ import annotations

import hashlib
import re
from collections import Counter, defaultdict
from pathlib import Path

from .article_dates import C, Scope, bar, emit
from .common import Board, Cache, MissingData, Result

VOCAB = Path(__file__).resolve().parents[2] / "vocab" / "list_topics.tsv"
RE_LIST = re.compile(r"(.+)CgmExpcList")
CLASSES = {
    "topic": ("a topic with at least one title of the ministry", "해당 부처의 제목이 하나 이상 있는 주제"),
    "unclassified": ("titles of the ministry that match no keyword", "어느 키워드에도 해당하지 않는 제목"),
}


def squash(s: str) -> str:
    return re.sub(r"\s+", "", s or "")


def load_vocab(path: Path = VOCAB) -> tuple[dict[str, list[str]], str]:
    """({topic: keywords}, sha256 of the file)."""
    raw = Path(path).read_bytes()
    topics: dict[str, list[str]] = defaultdict(list)
    for line in raw.decode("utf-8").splitlines():
        if not line.strip() or line.startswith("#") or line.startswith("topic\t"):
            continue
        topic, _, word = line.partition("\t")
        if word.strip():
            topics[topic].append(squash(word))
    return dict(topics), hashlib.sha256(raw).hexdigest()


def topics_of(title: str, vocab: dict[str, list[str]]) -> list[str]:
    t = squash(title)
    return [topic for topic, words in vocab.items() if any(w in t for w in words)]


def list_only(cache: Cache) -> dict[str, str]:
    """{ministry code: list target} of the ministries whose list is cached but whose bodies are not."""
    out = {}
    for d in sorted(cache.root.glob("*CgmExpcList")):
        m = RE_LIST.fullmatch(d.name)
        if m and cache.files(d.name, "all*.json") and not any((cache.root / (m[1] + "CgmExpc")).glob("*.json")):
            out[m[1]] = d.name
    return out


def year_of(day: str) -> str:
    m = re.match(r"(\d{4})", str(day or ""))
    return m[1] if m else "unknown"


def list_topics(a, cache: Cache, board: Board, dest: Path) -> None:
    scope = Scope(a.laws)
    vocab, vocab_sha = load_vocab()
    ministries = list_only(cache)
    if not ministries:
        raise MissingData(f"no list-only ministry interpretations (*CgmExpcList without bodies) in {cache.root}")
    per_topic: dict[str, Counter] = defaultdict(Counter)       # ministry -> topic -> titles
    per_year: dict[tuple[str, str], Counter] = defaultdict(Counter)    # (ministry, topic) -> year -> titles
    totals, stats, multi, unclassified = Counter(), Counter(), Counter(), defaultdict(list)
    seen_serial: set[tuple[str, str]] = set()
    for m, target in ministries.items():
        board.step(target)
        for d in cache.list_docs(target, board=board):
            title = str(d.get("안건명") or "")
            if not title:
                stats["no_title"] += 1
                continue
            key = (m, str(d.get("법령해석일련번호") or d.get("안건번호") or title))
            if key in seen_serial:
                stats["duplicate_rows"] += 1
                continue
            seen_serial.add(key)
            if scope and not any(squash(x) in squash(title) for x in scope.wanted):
                continue
            body = str(d.get("해석기관명") or "")
            year = year_of(d.get("해석일자"))
            totals[m] += 1
            hit = topics_of(title, vocab) or ["(none)"]
            if hit == ["(none)"]:
                if len(unclassified[m]) < 300:
                    unclassified[m].append({"ministry": m, "year": year, "title": title, "case": d.get("안건번호", "")})
            elif len(hit) > 1:
                multi[m] += 1
            for t in hit:
                per_topic[m][t] += 1
                per_year[(m, t)][year] += 1
            stats[f"{m}.body.{body or '(none)'}"] += 1
        board.peek([{"ministry": m, "titles": totals[m], "unclassified": per_topic[m]["(none)"]}], dict(totals))
    rows = []
    for m, counts in sorted(per_topic.items()):
        for t, n in counts.most_common():
            years = sorted(y for y in per_year[(m, t)] if y != "unknown")
            rows.append({"ministry": m, "topic": t if t != "(none)" else "(unclassified)", "titles": n,
                         "share_pct": round(100 * n / max(totals[m], 1), 1),
                         "first_year": years[0] if years else "", "last_year": years[-1] if years else "",
                         "class": "unclassified" if t == "(none)" else "topic"})
    rows.sort(key=lambda r: (r["ministry"], -r["titles"], r["topic"]))
    by_year = [{"ministry": m, "topic": t if t != "(none)" else "(unclassified)", "year": y, "titles": n}
               for (m, t), c in sorted(per_year.items()) for y, n in sorted(c.items())]
    for m in totals:
        stats[f"{m}.titles"] = totals[m]
        stats[f"{m}.titles_with_several_topics"] = multi[m]
        stats[f"{m}.unclassified"] = per_topic[m]["(none)"]
    res = Result("official_list_topics", "Topics of list-only interpretations", "목록만 수집한 해석례의 주제", CLASSES)
    res.step("lists", "Lists of the ministries without bodies", "본문 없이 목록만 있는 부처",
             [{"ministry": m, "target": t, "titles": totals[m]} for m, t in ministries.items()])
    res.step("topics", "Assign topics from the pinned keyword table", "키워드 표로 주제 부여",
             [{"topic": t, "keywords": w} for t, w in vocab.items()], {"topics": len(vocab), "vocab_sha256": vocab_sha})
    res.step("count", "Count titles per ministry and topic", "부처·주제별 제목 수", rows)
    res.step("years", "Count titles per ministry, topic and year", "부처·주제·연도별 제목 수", by_year)
    extra_un = [r for rs in unclassified.values() for r in rs]
    res.step("unclassified", "First 300 titles per ministry without a topic", "주제가 없는 제목(부처별 300건)", extra_un)
    top = [r for r in rows if r["class"] == "topic"]
    emit(res, a, dest, cache, rows,
         [C("ministry", "Ministry", "text", "부처"), C("topic", "Topic", "text", "주제"), C("titles", "Titles", "int", "제목 수"),
          C("share_pct", "Share (%)", "number", "비율(%)"), C("first_year", "First year", "text", "처음 연도"),
          C("last_year", "Last year", "text", "마지막 연도"), C("class", "Class", "text", "분류")],
         dict(sorted(stats.items())),
         ["Reads the cached `*CgmExpcList` lists of the ministries whose bodies (`*CgmExpc`) are not collected.",
          "A title gets every topic whose keyword it contains (whitespace ignored); the table is vocab/list_topics.tsv,",
          f"  pinned by its sha256 ({vocab_sha[:12]}). A title with several topics counts once under each.",
          "Topics are hints from title words, not a classification of the law; the count per ministry is the number of distinct rows.",
          "Only titles are read: the bodies are not collected, so nothing here says what an interpretation decided."],
         {"vocab_sha256": vocab_sha, "vocab": VOCAB.name, "ministries": sorted(ministries)},
         chart={"title": "Largest topics", "title_ko": "제목 수가 많은 주제",
                "points": [[f"{r['ministry']} {r['topic']}", r["titles"]] for r in sorted(top, key=lambda r: -r["titles"])[:20]]},
         extra={"by_year": by_year},
         charts=[{"id": "years", "title": "Titles per year", "title_ko": "연도별 제목 수", "chart": "line",
                  "series": [{"name": m, "points": [[y, n] for y, n in sorted(
                      Counter({y: sum(c[y] for (mm, _), c in per_year.items() if mm == m) for y in
                               {y for (mm, _), c in per_year.items() if mm == m for y in c}}).items())]}
                             for m in sorted(totals)]}],
         scope=scope)
