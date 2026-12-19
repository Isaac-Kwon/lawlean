# SPDX-License-Identifier: Apache-2.0
"""E8: the audit-office pre-consulting opinions (감사원 사전컨설팅 의견서) against the provisions they cite. An opinion states a
conclusion (the 종합의견) on whether an act is allowed; the provisions it cites are the ones the applicant could not read with
certainty. The conclusion is classed from its last sentences (permitted / not permitted / mixed / unclear) as a candidate
for a person; the unit ids and classes are meant as must-pass cases for a later check of the formalisation."""
from __future__ import annotations

import re
from collections import Counter, defaultdict

from lawlean.platform import view

from . import index, sources
from .graph import Graph
from .job import IJob

FIELDS = "의견서명,개요,요지,판단기준,검토결과,종합의견"
TAIL = 2                         # last sentences of the 종합의견 that are read
RE_SENTENCE = re.compile(r"(?<=[다.요])\s*[.]?\s+|\n+")
# negative conclusions: also "부적정", "적정하지 않", "않아도 될" and the outcome "(기각)" that closes a claim for compensation or payment
NOT_PERMITTED = re.compile(r"할\s*수\s*없|수\s*없다|불가|허용되지\s*(?:아니|않)|부적절|부적정|(?:적정|타당)(?:하|한|함)?\s*(?:지\s*)?(?:아니|않|못)|"
                           r"위반(?:된다|이다|하는)|해당하지\s*(?:아니|않)|어렵다|곤란|않아도\s*(?:될|된다)|\(기각\)|부당")
PERMITTED = re.compile(r"할\s*수\s*있|수\s*있다|가능(?!성)|허용된다|(?<!부)적정(?!하지|치)|(?<!부)타당(?!하지|치)|문제\s*(?:가\s*)?없|무방|해당(?:한다|된다)")
CLASSES = {
    "permitted": ("the closing sentences allow the act", "종합의견의 마지막 문장이 허용함"),
    "not_permitted": ("the closing sentences do not allow the act", "종합의견의 마지막 문장이 허용하지 않음"),
    "mixed": ("the closing sentences contain both", "종합의견의 마지막 문장에 허용과 불허가 함께 있음"),
    "unclear": ("neither pattern is found", "허용·불허의 표현을 찾지 못함"),
    "no_body": ("the opinion has no 종합의견 text, so there is nothing to class", "종합의견 본문이 비어 있어 분류하지 않음"),
}


def tail_of(text: str, n: int = TAIL) -> str:
    parts = [p.strip() for p in RE_SENTENCE.split(str(text or "").strip()) if p and p.strip()]
    return " ".join(parts[-n:])


def classify(text: str) -> str:
    if not str(text or "").strip():
        return "no_body"
    tail = tail_of(text)
    no, yes = bool(NOT_PERMITTED.search(tail)), bool(PERMITTED.search(tail))
    # "수 없다" contains "수 있다"-free text, but "할 수 있다" never contains "수 없"; both only when both are written
    return "mixed" if no and yes else "not_permitted" if no else "permitted" if yes else "unclear"


COLS = [view.col("opinion", "Opinion", "text", "의견서"), view.col("title", "Title", "text", "의견서명"),
        view.col("date", "Date", "date", "회답일자"), view.col("applicant", "Applicant", "text", "신청기관"),
        view.col("class", "Class", "text", "분류"), view.col("units", "Cited provisions", "text", "인용 규정"),
        view.col("laws", "Laws", "text", "법령"), view.col("tail", "Closing sentences", "text", "종합의견 끝부분"),
        view.col("path", "Cache file", "text", "캐시 파일")]
COLS_UNIT = [view.col("uid", "Provision", "unit_id", "규정"), view.col("law_title", "Law", "text", "법령"),
             view.col("opinions", "Opinions", "int", "의견서 수"), view.col("permitted", "Permitted", "int", "허용"),
             view.col("not_permitted", "Not permitted", "int", "불허"), view.col("mixed", "Mixed", "int", "혼재"),
             view.col("unclear", "Unclear", "int", "불명"),
             view.col("no_body", "No body", "int", "본문 없음")]


def run(job: IJob) -> None:
    a = job.args
    fields = index.split_fields(getattr(a, "fields", None) or FIELDS)
    job.snapshot((sources.BAI, "lawList", "eflawList"), required=(sources.BAI,))
    graph = Graph(job, sources.old_names(job))
    only = job.selected(graph.laws)
    cites, stats = index.build(job, graph, (sources.BAI,), fields, only)
    job.step("cites", "Extract the citations of every opinion", "의견서의 인용 추출", {**{k: v for k, v in stats.items() if k != "by_source"}, "cites": len(cites)},
             [job.table(index.CITES, cites, intermediate=True)])
    by_op: dict[str, list[dict]] = defaultdict(list)
    for c in cites:
        by_op[c["key"]].append(c)
    rows, units = [], defaultdict(Counter)
    for rec in sources.read(job, (sources.BAI,)):
        mine = by_op.get(rec.key, [])
        if not mine and only is not None:
            continue
        klass = classify(rec.text("종합의견"))
        uids = sorted({c["unit"] or c["uid"] for c in mine})
        for u in uids:
            units[u]["opinions"] += 1
            units[u][klass] += 1
        rows.append({"opinion": rec.key, "title": rec.title, "date": rec.date, "applicant": rec.body, "class": klass,
                     "units": "; ".join(uids[:8]), "laws": "; ".join(sorted({graph.title(c["law_uid"]) for c in mine if graph.title(c["law_uid"])})[:4]),
                     "tail": tail_of(rec.text("종합의견"))[:300], "path": rec.path})
    rows.sort(key=lambda r: (r["class"], r["date"], r["opinion"]))
    unit_rows = [{"uid": u, "law_title": graph.title(u), "opinions": c["opinions"], **{k: c[k] for k in CLASSES}} for u, c in units.items()]
    unit_rows.sort(key=lambda r: (-r["opinions"], r["uid"]))
    o_units = job.table("by_unit.jsonl", unit_rows, intermediate=True)
    by_class = dict(Counter(r["class"] for r in rows))
    job.step("classify", "Class the conclusion of each opinion", "의견서 결론 분류", {"rows": len(rows), **by_class}, [o_units])
    o_rows = job.table("rows.jsonl", rows)
    job.step("rows", "Opinions with their provisions", "의견서와 인용 규정", {"rows": len(rows), "units_cited": len(unit_rows)}, [o_rows])
    counts = {"rows": len(rows), "opinions": stats["interpretations"], "with_citation": stats["with_citation"], "cites": len(cites),
              "units_cited": len(unit_rows), "class": by_class}
    job.finish("official_interp_bai", "Audit-office pre-consulting opinions against the provisions they cite", "감사원 사전컨설팅 의견과 인용 규정",
               METHOD.format(fields=", ".join(fields), tail=TAIL), counts,
               [(o_rows, "Opinions", "의견서", COLS, rows), (o_units, "Provisions", "규정", COLS_UNIT, unit_rows)],
               meta={"fields": list(fields)},
               chart=("Opinions by conclusion", "결론별 의견서", [(k, by_class.get(k, 0)) for k in CLASSES]))


METHOD = """# Audit-office pre-consulting opinions against the provisions they cite (E8)

Source: the pre-consulting opinions (`baiPvcs`) of the pinned law.go.kr cache.

1. **Citations.** The reference extractor of the graph stage reads these fields of each opinion: {fields}; each citation lands on a
   unit of the pinned corpus as in E1 (a missing or deleted unit is placed on the closest unit above it).
2. **Conclusion.** The last {tail} sentences of the 종합의견 are searched for wording that allows the act ("할 수 있", "가능", "타당",
   "문제 없") and wording that does not ("할 수 없", "불가", "허용되지 않"). Only one kind: `permitted` or `not_permitted`; both:
   `mixed`; neither: `unclear`; an empty 종합의견: `no_body` (not classed, and not counted as unclear). "부적정", "적정하지 않", "가능성" and the outcome "(기각)" are
   read as what they say, not as the "적정"/"가능" inside them.
3. `by_unit.jsonl` counts the opinions and conclusions per cited provision: provisions with a clear conclusion are candidates
   for must-pass cases when the provision is formalised.

Caveats: the classes come from wording alone; an opinion that allows the act under conditions, or answers several questions, is
`mixed` or `unclear` at best. A person reads the opinion before using it as a case. Rows are candidates, not verdicts.
"""
