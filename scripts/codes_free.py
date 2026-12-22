#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Checks for no-harness runs (plain Lean-core files plus NOTES.md, no IR). Design: F6_APPLY_NOHARNESS FN3-FN5.

  python scripts/codes_free.py coverage --run <run> --units <units jsonl> [--articles 1-39]   (FN3)
  python scripts/codes_free.py record   --run <run> [--out FILE | --in-place | --dry-run]     (FN4)
  python scripts/codes_free.py check    --run <run>                                           (FN5)
  python scripts/codes_free.py notes-check --run <run> [--units <units jsonl>] [--articles 1-39] [--strict]   (FR2)
  python scripts/codes_free.py review   --run <run> [--units <units jsonl>] [--relations FILE] [--coverage FILE]   (FR3)
  python scripts/codes_free.py postpass --run <run> [--units <units jsonl>] [--articles 1-39]   (FN2)
  python scripts/codes_free.py join     --run <run> --harness-run <f6-interpret run> [--judge-run R] [--compare-run R] ...   (FN6)
  python scripts/codes_free.py vocab    --run <run> [--terms FILE] [--against FILE]   (FN8)
  python scripts/codes_free.py all      --run <run> --units <units jsonl> [--articles 1-39]   (FN3+FN4+FN5, and FR when NOTES exist)

coverage  per 조/항/호 unit of the listing: covered / likely / missing with the evidence (names with article
          numbers, docstrings leading with the reference, text overlap with comments). Review candidates.
record    lineage block (model, prompt hash, input/output hashes, toolchain, compile, `#print axioms` per theorem,
          counts, satisfiable theorem) added to a copy of the run manifest. Without --out, --in-place or
          --dry-run it prints the JSON (dry run). The source run is never modified unless --in-place.
check     compile every file (`lake env lean`; a Lake project module by module in a work copy, never built in
          place), extract relations (relations.jsonl) and flag files without a satisfiable-like theorem.
notes-check  NOTES.md / NOTES_<Module>.md against the schema (docs/method/notes-schema.md): one section per article of
          the listing, subsections in order, Lean names and theorem names cited in Reading/Alternatives exist in
          the Lean sources. notes_check.json + notes_issues.tsv. Free-form files are reported `not_schema`.
review    review.jsonl (one record per article: statute text, FN3 coverage per unit, reading, assumptions,
          alternatives with FN5 relation rows joined by Lean name, open questions, precedent hooks, review
          candidates, provenance schema|best_effort|mixed|none) and review_sheet.md for readers who do not
          read Lean. Free-form NOTES are mapped to articles best-effort; unmatched text goes to a general block.
postpass  FN2 checklist over the output per module and per article (review candidates): Reading definitions without a
          relation theorem, sorry/axiom, no satisfiable or redundancy report, notes that state counts the Lean file
          does not have, stale cross-references (names or articles the module does not contain), unproved or
          prose-only alternatives, coverage gaps with --units. postpass.jsonl, postpass.md, postpass_summary.json.
join      FN6 join per unit of the no-harness findings (relations, NOTES candidates) with the harness findings (IR
          candidates of f6-interpret runs, their issues, codes_judge verdicts, f6_compare issues): agree_unit,
          agree_article, free_only, harness_only, conflict. join.jsonl, join_report.md and findings.jsonl for the
          findings flow of `lawlean/interp/findings.py` (E2).
vocab     FN8 shared vocabulary of the modules (types, constructors, Reading names, holders, quoted Korean terms) as a
          candidate list linked to vocab/terms (read only): vocab_candidates.jsonl/.tsv, vocab_report.md.
A run is an id under out/runs or a directory. Files: the *.lean of the run, or the modules of its Lake project.
Standalone each subcommand makes a run (manifest, sha256 of inputs); --out writes there instead.
Progress: one status line per phase on stderr (the terminal client shows them in the job view; --plain is accepted for the stage wrapper).
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.nh import check, coverage, join, leanrun, leanscan, lineage, notes_free, notes_schema, postpass, review, vocab   # noqa: E402
from lawlean.platform import progress                             # noqa: E402
from lawlean.quality import runio                                 # noqa: E402

STAGE = "codes_free"
_T0 = time.monotonic()


def log(msg: str) -> None:
    print(f"[{int(time.monotonic() - _T0):4d}s] {msg}", file=sys.stderr, flush=True)
    progress.update(note=msg, force=True)   # job view of the terminal client; no-op without LAWLEAN_PROGRESS


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, units=False, check_opts=False):
        p.add_argument("--run", required=True, help="no-harness run to examine (id under out/runs or directory)")
        p.add_argument("--out", type=Path, help="write the outputs here instead of a new run")
        p.add_argument("--plain", "--no-tui", action="store_true", help="status lines (the default; kept for the stage wrapper)")
        if units:
            p.add_argument("--units", type=Path, help="units listing (units_<code>.jsonl) or the codes_units run holding it")
            p.add_argument("--code", default="constitution", help="code name of the listing when --units is a run directory")
            p.add_argument("--articles", default=None, help="article range to check, e.g. 1-39 (default: all)")
        if check_opts:
            p.add_argument("--lake-dir", type=Path, help="Lake project to run single files from (default: lean/ of the workspace)")

    common(sub.add_parser("coverage", help="FN3: units of a listing that the Lean files do not cover"), units=True)
    r = sub.add_parser("record", help="FN4: lineage block of a no-harness run manifest")
    common(r, check_opts=True)
    r.add_argument("--manifest-out", type=Path, help="write the manifest with the lineage block to this file")
    r.add_argument("--in-place", action="store_true", help="update manifest.json of the run itself")
    r.add_argument("--dry-run", action="store_true", help="print the lineage JSON only (the default without the other two)")
    r.add_argument("--check-json", type=Path, help="check.json of an earlier check, for the compile result")
    r.add_argument("--no-axioms", action="store_true", help="skip the `#print axioms` compile")
    common(sub.add_parser("check", help="FN5: compile, relations.jsonl, satisfiable flag"), check_opts=True)
    n = sub.add_parser("notes-check", help="FR2: validate NOTES files against the schema and the Lean sources")
    common(n, units=True)
    n.add_argument("--strict", action="store_true", help="exit 1 when there are errors")
    rv = sub.add_parser("review", help="FR3: review.jsonl and review_sheet.md from NOTES, coverage and relations")
    common(rv, units=True)
    rv.add_argument("--relations", type=Path, help="relations.jsonl of an earlier check (default: recomputed from the Lean files)")
    rv.add_argument("--coverage", type=Path, help="coverage.jsonl of an earlier coverage run (default: recomputed)")
    pp = sub.add_parser("postpass", help="FN2: post-pass checklist per module and article")
    common(pp, units=True)
    pp.add_argument("--strict", action="store_true", help="exit 1 when there are review rows")
    j = sub.add_parser("join", help="FN6: join no-harness and harness findings per unit")
    common(j, units=True)
    j.add_argument("--harness-run", action="append", default=[], help="f6-interpret run (ir/*.codes, issues.json); repeatable")
    j.add_argument("--judge-run", action="append", default=[], help="codes_judge run (key/key.json, verdicts/*.jsonl); repeatable")
    j.add_argument("--compare-run", action="append", default=[], help="f6_compare run (pass2 issues of the harness side); repeatable")
    j.add_argument("--relations", type=Path, help="relations.jsonl of an earlier check (default: recomputed from the Lean files)")
    j.add_argument("--review", type=Path, help="review.jsonl of an earlier review (default: recomputed when NOTES exist)")
    j.add_argument("--prefix", default=None, help="uid prefix of the law (default: from the units listing, else L001444)")
    v = sub.add_parser("vocab", help="FN8: shared vocabulary candidates across the modules")
    common(v)
    v.add_argument("--terms", type=Path, help="terms layer terms.tsv (default: vocab/terms/terms.tsv)")
    v.add_argument("--against", type=Path, help="earlier vocab_candidates.jsonl: report the names that are new")
    common(sub.add_parser("all", help="FN3+FN4+FN5 into one run, with a copy of the manifest holding the lineage; "
                          "notes-check and review too when the run has NOTES files"),
           units=True, check_opts=True)
    return ap


# ---------------------------------------------------------------- helpers

def resolve(run: str, ws: Path) -> Path:
    p = Path(run)
    if p.is_dir():
        return p.resolve()
    q = ws / "out" / "runs" / run
    if q.is_dir():
        return q
    raise SystemExit(f"run not found: {run}")


def units_path(a, ws: Path, required: bool = True) -> Path | None:
    p = a.units
    if p is None:
        if not required:
            return None
        raise SystemExit("--units is required")
    if not p.is_absolute() and not p.exists() and (ws / "out" / "runs" / p).exists():
        p = ws / "out" / "runs" / p
    if p.is_dir():
        p = p / f"units_{a.code}.jsonl"
    if not p.is_file():
        raise SystemExit(f"units listing not found: {p}")
    return p


def article_range(s: str | None):
    if not s:
        return None
    lo, _, hi = s.partition("-")
    return int(lo), int(hi or lo)


def lean_sources(run: Path) -> tuple[str, list[Path]]:
    mode, items = check.discover(run)
    if mode == "project":
        mods = leanrun.project_modules(run)
        return mode, [mods[m] for m in leanrun.module_order(mods)]
    return mode, items


def lake_dir(a) -> Path:
    return a.lake_dir or leanrun.default_lake_dir()


class OutRun(runio.Run):
    """A run directory made by this script, or an existing directory given with --out."""

    def __init__(self, params, inputs, out: Path | None) -> None:
        if out is None:
            super().__init__(STAGE, params, inputs)
            return
        import datetime as dt
        out.mkdir(parents=True, exist_ok=True)
        self.run_id, self.dir, self.stage = out.name, out, STAGE
        self.params, self.inputs, self.corpora = params, [Path(p) for p in inputs], {}
        self.started = dt.datetime.now().isoformat(timespec="seconds")
        self.stats = {}


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def write_json(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


# ---------------------------------------------------------------- subcommands

def do_coverage(a, run: Path, outdir: Path, up: Path) -> dict:
    mode, files = lean_sources(run)
    base = run if mode == "project" else None
    names = {str(f): (f.relative_to(run).as_posix()) for f in files}
    units = coverage.load_units(up, article_range(a.articles))
    log(f"coverage: {len(units)} units, {len(files)} Lean files")
    rows = coverage.coverage(units, files, names)
    summ = coverage.summarise(rows)
    write_jsonl(outdir / "coverage.jsonl", rows)
    by_id = {r["unit_id"]: r for r in rows}
    lines = [f"{u.unit_id}\t{u.label_ko}\t{by_id[u.unit_id]['status']}\t{u.text[:60]}" for u in units
             if by_id[u.unit_id]["status"] != "covered"]
    (outdir / "coverage_gaps.tsv").write_text("unit_id\tlabel\tstatus\ttext\n" + "\n".join(lines) + "\n", encoding="utf-8")
    summ["files"] = [str(n) for n in names.values()]
    summ["articles"] = a.articles
    write_json(outdir / "coverage_summary.json", summ)
    log(f"coverage: {summ['by_status']}")
    return {"coverage": summ["by_status"], "units": summ["units"]}


def lean_index(run: Path) -> notes_schema.LeanIndex:
    mode, files = lean_sources(run)
    return notes_schema.LeanIndex(files, {str(f): f.relative_to(run).as_posix() for f in files})


def do_notes_check(a, run: Path, outdir: Path, up: Path | None) -> dict:
    files = review.find_notes(run)
    if not files:
        raise SystemExit(f"no NOTES.md / NOTES_*.md in {run}")
    rows = review.load_rows(up, article_range(a.articles)) if up else None
    expected = review.expected_articles(rows) if rows is not None else None
    log(f"notes-check: {len(files)} NOTES files, {len(expected) if expected is not None else 'no'} expected articles")
    res = review.check_notes(files, lean_index(run), expected)
    write_json(outdir / "notes_check.json", {"files": res["files"], "summary": res["summary"], "issues": res["issues"]})
    (outdir / "notes_issues.tsv").write_text(review.issues_tsv(res["issues"]), encoding="utf-8")
    log(f"notes-check: {res['summary']}")
    return {"notes_check": res["summary"]}


def _scan_relations(run: Path) -> list[dict]:
    _, files = lean_sources(run)
    rels: list[dict] = []
    for f in files:
        label = f.relative_to(run).as_posix()
        rels += check.relations(leanscan.scan(f.read_text(encoding="utf-8"), label), label)
    return rels


def _load_jsonl(p: Path) -> list[dict]:
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def do_review(a, run: Path, outdir: Path, up: Path | None, cov_rows=None, rels=None) -> dict:
    files = review.find_notes(run)
    if not files:
        raise SystemExit(f"no NOTES.md / NOTES_*.md in {run}")
    rows = review.load_rows(up, article_range(a.articles)) if up else []
    index = lean_index(run)
    if cov_rows is None:
        if getattr(a, "coverage", None):
            cov_rows = _load_jsonl(a.coverage)
        elif up:
            _, lf = lean_sources(run)
            units = coverage.load_units(up, article_range(a.articles))
            cov_rows = coverage.coverage(units, lf, {str(f): f.relative_to(run).as_posix() for f in lf})
        else:
            cov_rows = []
    if rels is None:
        rels = _load_jsonl(a.relations) if getattr(a, "relations", None) else _scan_relations(run)
    known = {r["key"] for r in rows} | {f"B{i}" for i in range(1, 30)} if rows else None
    schema_docs, free = [], []
    for f in files:
        text = f.read_text(encoding="utf-8")
        if notes_schema.looks_like_schema(text):
            schema_docs.append(notes_schema.parse(text, f.name))
        else:
            free.append((f.name, notes_free.parse(text, f.name, index, known)))
    log(f"review: {len(rows)} units, {len(schema_docs)} schema and {len(free)} free-form NOTES files, {len(rels)} relations")
    recs, stats = review.build(rows, schema_docs, free, cov_rows, rels)
    write_jsonl(outdir / "review.jsonl", recs)
    (outdir / "review_sheet.md").write_text(review.render_sheet(recs, stats, f"Review sheet of {run.name}"), encoding="utf-8")
    write_json(outdir / "review_summary.json", stats)
    log(f"review: {stats['articles_with_notes']}/{stats['articles']} articles with notes, {stats['by_provenance']}")
    return {"review": stats}


def _read_cov(outdir: Path) -> list[dict]:
    return _load_jsonl(outdir / "coverage.jsonl")


def do_check(a, run: Path, outdir: Path) -> dict:
    mode, files = lean_sources(run)
    log(f"check: {mode}, {len(files)} Lean files")
    res = check.check_project(run, log) if mode == "project" else check.check_files(files, lake_dir(a), run, log)
    res = check.finish(res)
    write_jsonl(outdir / "relations.jsonl", [{k: v for k, v in r.items() if k in
                ("kind", "theorem", "from", "to", "file", "line", "from_units", "to_units", "statement")} for r in res["relations"]])
    write_jsonl(outdir / "flags.jsonl", res["flags"])
    write_json(outdir / "check.json", {"files": res["files"], "summary": res["summary"]})
    log(f"check: {res['summary']}")
    return {"check": res["summary"], "_compile": {"summary": res["summary"], "files": [
        {"file": e["file"], **e["compile"]} for e in res["files"]]}}


def do_record(a, run: Path, outdir: Path | None, compile_result=None) -> dict:
    mpath = run / "manifest.json"
    manifest = json.loads(mpath.read_text(encoding="utf-8")) if mpath.is_file() else {}
    if compile_result is None and getattr(a, "check_json", None):
        compile_result = json.loads(a.check_json.read_text(encoding="utf-8")).get("summary")
    block = lineage.lineage_block(run, manifest, lake_dir(a), compile_result, not getattr(a, "no_axioms", False), log)
    merged = lineage.merged_manifest(manifest, block)
    target = None
    if getattr(a, "in_place", False):
        target = mpath
    elif getattr(a, "manifest_out", None):
        target = a.manifest_out
    elif outdir is not None:
        target = outdir / "source_manifest.json"
    if target is None or getattr(a, "dry_run", False):
        print(json.dumps(block, ensure_ascii=False, indent=2))
    else:
        write_json(target, merged)
        log(f"record: wrote {target}")
    return {"lineage_counts": block["counts"], "axioms": block.get("axioms", {}).get("summary")}


def _resolve_any(ref: str, ws: Path) -> Path:
    p = Path(ref)
    if p.is_dir():
        return p.resolve()
    q = ws / "out" / "runs" / ref
    if q.is_dir():
        return q
    raise SystemExit(f"run not found: {ref}")


def do_postpass(a, run: Path, outdir: Path, up: Path | None) -> dict:
    mode, files = lean_sources(run)
    notes = review.find_notes(run)
    index = lean_index(run)
    rows = review.load_rows(up, article_range(a.articles)) if up else None
    known = ({r["key"] for r in rows} | {f"B{i}" for i in range(1, 30)}) if rows else None
    cov_rows = None
    if up:
        units = coverage.load_units(up, article_range(a.articles))
        cov_rows = coverage.coverage(units, files, {str(f): f.relative_to(run).as_posix() for f in files})
    res = postpass.run_postpass(files, notes, run, index, known, cov_rows, log)
    write_jsonl(outdir / "postpass.jsonl", res["rows"])
    write_json(outdir / "postpass_summary.json", {"summary": res["summary"], "modules": res["modules"]})
    (outdir / "postpass.md").write_text(postpass.render(res, f"Post-pass checklist of {run.name}"), encoding="utf-8")
    log(f"postpass: {res['summary']['rows']} rows ({res['summary']['review']} review), {res['summary']['by_item']}")
    return {"postpass": {k: res["summary"][k] for k in ("modules", "rows", "review", "info", "by_item")}}


def do_join(a, run: Path, outdir: Path, up: Path | None, ws: Path) -> dict:
    if not (a.harness_run or a.judge_run or a.compare_run):
        raise SystemExit("join needs at least one of --harness-run, --judge-run, --compare-run")
    rels = _load_jsonl(a.relations) if a.relations else _scan_relations(run)
    if a.review:
        recs = _load_jsonl(a.review)
    elif review.find_notes(run):
        files = review.find_notes(run)
        rows = review.load_rows(up, article_range(a.articles)) if up else []
        index = lean_index(run)
        known = ({r["key"] for r in rows} | {f"B{i}" for i in range(1, 30)}) if rows else None
        free = [(f.name, notes_free.parse(f.read_text(encoding="utf-8"), f.name, index, known)) for f in files]
        recs, _ = review.build(rows, [], free, [], rels)
    else:
        recs = []
    prefix = a.prefix or (review.unit_prefix(review.load_rows(up)) if up else "") or "L001444"
    sigs = join.free_signals(rels, recs, run.name)
    for ref in a.harness_run:
        d = _resolve_any(ref, ws)
        for f in sorted((d / "ir").glob("*.codes")):
            sigs += join.ir_signals(f, d.name)
        if (d / "issues.json").is_file():
            sigs += join.issue_signals(d / "issues.json", d.name)
    for ref in a.judge_run:
        d = _resolve_any(ref, ws)
        sigs += join.judge_signals(d, d.name)
    for ref in a.compare_run:
        d = _resolve_any(ref, ws)
        sigs += join.compare_signals(d, d.name)
    rng = article_range(a.articles)
    if rng:
        sigs = [s for s in sigs if rng[0] <= int(re.sub(r"\D", "", s["article"].split("_")[0]) or 0) <= rng[1]]
    log(f"join: {len(sigs)} signals ({len(rels)} relations, {len(recs)} review records)")
    rows = join.join(sigs, prefix)
    summ = join.summarise(rows, sigs)
    write_jsonl(outdir / "join.jsonl", rows)
    write_jsonl(outdir / "findings.jsonl", join.to_findings(rows, sigs, prefix))
    write_jsonl(outdir / "signals.jsonl", sigs)
    write_json(outdir / "join_summary.json", summ)
    (outdir / "join_report.md").write_text(join.render(rows, summ, f"Findings join of {run.name}"), encoding="utf-8")
    log(f"join: {summ['by_class']}")
    return {"join": summ}


def do_vocab(a, run: Path, outdir: Path) -> dict:
    _, files = lean_sources(run)
    terms_path = a.terms or (ROOT / "vocab" / "terms" / "terms.tsv")
    mods = vocab.extract(files, run)
    rows = vocab.candidates(mods, vocab.load_terms(terms_path))
    new = vocab.new_names(rows, _load_jsonl(a.against)) if a.against else None
    summ = vocab.summarise(rows, mods)
    write_jsonl(outdir / "vocab_candidates.jsonl", rows)
    (outdir / "vocab_candidates.tsv").write_text(vocab.tsv(rows), encoding="utf-8")
    (outdir / "vocab_report.md").write_text(vocab.render(rows, summ, f"Shared vocabulary of {run.name}", new), encoding="utf-8")
    if new is not None:
        write_jsonl(outdir / "vocab_new.jsonl", new)
    log(f"vocab: {summ['candidates']} candidates, {summ['by_kind_status']}")
    return {"vocab": summ | ({"new_since_earlier": len(new)} if new is not None else {})}


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    progress.phase("codes-free " + a.cmd, unit="step")
    ws = runio.workspace()
    run = resolve(a.run, ws)
    if a.cmd == "record" and (a.in_place or a.manifest_out or a.dry_run or not a.out):
        # no run of its own unless --out is given: print or write the manifest and finish
        do_record(a, run, a.out)
        return 0
    inputs = [p for p in (run / "manifest.json", run / "prompt.md") if p.is_file()]
    up = units_path(a, ws, a.cmd in ("coverage", "all")) if a.cmd in ("coverage", "all", "notes-check", "review", "postpass", "join") else None
    if up:
        inputs.append(up)
    if a.cmd in ("notes-check", "review", "all"):
        inputs += review.find_notes(run)
    for opt in ("relations", "coverage"):
        if a.cmd == "review" and isinstance(getattr(a, opt, None), Path):
            inputs.append(getattr(a, opt))
    params = {"source_run": run.name, "units": up.name if up else None, "articles": getattr(a, "articles", None),
              "subcommand": a.cmd}
    try:
        with OutRun(params, inputs, a.out) as out:
            stats = {}
            if a.cmd in ("coverage", "all"):
                stats.update(do_coverage(a, run, out.dir, up))
            if a.cmd in ("check", "all"):
                stats.update(do_check(a, run, out.dir))
            if a.cmd == "postpass":
                stats.update(do_postpass(a, run, out.dir, up))
            if a.cmd == "join":
                stats.update(do_join(a, run, out.dir, up, ws))
            if a.cmd == "vocab":
                stats.update(do_vocab(a, run, out.dir))
            if a.cmd == "notes-check":
                stats.update(do_notes_check(a, run, out.dir, up))
            if a.cmd == "review":
                stats.update(do_review(a, run, out.dir, up))
            if a.cmd == "all" and review.find_notes(run):
                stats.update(do_notes_check(a, run, out.dir, up))
                stats.update(do_review(a, run, out.dir, up, _read_cov(out.dir), _load_jsonl(out.dir / "relations.jsonl")))
            elif a.cmd == "all":
                log("notes: no NOTES files, notes-check and review skipped")
            if a.cmd in ("record", "all"):
                stats.update(do_record(a, run, out.dir, stats.get("_compile")))
            stats.pop("_compile", None)
            out.stats = stats
            where = out.dir
    except KeyboardInterrupt:
        print("stopped; the output is incomplete", file=sys.stderr)
        return 130
    print(where)
    print(json.dumps(stats, ensure_ascii=False))
    if a.cmd == "postpass" and getattr(a, "strict", False) and stats["postpass"]["review"]:
        return 1
    if a.cmd == "notes-check" and getattr(a, "strict", False) and stats["notes_check"]["errors"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
