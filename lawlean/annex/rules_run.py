# SPDX-License-Identifier: Apache-2.0
"""The annex_rules stage: the general rules and remarks of every annex read by `rules.parse_annex`."""
from __future__ import annotations

from collections import Counter
from pathlib import Path

from lawlean.official_net.article_dates import C, Scope, emit
from lawlean.official_net.common import Board, Cache, Result
from lawlean.platform import atomicio

from . import rules
from .build import CALC, TABLES_FILE, TEXT_FILE, locate_input, read_records, unused

RULES_FILE = "annex_rules.jsonl"
CLASSES = {"full": ("every sentence read", "모든 문장을 읽음"),
           "partial": ("some sentences read", "일부 문장을 읽음"),
           "none": ("no sentence read", "읽은 문장 없음"),
           "empty": ("headings only", "제목만 있음")}
TITLES = (("fine", "과태료"), ("surcharge", "과징금"), ("sanction", "처분"), ("fee", "수수료|사용료|점용료|요금"))


def title_class(title: str) -> str:
    import re
    for name, pattern in TITLES:
        if re.search(pattern, title):
            return name
    return "other_calculation" if CALC.search(title) else "other"


def annex_rules(a, cache: Cache, board: Board, dest: Path) -> None:
    unused(dest, RULES_FILE)
    scope = Scope(a.laws)
    source = locate_input(a, TABLES_FILE, a.tables)
    texts = locate_input(a, TEXT_FILE, a.text)
    a.extra_inputs = [Path(source).as_posix(), Path(texts).as_posix()]
    rows: list[dict] = []
    stats: Counter = Counter()
    board.step("annexes")
    wanted = {r["id"] for r in read_records(source) if r.get("general_rules") or r.get("notes")}
    blocks = {r["id"]: r.get("blocks") for r in read_records(texts) if r["id"] in wanted}

    def records():
        for i, r in enumerate(read_records(source)):
            if r["id"] not in wanted or not scope.has(r["law_uid"], r["law_uid"][1:], r["law"]):
                continue
            cls = title_class(r["title"])
            got = rules.parse_annex(r, blocks.get(r["id"]))
            status = rules.status_of(got["segments"])
            for n, rule in enumerate(got["rules"]):
                rule["slot"] = rules.slot_term(rule, n)
                stats[f"rules.{rule['kind']}"] += 1
                stats["rules.with_slot_term"] += rule["slot"] is not None
            count = Counter(s["status"] for s in got["segments"])
            stats[f"annexes.{cls}.{status}"] += 1
            stats["annexes"] += 1
            stats["annexes.with_rules"] += bool(got["rules"])
            for s, n in count.items():
                stats[f"sentences.{cls}.{s}"] += n
                stats[f"sentences.{s}"] += n
            rows.append({"class": status, "id": r["id"], "law": r["law"], "title": r["title"], "title_class": cls,
                         "rules": len(got["rules"]), **{k: count[k] for k in ("full", "partial", "none", "ground")}})
            board.tick(i + 1)
            yield {**{k: r[k] for k in ("id", "law_uid", "law", "level", "mst", "title")}, "title_class": cls,
                   "status": status, **got}

    Path(dest).mkdir(parents=True, exist_ok=True)
    atomicio.write_jsonl(Path(dest) / RULES_FILE, records())
    res = Result("annex_rules", "General rules of the annexes", "별표의 일반기준·비고 규칙", CLASSES, a, scope)
    res.step("parse", "Cut list items and sentences; match whole clauses against fixed patterns",
             "목록 항목과 문장을 나누고 절 전체를 정해진 패턴과 맞춤", [], dict(Counter(r["class"] for r in rows)))
    emit(res, a, dest, cache, rows,
         [C("law", "Law", "text", "법령"), C("title", "Annex", "text", "별표"), C("class", "Class", "text", "분류"),
          C("rules", "Rules", "int", "규칙"), C("full", "Full", "int", "전부 읽음"), C("none", "Unread", "int", "못 읽음")],
         {k: v for k, v in sorted(stats.items()) if v},
         ["A sentence is `full` only when every clause of it matched a pattern; anything left over is in `unparsed`.",
          "A `ground` is a listed item under a full sentence that announces it: quoted text, not interpreted.",
          "No model is called and nothing is inferred from context beyond what the record names (applies_to, limit).",
          "`slot` holds a table rule of the effect language where the record maps directly, else null.",
          "Records are review candidates to check against the source, not legal conclusions."],
         {"inputs": a.extra_inputs}, scope=scope)
