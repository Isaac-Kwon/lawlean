#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Score the norms of an existing sym run against the annotation store (docs/contracts/readings.md). No model is called.

  python scripts/annot_irscore.py --sym DIR [--drafts] [--store RUN] [--table FILE] [--workers N] [--out-dir DIR]

DIR is a sym run directory with answers.jsonl; RUN an annot_import run directory or records.jsonl (newest run by default).
Decided rows of the reading table are used as they are; --drafts is needed for the draft rows (without it their
clauses are not compared). Clauses on the review list are not compared until decided. Writes clauses.tsv (one row per labelled clause with its
join and codes), confusion.tsv, disagreements.tsv, rerun.tsv (units with a reason), summary.json and summary.md. Without
--out-dir a run is made under out/runs with a manifest (inputs by sha256, corpus pin, code commit, command). Results are
review candidates: the labels are single-model, neither side counts as the truth. On a terminal a dashboard is drawn
(q stops); --plain prints status lines.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.annot import irscore, irscore_view, readings, readings_review, store   # noqa: E402
from lawlean.platform import atomicio                              # noqa: E402
from lawlean.quality import runio                                  # noqa: E402
from lawlean.quality.stagerun import stage_run                     # noqa: E402

STAGE = "annot_irscore"
OUTPUTS = ("clauses.tsv", "confusion.tsv", "disagreements.tsv", "rerun.tsv", "summary.json", "summary.md")


def found(ws: Path, value: str, name: str) -> Path:
    for p in (Path(value), ws / "out" / "runs" / value):
        if p.exists():
            return p.resolve()
    raise SystemExit(f"{name} not found: {value}")


def tsv(path: Path, cols: list[str], rows: list[dict]) -> None:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter="\t", lineterminator="\n")
    w.writerow(cols)
    w.writerows([[str(r.get(c, "")).replace("\t", " ").replace("\n", " ") for c in cols] for r in rows])
    atomicio.write_text(path, buf.getvalue())


CLAUSE_COLS = ["uid", "start", "end", "article", "span_text", "reading", "labels", "tier", "group", "second_differs",
               "depends_on", "join", "join_reason", "slot", "status", "ir", "polarity", "bearer", "number", "td6", "codes", "detail"]


def score_into(out: Path, a, repo: Path, records: Path, answers: dict, table, view) -> tuple[dict, list[Path]]:
    view.say(f"{len(answers):,} answered articles")
    articles, files = irscore.read_articles(repo, set(answers), a.workers, lambda d, t: view.step("parse corpus", d, t))
    view.say("read the store")
    recs = list(store.read_records(records))
    view.say(f"{len(recs):,} records")
    res = irscore.score(recs, table, answers, articles, irscore.load_actors(a.actors),
                        lambda d, t: view.step("score clauses", d, t))
    summary = irscore.summarise(res)
    cl = res["clauses"]
    tsv(out / "clauses.tsv", CLAUSE_COLS, cl)
    tsv(out / "confusion.tsv", ["reading", "ir", "independent", "copied", "table"], irscore.confusion(cl))
    tsv(out / "disagreements.tsv", CLAUSE_COLS, [r for r in cl if r["codes"]])
    tsv(out / "rerun.tsv", ["uid", "article", "codes", "independent", "depends_on", "reason"], irscore.rerun(cl))
    atomicio.write_text(out / "summary.json", json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    atomicio.write_text(out / "summary.md", irscore.summary_md(summary))
    return summary, files


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--sym", required=True, help="sym run directory with answers.jsonl")
    ap.add_argument("--store", help="annotation store: an annot_import run directory or a records.jsonl file")
    ap.add_argument("--table", type=Path, default=readings.TABLE, help="reading table (default vocab/readings.tsv)")
    ap.add_argument("--drafts", action="store_true", help="also use the draft rows of the reading table (decided rows need no flag)")
    ap.add_argument("--actors", type=Path, default=ROOT / "vocab" / "actors.tsv", help="actor table for the bearer comparison")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="corpus parsing processes (1 = in this process)")
    ap.add_argument("--out-dir", type=Path, help="write the files here instead of a new run (no manifest)")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    a = ap.parse_args(argv)
    ws = runio.workspace().resolve()
    try:
        table = readings.load(a.table, drafts=a.drafts)
    except readings.TableError as e:
        print(e, file=sys.stderr)
        return 1
    if a.store:
        records = found(ws, a.store, "annotation store")
    else:
        records = store.latest_run(ws)
        if records is None:
            raise SystemExit("no annot_import run found; give --store")
    if records.is_dir():
        records = records / store.RECORDS
    sym = found(ws, a.sym, "sym run")
    repo = ws / "data" / "legalize-kr"
    answers = irscore.load_answers(sym)
    with irscore_view.View("IR scored against labels", a.plain) as view:
        if a.out_dir:
            a.out_dir.mkdir(parents=True, exist_ok=True)
            summary, _ = score_into(a.out_dir, a, repo, records, answers, table, view)
            where = a.out_dir
        else:
            pins = runio.pins(ws / "data", ("legalize-kr",))
            view.say("hash inputs")
            files = irscore.corpus.law_files(repo, {k.split(".", 1)[0] for k in answers})
            inputs = [records, sym / "answers.jsonl", a.table.resolve(), a.actors.resolve(), *files]
            if readings_review.LIST.is_file():
                inputs.append(readings_review.LIST)
            params = {"command": "scripts/annot_irscore.py " + " ".join(sys.argv[1:] if argv is None else argv),
                      "sym": sym.name, "store": records.parent.name, "drafts": a.drafts}
            with stage_run(ws, STAGE, params, inputs, pins) as sr:
                summary, _ = score_into(sr.dir, a, repo, records, answers, table, view)
                sr.artifacts += [(n, "annot") for n in OUTPUTS]
                sr.counts = {"unit": "row", "total": summary["clauses"]}
            where = sr.dir
    left = summary["rows_not_compared"]["draft_row"]
    if left:
        print(f"{left} labelled clauses rest on draft rows of the reading table and were not compared; pass --drafts",
              file=sys.stderr)
    print(where)
    print(json.dumps({"clauses": summary["clauses"], "table": summary["table_status"],
                      **{g: summary[g]["join"] for g in irscore.GROUPS}}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
