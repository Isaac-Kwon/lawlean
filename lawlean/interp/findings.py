# SPDX-License-Identifier: Apache-2.0
"""E2: do our review candidates fall on provisions that interpretations are asked about? Each finding of earlier runs
(checks, delegation gaps, unsanctioned duties, term conflicts, sym findings) is joined to the article index (E1). The share
of findings of a class that fall on interpreted provisions, against the share of all articles, is an outside signal
for the precision of that class: a provision people keep asking about is more likely to be unclear."""
from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.platform import view

from . import index, sources
from .graph import RE_UID, Graph, ancestors, article_of
from .job import IJob, jsonl

NAMES = ("defects.jsonl", "rows.jsonl", "findings.jsonl", "candidates.jsonl")
UID_KEYS = ("at", "uid", "uids", "unit", "units", "src", "dst", "a", "b", "norm", "unit_uid", "article")
CLASSES = {
    "on_cited_unit": ("an interpretation cites the unit of the finding, or a unit below or above it",
                      "해석례가 이 단위(또는 그 하위·상위 단위)를 인용함"),
    "on_cited_article": ("an interpretation cites another unit of the same article", "같은 조문의 다른 단위를 해석례가 인용함"),
}


def locate(ref: str, runs: Path | None) -> list[Path]:
    """The result files of a run id, a run directory or a file."""
    p = Path(ref)
    if not p.exists() and runs and (Path(runs) / ref).exists():
        p = Path(runs) / ref
    if p.is_file():
        return [p]
    found = [d / n for d in (p, p / "tool", p / "check") for n in NAMES if (d / n).is_file()]
    if not found:
        raise SystemExit(f"no findings file ({', '.join(NAMES)}) in {ref}")
    return found[:1]


def read_rows(path: Path):
    if path.suffix == ".csv":
        with path.open(encoding="utf-8", newline="") as fh:
            yield from csv.DictReader(fh)
    else:
        yield from jsonl(path)


def uids_of(row: dict) -> list[str]:
    """The unit uids a finding names: the identifier fields first, else any field that holds a uid."""
    keys = [k for k in UID_KEYS if k in row] or [k for k, v in row.items() if isinstance(v, str) and len(v) < 400]
    found: list[str] = []
    for k in keys:
        v = row[k]
        for s in (v if isinstance(v, list) else [v]):
            if isinstance(s, str):
                found += RE_UID.findall(s)
    return [u for u in dict.fromkeys(found) if "." in u]        # a finding on a whole law has no unit to join


def findings(refs: list[str], runs: Path | None) -> list[dict]:
    out = []
    for ref in refs:
        for path in locate(ref, runs):
            run = path.parent.name if path.parent.name not in ("tool", "check") else path.parent.parent.name
            for i, row in enumerate(read_rows(path), 1):
                out.append({"run": run, "file": path.name, "id": str(row.get("id") or f"{run}:{i}"),
                            "code": str(row.get("code") or row.get("class") or row.get("kind") or path.stem),
                            "uids": uids_of(row), "info": str(row.get("info") or row.get("note") or "")[:200]})
    return out


COLS = [view.col("id", "Finding", "text", "후보"), view.col("code", "Code", "text", "검사 코드"), view.col("class", "Class", "text", "분류"),
        view.col("uid", "Provision", "unit_id", "규정"), view.col("count", "Interpretations on the unit", "int", "단위의 해석 건수"),
        view.col("article_count", "Interpretations on the article", "int", "조문의 해석 건수"),
        view.col("contested", "Contested", "bool", "해석이 많음"), view.col("latest", "Latest interpretations", "text", "최근 해석례"),
        view.col("run", "Run", "run_id", "실행")]
COLS_CODE = [view.col("code", "Code", "text", "검사 코드"), view.col("findings", "Findings with a unit", "int", "단위가 있는 후보"),
             view.col("on_cited", "On interpreted provisions", "int", "해석된 규정 위"), view.col("rate", "Share", "percent", "비율"),
             view.col("baseline", "Share of all articles", "percent", "전체 조문 비율"), view.col("lift", "Share / baseline", "number", "비율 ÷ 기준")]


# the stages whose current runs are joined when --findings is not given
DEFAULT_STAGES = ("17_check", "official_aliases", "official_renames", "official_term_conflicts", "official_annex_refs")


def current_runs(runs: Path | None) -> list[str]:
    """Run ids of the current runs of DEFAULT_STAGES (out/current/<stage>.txt beside the runs directory)."""
    if runs is None:
        return []
    cur = Path(runs).parent / "current"
    return [f.read_text(encoding="utf-8").strip() for st in DEFAULT_STAGES
            if (f := cur / f"{st}.txt").is_file() and f.read_text(encoding="utf-8").strip()]


def run(job: IJob) -> None:
    a = job.args
    refs = list(a.findings or []) or current_runs(getattr(a, "runs", None))
    if not refs:
        raise SystemExit("--findings is required: runs or files of review candidates (defects.jsonl, rows.jsonl)")
    threshold = int(a.threshold or index.THRESHOLD)
    fields = index.split_fields(a.fields)
    reuse = index.use_index(a)
    job.snapshot(index.snapshot_targets(job.cache, reuse), required=() if reuse else (sources.MOLEG,))
    graph = Graph(job, sources.old_names(job))
    only = job.selected(graph.laws)
    cites, stats = index.get_cites(job, graph, a, sources.interp_targets(job.cache), fields, only)
    roll = index.rollup(cites)
    arts = index.article_counts(roll)
    items = findings(refs, getattr(a, "runs", None))
    job.step("findings", "Read the findings of the runs", "실행 결과의 후보 읽기",
             {"findings": len(items), "with_unit": sum(1 for f in items if f["uids"]), "runs": len({f["run"] for f in items})})
    by_anc: dict[str, dict[str, dict]] = defaultdict(dict)
    for c in cites:
        for uid in ancestors(c["unit"] or c["law_uid"]):
            by_anc[uid][c["key"]] = c

    def latest(uid: str) -> str:
        top = sorted(by_anc.get(uid, {}).values(), key=lambda c: c["date"], reverse=True)[:3]
        return " | ".join(f"{c['source']}:{c['serial']} {c['date']} {c['title'][:50]}" for c in top)

    rows, per_code = [], defaultdict(Counter)
    laws_seen: set[str] = set()
    for f in items:
        if not f["uids"]:
            continue
        per_code[f["code"]]["findings"] += 1
        best = None
        for uid in f["uids"]:
            laws_seen.add(uid.split(".")[0])
            if only is not None and uid.split(".")[0] not in only:
                continue
            n = len(roll[uid]["keys"]) if uid in roll else 0
            n_art = arts.get(article_of(uid), 0) if "." in uid else 0
            if n or n_art:
                key = (n, n_art)
                if best is None or key > best[0]:
                    best = (key, uid)
        if best is None:
            continue
        (n, n_art), uid = best
        per_code[f["code"]]["on_cited"] += 1
        rows.append({"id": f["id"], "code": f["code"], "class": "on_cited_unit" if n else "on_cited_article", "uid": uid,
                     "count": n, "article_count": n_art, "contested": n_art >= threshold, "latest": latest(article_of(uid)),
                     "run": f["run"], "info": f["info"]})
    rows.sort(key=lambda r: (-r["article_count"], r["id"]))
    articles_all = sum(corpus for law, corpus in graph.articles.items() if law in laws_seen)
    articles_cited = sum(1 for uid, n in arts.items() if uid.split(".")[0] in laws_seen and n)
    baseline = articles_cited / articles_all if articles_all else 0.0
    codes = []
    for code, c in sorted(per_code.items()):
        rate = c["on_cited"] / c["findings"] if c["findings"] else 0.0
        codes.append({"code": code, "findings": c["findings"], "on_cited": c["on_cited"], "rate": round(rate, 4),
                      "baseline": round(baseline, 4), "lift": round(rate / baseline, 2) if baseline else None})
    o_codes = job.table("by_code.jsonl", codes, intermediate=True)
    job.step("join", "Join the findings to the interpretation index", "후보와 해석 색인의 결합",
             {"on_cited": len(rows), "articles_in_laws_of_findings": articles_all, "articles_cited": articles_cited}, [o_codes])
    o_rows = job.table("rows.jsonl", rows)
    by_class = dict(Counter(r["class"] for r in rows))
    job.step("classify", "Class by where the interpretation cites", "해석례가 인용하는 위치로 분류", {"rows": len(rows), **by_class}, [o_rows])
    counts = {"rows": len(rows), "findings": len(items), "findings_with_unit": sum(1 for f in items if f["uids"]), "on_cited": len(rows),
              "baseline_share_of_articles_cited": round(baseline, 4), "cites": len(cites), "class": by_class}
    job.finish("official_interp_findings", "Review candidates on interpreted provisions", "해석례가 있는 규정 위의 검토 후보",
               METHOD.format(threshold=threshold), counts,
               [(o_rows, "Findings on interpreted provisions", "해석례가 있는 규정 위의 후보", COLS, rows),
                (o_codes, "Share per finding code", "검사 코드별 비율", COLS_CODE, codes)],
               meta={"findings": refs, "threshold": threshold},
               chart=("Share of findings on interpreted provisions", "해석된 규정 위의 후보 비율",
                      [(c["code"], round(c["rate"] * 100, 1)) for c in sorted(codes, key=lambda c: -c["rate"])[:20]]))


METHOD = """# Review candidates on interpreted provisions (E2)

Inputs: the result files of earlier runs (`--findings`: a run id, directory or file; `defects.jsonl` of a check run, or the
`rows.jsonl` of an analysis) and the interpretation index of E1 (`--index`, or built from the same snapshot).

1. Every row of the findings is read; its unit uids come from the identifier fields (`at`, `uid`, `unit`, `src`, ...).
2. A finding is joined to the index by its unit: `on_cited_unit` when an interpretation cites that unit or a unit
   above or below it, `on_cited_article` when only another unit of the same article is cited. `contested` marks
   articles with at least {threshold} interpretations.
3. Per finding code: the share of findings that fall on an interpreted provision, against the share of all
   articles of the laws the findings are in. A share well above the baseline means the class of candidates points at
   provisions that people ask about; it is an outside signal for the precision of the class, not a proof.

Caveats: an interpreted provision may be unclear, or only often applied. Rows are review candidates, not errors.
"""
