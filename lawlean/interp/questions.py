# SPDX-License-Identifier: Apache-2.0
"""E3: do interpretations already answer the open questions of a review sheet? The open questions of `pipa/REVIEW.md` (the
points where the IR author asked a legal reviewer) are set against the interpretations that cite the same provision, ranked by
how close the cited unit is and how much of the question's wording the interpretation shares. The sheet is read as it is
(read-only); the rows are candidates for the reviewer to read, not answers."""
from __future__ import annotations

import re
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.platform import view

from . import index, sources
from .graph import Graph, ancestors, article_of
from .job import IJob

RE_HEADER = re.compile(r"^###\s+제(\d+)조(?:의(\d+))?")
RE_QUESTION = re.compile(r"^-\s+\*\*open question\*\*\s+\(`([^`]+)`\):\s*(.*)$")
RE_SEG = re.compile(r"^[APIS]\d+(?:_\d+)?$")
RE_WORD = re.compile(r"[가-힣]{2,}")
DEFAULT_TOP = 5
CLASSES = {
    "unit": ("an interpretation cites the unit of the question, or a unit below or above it", "해석례가 질문의 단위(또는 상·하위 단위)를 인용함"),
    "article": ("an interpretation cites another unit of the same article", "같은 조문의 다른 단위를 해석례가 인용함"),
    "none": ("no interpretation cites the article", "그 조문을 인용한 해석례가 없음"),
}


def sheet_law(text: str) -> str:
    """The law named by the heading of the sheet: `# 개인정보 보호법 — review sheet`."""
    m = re.match(r"#\s+(.+?)\s+[—-]", text.lstrip())
    return m.group(1).strip() if m else ""


def unit_of(qid: str, article: str) -> str:
    """A15.P3.use -> A15.P3 (the part of the element id that is a unit); an id that is a word -> the article of the heading."""
    segs = qid.split(".")
    if not RE_SEG.match(segs[0]) or not segs[0].startswith("A"):
        return article
    keep = []
    for x in segs:
        if not RE_SEG.match(x):
            break
        keep.append(x)
    return ".".join(keep)


def parse(text: str) -> list[dict]:
    """The open questions: {id, unit (A15.P1.I4 or the article of the heading), article (A15), question}."""
    out, article = [], ""
    for line in text.splitlines():
        h = RE_HEADER.match(line)
        if h:
            article = f"A{h.group(1)}" + (f"_{h.group(2)}" if h.group(2) else "")
            continue
        q = RE_QUESTION.match(line.strip())
        if q and article:
            qid = q.group(1)
            out.append({"id": qid, "unit": unit_of(qid, article), "article": article, "question": q.group(2).strip()})
    return out


def bigrams(text: str) -> set[str]:
    out = set()
    for w in RE_WORD.findall(text or ""):
        out.update(w[i:i + 2] for i in range(len(w) - 1))
    return out


def overlap(q: set[str], other: set[str]) -> float:
    return round(len(q & other) / len(q), 3) if q else 0.0


def excerpt(text: str, n: int = 240) -> str:
    return " ".join(str(text or "").split())[:n]


COLS = [view.col("id", "Question", "text", "질문"), view.col("uid", "Provision", "unit_id", "규정"), view.col("class", "Class", "text", "분류"),
        view.col("rank", "Rank", "int", "순위"), view.col("interpretation", "Interpretation", "text", "해석례"),
        view.col("body", "Body", "text", "해석기관"), view.col("date", "Date", "date", "해석일자"), view.col("title", "Title", "text", "안건명"),
        view.col("overlap", "Shared wording", "number", "공통 표현"), view.col("cited", "Cited unit", "unit_id", "인용 단위"),
        view.col("question", "Question text", "text", "질문 내용"), view.col("asked", "Asked", "text", "질의요지"),
        view.col("answer", "Answer", "text", "회답"), view.col("path", "Cache file", "text", "캐시 파일")]
COLS_Q = [view.col("id", "Question", "text", "질문"), view.col("uid", "Provision", "unit_id", "규정"), view.col("class", "Class", "text", "분류"),
          view.col("unit_interpretations", "Interpretations on the unit", "int", "단위 해석 건수"),
          view.col("article_interpretations", "Interpretations on the article", "int", "조문 해석 건수")]


def run(job: IJob) -> None:
    from lawlean.platform import config
    a = job.args
    fields = index.split_fields(getattr(a, "fields", None))
    top = int(getattr(a, "top", None) or DEFAULT_TOP)
    sheet = Path(getattr(a, "questions", None) or config.repo_root() / "pipa" / "REVIEW.md")
    if not sheet.is_file():
        raise SystemExit(f"no review sheet: {sheet}")
    text = sheet.read_text(encoding="utf-8")
    questions = parse(text)
    job.step("questions", "Read the open questions of the review sheet", "검토 시트의 열린 질문 읽기",
             {"questions": len(questions), "sheet": sheet.name})
    reuse = index.use_index(a)
    job.snapshot(index.snapshot_targets(job.cache, reuse), required=() if reuse else (sources.MOLEG,))
    graph = Graph(job, sources.old_names(job))
    name = sheet_law(text)
    law = graph.lookup(name) if name else None
    law = None if law is None else law if law in graph.laws else graph.law_by_id.get(law)
    if law is None:
        raise SystemExit(f"the law of the sheet ({name or 'no heading'}) is not in the graph run")
    only = job.selected(graph.laws) or {law}
    cites, stats = index.get_cites(job, graph, a, sources.interp_targets(job.cache), fields, only | {law})
    by_article: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for c in cites:
        if c["law_uid"] == law:
            by_article[article_of(c["unit"] or c["uid"])][c["key"]].append(c)
    rows, summary, texts = [], [], {}
    for q in questions:
        uid = f"{law}.{q['unit']}"
        near = {u for u in ancestors(uid)} - {law}
        qb = bigrams(q["question"])
        cands = []
        for key, cs in by_article.get(f"{law}.{q['article']}", {}).items():
            hit = [c for c in cs if (c["unit"] or c["uid"]) in near or (c["unit"] or c["uid"]).startswith(uid + ".")]
            c0 = (hit or cs)[0]
            rec = texts.get(c0["path"]) or texts.setdefault(c0["path"], sources.load(job.cache, c0["path"]))
            ob = bigrams(" ".join(filter(None, (c0["title"], rec.text("질의요지") if rec else ""))))
            cands.append((bool(hit), overlap(qb, ob), c0, rec))
        cands.sort(key=lambda t: (-t[0], -t[1], t[2]["date"] or "", t[2]["key"]))
        n_unit = sum(1 for h, *_ in cands if h)
        klass = "unit" if n_unit else "article" if cands else "none"
        summary.append({"id": q["id"], "uid": uid, "class": klass, "unit_interpretations": n_unit, "article_interpretations": len(cands)})
        if not cands:
            rows.append({"id": q["id"], "uid": uid, "class": klass, "rank": 0, "question": q["question"], "interpretation": "", "body": "",
                         "date": "", "title": "", "overlap": 0.0, "cited": "", "asked": "", "answer": "", "path": ""})
        for rank, (hit, ov, c0, rec) in enumerate(cands[:top], 1):
            rows.append({"id": q["id"], "uid": uid, "class": "unit" if hit else "article", "rank": rank, "question": q["question"],
                         "interpretation": f"{c0['source']}:{c0['serial']}", "body": c0["body"], "date": c0["date"], "title": c0["title"],
                         "overlap": ov, "cited": c0["unit"] or c0["uid"], "asked": excerpt(rec.text("질의요지") if rec else ""),
                         "answer": excerpt(rec.text("회답") if rec else ""), "path": c0["path"]})
    o_q = job.table("questions.jsonl", summary, intermediate=True)
    by_class = dict(Counter(s["class"] for s in summary))
    job.step("match", "Match each question to the interpretations of its provision", "질문과 해당 규정의 해석례 대조",
             {"questions": len(summary), "cites": len(cites), **by_class}, [o_q])
    o_rows = job.table("rows.jsonl", rows)
    job.step("rank", "Rank the interpretations per question", "질문별 해석례 순위", {"rows": len(rows), "top": top}, [o_rows])
    counts = {"questions": len(questions), "rows": len(rows), "cites": len(cites), "class": by_class,
              "questions_with_interpretation": sum(1 for s in summary if s["class"] != "none"), "interpretations": stats.get("interpretations", 0)}
    job.finish("official_interp_questions", "Interpretations for the open questions of the review sheet", "검토 시트의 열린 질문과 해석례",
               METHOD.format(top=top, sheet=sheet.name), counts,
               [(o_rows, "Question x candidate interpretations", "질문 x 해석례 후보", COLS, rows),
                (o_q, "Questions", "질문", COLS_Q, summary)],
               meta={"sheet": sheet.name, "top": top, "fields": list(fields)},
               chart=("Interpretations on the article of each question", "질문이 놓인 조문의 해석 건수",
                      [(s["id"], s["article_interpretations"]) for s in sorted(summary, key=lambda s: -s["article_interpretations"])[:20]
                       if s["article_interpretations"]]))


METHOD = """# Interpretations for the open questions of the review sheet (E3)

Inputs: `{sheet}` (read only; the bullets "open question" under each article heading) and the citations of the interpretations (E1,
`--index` or built from the same snapshot).

1. **Questions.** Each open question has an element id (`A15.P1.I4`); an id that is not a unit (a defined word) takes the article
   of its heading. The law is the one named in the heading of the sheet.
2. **Candidates.** Interpretations that cite the unit of the question, a unit above or below it (class `unit`), or another unit of
   the same article (class `article`). A question with no such interpretation gets one row of class `none`.
3. **Rank.** Candidates are ordered by unit match first, then by the share of the question's wording (two-syllable pieces of
   Korean words) found in the title and the question of the interpretation. The best {top} per question are kept, with the
   question and the answer of each (first 240 characters) and the cache file.

Caveats: shared wording is a crude signal; the reviewer reads the interpretation. An interpretation on the same provision may
answer a different question. Rows are review candidates, not answers.
"""
