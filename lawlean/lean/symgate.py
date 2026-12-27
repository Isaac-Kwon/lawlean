# SPDX-License-Identifier: Apache-2.0
"""Label gate of the sym IR: compare the norm kind, act polarity, bearer and numbers of
a sym run with the annotation records and list the units to run again, with a reason per unit. No model is called.

The join and the comparison are those of `lawlean.annot.irscore`; this module only decides what goes on the list. Off by
default: nothing in the sym run, its validation or 17_check reads the labels, and this command writes its own files and
changes no answer. A mismatch is a review candidate, not an error: the labels come from a single model and part of the
reading table is a draft. Only decided rows are compared unless `--drafts`; a clause on the review list and not decided is
never compared.

  python -m lawlean.lean.symgate check --sym <sym run> [--drafts] [--store <annot_import run | records.jsonl>]
         [--codes K1,P1,U1,F1,B1,N1,N2] [--dest DIR]

`check` writes gate_rerun.tsv (unit, article, codes, reason), gate_clauses.jsonl and gate_summary.json.

  python -m lawlean.lean.symgate account --sym <sym run> [--dest DIR]

`account` needs no labels: every deontic ending of a unit must be consumed by exactly one norm or skip slot
(lawlean.lean.symaccount). It writes account_rerun.tsv, unconsumed.jsonl, double.jsonl and account_summary.json.

Without --dest a run is made under out/runs with a manifest. On a terminal a dashboard is drawn (q stops); --plain prints status lines.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.annot import irscore, irscore_view, readings, readings_review, store
from lawlean.lean import symaccount
from lawlean.platform import atomicio
from lawlean.quality import runio
from lawlean.quality.stagerun import stage_run

ROOT = Path(__file__).resolve().parents[2]
ACTORS = ROOT / "vocab" / "actors.tsv"
STAGE = "sym_gate"
OUTPUTS = ("gate_rerun.tsv", "gate_clauses.jsonl", "gate_summary.json")
ACCOUNT_STAGE = "sym_account"
ACCOUNT_OUTPUTS = ("account_rerun.tsv", "unconsumed.jsonl", "double.jsonl", "account_summary.json")
NOTE = irscore.NOTE


def _sym_dir(path: Path) -> Path:
    path = Path(path)
    return path.parent if path.name == "answers.jsonl" else path


def _records_file(path: Path) -> Path:
    path = Path(path)
    return path / store.RECORDS if path.is_dir() else path


def corpus_repo() -> Path:
    return runio.workspace().resolve() / "data" / "legalize-kr"


def label_inputs(records: Path, table: Path | None = None) -> list[dict]:
    """Manifest entries of the label files a command read."""
    from lawlean.llmops import runs
    files = [_records_file(records), Path(table or readings.TABLE), *review_files()]
    return [{"path": str(p), "sha256": runs.sha256(p)} for p in files]


def split_inputs(ws: Path, files: list[Path]) -> tuple[list[Path], list[dict]]:
    """(files a run manifest can list as inputs, name and hash of those outside the workspace, for its params): the
    reading and actor tables belong to the checkout, which need not lie inside the workspace."""
    from lawlean.llmops import runs
    inside, outside = [], []
    for p in (Path(f).resolve() for f in files):
        if p.is_relative_to(ws):
            inside.append(p)
        else:
            outside.append({"name": p.name, "sha256": runs.sha256(p)})
    return inside, outside


def review_files() -> list[Path]:
    """The review list of the reading table, when there is one: it decides which clauses are held out."""
    return [readings_review.LIST] if readings_review.LIST.is_file() else []


def score(sym: Path, records: Path, table: readings.Table, repo: Path | None = None, actors: Path = ACTORS,
          workers: int = 1, view=None) -> tuple[dict, dict]:
    """(irscore.score result, {article key: instances}) of a sym run against a records file."""
    answers = irscore.load_answers(_sym_dir(sym))
    articles, _ = irscore.read_articles(repo or corpus_repo(), set(answers), workers,
                                        (lambda d, t: view.step("parse corpus", d, t)) if view else None)
    recs = list(store.read_records(_records_file(records)))
    res = irscore.score(recs, table, answers, articles, irscore.load_actors(actors),
                        (lambda d, t: view.step("compare clauses", d, t)) if view else None)
    return res, articles


def norm_readings(sym: Path, records: Path, *, drafts: bool = False, table_path: Path | None = None,
                  repo: Path | None = None, say=lambda m: None) -> dict[str, str]:
    """full norm id -> reading of the labelled clause that is the predicate of its slot. A clause that rests on a draft
    row is left out unless `drafts`; a norm whose clauses read differently is left out."""
    path = table_path or readings.TABLE
    rows = readings.read_rows(path)
    problems = readings.row_problems(rows)
    if problems:
        raise readings.TableError("; ".join(problems[:10]))
    table = readings.Table(rows, drafts)
    say("join labels to norms")
    res, _ = score(sym, records, table, repo)
    got: dict[str, set] = defaultdict(set)
    for r in res["clauses"]:
        if r["status"] != "scored":
            continue
        got[f"{r['article']}.{r['slot']}"].add(r["reading"])
    return {k: next(iter(v)) for k, v in got.items() if len(v) == 1}


def rerun_list(clauses: list[dict], codes: tuple[str, ...] = tuple(irscore.CODES)) -> list[dict]:
    """One row per unit with a conflict of one of `codes`, with the reason."""
    by: dict[str, list] = defaultdict(list)
    for r in clauses:
        if any(c in codes for c in r["codes"].split()):
            by[r["uid"]].append(r)
    return [{"uid": u, "article": rs[0]["article"],
             "codes": " ".join(sorted({c for r in rs for c in r["codes"].split() if c in codes})),
             "reason": " | ".join(f"{r['slot']} {r['span_text']}: {r['detail']}" for r in rs),
             "tier": " ".join(sorted({r["tier"] for r in rs})),
             "depends_on": " ".join(sorted({d for r in rs for d in r["depends_on"].split()}))}
            for u, rs in sorted(by.items())]


def write_tsv(path: Path, cols: list[str], rows: list[dict]) -> None:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter="\t", lineterminator="\n")
    w.writerow(cols)
    w.writerows([[str(r.get(c, "")).replace("\t", " ").replace("\n", " ") for c in cols] for r in rows])
    atomicio.write_text(path, buf.getvalue())


def write_gate(out: Path, res: dict, codes: tuple[str, ...]) -> dict:
    cl = res["clauses"]
    rerun = rerun_list(cl, codes)
    used = {r["table"] for r in cl if r["status"] == "scored"}
    summary = {"note": NOTE, "codes": {k: irscore.CODES[k] for k in codes},
               "table_status": " and ".join(sorted(used)) or "none used",          # of the rows the comparison rested on
               "rows_not_compared": {k: sum(r["status"] == k for r in cl) for k in ("draft_row", "needs_owner")},
               "clauses": len(cl), "compared": sum(r["status"] == "scored" for r in cl), "units_to_rerun": len(rerun),
               "by_code": dict(sorted(Counter(c for r in rerun for c in r["codes"].split()).items()))}
    write_tsv(out / "gate_rerun.tsv", ["uid", "article", "codes", "tier", "depends_on", "reason"], rerun)
    atomicio.write_jsonl(out / "gate_clauses.jsonl", [r for r in cl if r["codes"]])
    atomicio.write_text(out / "gate_summary.json", json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    return summary


def _found(ws: Path, value: str, name: str) -> Path:
    for p in (Path(value), ws / "out" / "runs" / value):
        if p.exists():
            return p.resolve()
    raise SystemExit(f"{name} not found: {value}")


def cmd_check(a) -> int:
    ws = runio.workspace().resolve()
    codes = tuple(x.strip() for x in a.codes.split(",") if x.strip())
    if not codes or set(codes) - set(irscore.CODES):
        raise SystemExit(f"--codes: choose from {','.join(irscore.CODES)}")
    try:
        table = readings.load(a.table, drafts=a.drafts)
    except readings.TableError as e:
        print(e, file=sys.stderr)
        return 1
    records = _found(ws, a.store, "annotation store") if a.store else store.latest_run(ws)
    if records is None:
        raise SystemExit("no annot_import run found; give --store")
    records, sym = _records_file(records), _sym_dir(_found(ws, a.sym, "sym run"))
    with irscore_view.View("IR label gate", a.plain) as view:
        def work(out: Path) -> dict:
            res, _ = score(sym, records, table, actors=a.actors, workers=a.workers, view=view)
            return write_gate(out, res, codes)
        if a.dest:
            a.dest.mkdir(parents=True, exist_ok=True)
            summary, where = work(a.dest), a.dest
        else:
            params = {"command": "lawlean.lean.symgate check", "sym": sym.name, "store": records.parent.name,
                      "drafts": a.drafts, "codes": list(codes)}
            inputs, outside = split_inputs(ws, [records, sym / "answers.jsonl", a.table, a.actors, *review_files()])
            if outside:
                params["outside_inputs"] = outside
            with stage_run(ws, STAGE, params, inputs, runio.pins(ws / "data", ("legalize-kr",))) as sr:
                summary, where = work(sr.dir), sr.dir
                sr.artifacts += [(n, "annot") for n in OUTPUTS]
                sr.counts = {"unit": "row", "total": summary["clauses"]}
    print(where)
    print(json.dumps(summary, ensure_ascii=False))
    return 0


def write_account(out: Path, res: dict) -> dict:
    rerun = symaccount.rerun_list(res)
    summary = {"note": "review candidates about the translation, not errors", "articles": res["articles"],
               "consumed": res["consumed"], "unconsumed": len(res["unconsumed"]), "double": len(res["double"]),
               "unconsumed_by_reason": dict(sorted(Counter(r["reason"] for r in res["unconsumed"]).items())),
               "non_norm": res["non_norm"], "skipped_articles": res["skipped"], "units_to_rerun": len(rerun)}
    if res.get("unread_review_candidates"):
        summary["unread_review_candidates"] = res["unread_review_candidates"]
    write_tsv(out / "account_rerun.tsv", ["uid", "article", "unconsumed", "double", "reason"], rerun)
    atomicio.write_jsonl(out / "unconsumed.jsonl", res["unconsumed"])
    atomicio.write_jsonl(out / "double.jsonl", res["double"])
    atomicio.write_text(out / "account_summary.json", json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    return summary


def cmd_account(a) -> int:
    ws = runio.workspace().resolve()
    sym = _sym_dir(_found(ws, a.sym, "sym run"))
    answers = irscore.load_answers(sym)
    with irscore_view.View("Deontic accounting", a.plain) as view:
        def work(out: Path) -> dict:
            articles, _ = irscore.read_articles(corpus_repo(), set(answers), a.workers,
                                                lambda d, t: view.step("parse corpus", d, t))
            return write_account(out, symaccount.account_run(answers, articles, lambda d, t: view.step("account", d, t)))
        if a.dest:
            a.dest.mkdir(parents=True, exist_ok=True)
            summary, where = work(a.dest), a.dest
        else:
            files = irscore.corpus.law_files(corpus_repo(), {k.split(".", 1)[0] for k in answers})
            params = {"command": "lawlean.lean.symgate account", "sym": sym.name}
            inputs, outside = split_inputs(ws, [sym / "answers.jsonl", *files])
            if outside:
                params["outside_inputs"] = outside
            with stage_run(ws, ACCOUNT_STAGE, params, inputs,
                           runio.pins(ws / "data", ("legalize-kr",))) as sr:
                summary, where = work(sr.dir), sr.dir
                sr.artifacts += [(n, "annot") for n in ACCOUNT_OUTPUTS]
                sr.counts = {"unit": "row", "total": summary["articles"]}
    print(where)
    print(json.dumps({k: v for k, v in summary.items() if k != "skipped_articles"}, ensure_ascii=False))
    return 0


def _common(c: argparse.ArgumentParser) -> None:
    c.add_argument("--sym", required=True, help="sym run directory with answers.jsonl")
    c.add_argument("--dest", type=Path, help="write the files here instead of a new run (no manifest)")
    c.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="corpus parsing processes")
    c.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")


def parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check")
    _common(c)
    c.add_argument("--store", help="annotation store: an annot_import run directory or records.jsonl (newest run by default)")
    c.add_argument("--table", type=Path, default=readings.TABLE, help="reading table (default vocab/readings.tsv)")
    c.add_argument("--drafts", action="store_true", help="also use the draft rows of the reading table (decided rows need no flag)")
    c.add_argument("--actors", type=Path, default=ACTORS, help="actor table for the bearer comparison")
    c.add_argument("--codes", default=",".join(irscore.CODES),
                   help="conflict codes that put a unit on the rerun list (default: all)")
    c.set_defaults(fn=cmd_check)
    d = sub.add_parser("account")
    _common(d)
    d.set_defaults(fn=cmd_account)
    return ap


def main(argv=None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    a = parser().parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
