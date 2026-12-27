#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""The blind reading of a batch run (scripts/ir_batch.py): make the two reading sheets, count the filled verdicts.

  python scripts/ir_batch_sheet.py sheet --run-dir D --list READ.tsv --out DIR
  python scripts/ir_batch_sheet.py score --run-dir D --out DIR
  python scripts/ir_batch_sheet.py sheet --run-dir CTL --recheck-dir CTL2 --new-run NEW --new-reask NEW2
                                         --new-recheck NEW3 --list READ.tsv --out DIR [--audit]

READ.tsv has a column `article`. `sheet` writes DIR/read/sheet_{A,B}.md and verdicts_{A,B}.tsv for two readers and
DIR/sealed/sheet_map.json, which the readers do not open; it does not write over verdicts that exist. `score` reads the
filled verdicts and writes DIR/score/reading.json: the counts of the reading, what the run itself says (first-answer
rejections, failures after the repair, cache reads, cost) and both against the bars fixed before the answers. The rules
of sheets and count are in lawlean/llmops/irsheet.py. With --new-run two prompt versions over the same list are read
and counted (lawlean/llmops/armsheet.py); --audit, after the verdicts, adds the sheet of the phrases said carried. No model is called; findings are review candidates.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.llmops import armsheet as AR       # noqa: E402
from lawlean.llmops import irbatch as IB        # noqa: E402
from lawlean.llmops import irsheet as SH        # noqa: E402
from lawlean.llmops import runs                 # noqa: E402
from lawlean.platform import progress           # noqa: E402

PROMPTS = ROOT / "prompts"


def write(path: Path, text: str) -> Path:
    IB.write_atomic(path, text)
    return path


def manifest(out: Path, stage: str, a, outputs: list[Path]) -> None:
    inputs = [{"file": str(p), "sha256": runs.sha256(p)} for p in (a.run_dir / "config.json", a.run_dir / "state.json",
                                                                   *sorted((a.run_dir / "answers").glob("*.jsonl")))]
    runs.write_manifest(out, stage, params={"command": a.cmd, "run_dir": a.run_dir.name}, inputs=inputs, outputs=outputs,
                        status="ok")


def arms_of(a, sealed_names: dict) -> tuple[dict, dict]:
    """({arm: (answers, requests)}, {arm: its runs}) of the run directories beside --run-dir."""
    runs_ = {arm: [IB.Run(a.run_dir.parent / n, PROMPTS) for n in names] for arm, names in sealed_names.items()}
    return {arm: AR.answers(r[0], r[1:], a.keys) for arm, r in runs_.items()}, runs_


def sheet_arms(a) -> None:
    read = a.out / "read"
    names = {"control": [a.run_dir.name, a.recheck_dir.name],
             "new": [a.new_run.name, *([a.new_reask.name] if a.new_reask else []), a.new_recheck.name]}
    a.keys = SH.read_list(a.list)
    arms, _ = arms_of(a, names)
    progress.phase("sheet", total=1, unit="run")
    if a.audit:                                       # after the main verdicts: it names the method
        if not all((read / f"verdicts_{r}.tsv").is_file() for r in ("A", "B")):
            raise IB.Stop("the audit sheet names one method: fill the two main verdict files first")
        files, sealed, name = *AR.audit(arms, a.seed), "audit_map.json"
    else:
        files, sealed = AR.sheets(arms, a.keys, a.seed, a.shared)
        sealed["runs"], name = names, "sheet_map.json"
    if any((read / f).exists() for f in files if f.startswith("verdicts")):
        raise IB.Stop(f"{read} has verdicts already; they are not written over")
    done = [write(read / f, text) for f, text in files.items()]
    done.append(write(a.out / "sealed" / name, json.dumps(sealed, ensure_ascii=False, indent=1) + "\n"))
    manifest(a.out, "ir-batch-sheet", a, done)
    progress.update(done=1)
    print(f"{', '.join(sorted(files))} written to {read}")


def score_arms(a, sealed: dict) -> None:
    read = a.out / "read"
    files = {r: read / f"verdicts_{r}.tsv" for r in ("A", "B", "changed")}
    progress.phase("score", total=1, unit="run")
    filled = {r: AR.read_tsv(files[r].read_text(encoding="utf-8"), AR.COLUMNS, 3, sealed["expected"][r]) for r in ("A", "B")}
    changed = AR.read_tsv(files["changed"].read_text(encoding="utf-8"), AR.CHANGED_COLUMNS, 3,
                          sorted("\t".join((k, n, code)) for code, (_, k, n, _) in sealed["changed"].items()))
    got = AR.count(sealed, filled, changed, sealed["seed"])
    for arm, names in sealed["runs"].items():
        got[f"{arm}_cost"] = AR.costs([IB.Run(a.run_dir.parent / n, PROMPTS) for n in names], len(sealed["keys"]))
    audit = a.out / "sealed" / "audit_map.json"
    if audit.is_file():
        files["audit"] = read / "verdicts_audit.tsv"
        rows = AR.read_tsv(files["audit"].read_text(encoding="utf-8"), AR.AUDIT_COLUMNS, 2,
                           json.loads(audit.read_text(encoding="utf-8"))["expected"])
        false = sum(r["carried"] == "no" for r in rows)
        got["carry_audit"] = {"sampled": len(rows), "false": false, "share": round(false / len(rows), 4) if rows else None,
                              "ci95": SH.wilson(false, len(rows))}
    path = write(a.out / "score" / "reading.json", json.dumps(got, ensure_ascii=False, indent=1) + "\n")
    manifest(a.out, "ir-batch-sheet", a, [path, *files.values()])
    progress.update(done=1)
    print(json.dumps(got, ensure_ascii=False, indent=1))


def cmd_sheet(a) -> None:
    if a.new_run:
        if not (a.recheck_dir and a.new_recheck):
            raise IB.Stop("two versions: --run-dir, --recheck-dir, --new-run and --new-recheck are needed")
        if a.seed == SH.SEED:
            a.seed = AR.SEED
        return sheet_arms(a)
    names = ["sanction"] if a.sanction_rows else list(SH.READERS) if a.recheck_dir else ["A", "B"]
    if any((a.out / "read" / f"verdicts_{s}.tsv").exists() for s in names):
        raise IB.Stop(f"{a.out / 'read'} has verdicts already; they are not written over")
    run = IB.Run(a.run_dir, PROMPTS)
    progress.phase("sheet", total=1, unit="run")
    if a.sanction_rows:                               # sym/p9, term D
        got, sealed = SH.sanction_sheet(run, SH.read_list(a.list), a.sanction_rows, a.seed)
        done = [write(a.out / "read" / "sheet_sanction.md", got["sheet"]), write(a.out / "read" / "verdicts_sanction.tsv", got["verdicts"]),
                write(a.out / "sealed" / "sanction_map.json", json.dumps(sealed, ensure_ascii=False, indent=1) + "\n")]
        manifest(a.out, "ir-batch-sheet", a, done)
        progress.update(done=1)
        print(f"sanction sheet: {len(sealed['articles'])} articles, {sealed['rows']} rows")
        return
    if a.recheck_dir:                                 # both versions, three readers
        one = run.cfg.get("prompt_version") in IB.P10_VERSIONS      # one reader for both versions of a changed slot
        sheets, sealed = (SH.together_sheets if one else SH.paired_sheets)(run, IB.Run(a.recheck_dir, PROMPTS), SH.read_list(a.list), a.seed, a.shared)
        sealed["recheck_dir"] = a.recheck_dir.name
    else:
        sheets, sealed = SH.build_sheets(run, SH.read_list(a.list), a.seed, a.shared)
    done = []
    for s, got in sheets.items():
        done += [write(a.out / "read" / f"sheet_{s}.md", got["sheet"]),
                 write(a.out / "read" / f"verdicts_{s}.tsv", got["verdicts"])]
    done.append(write(a.out / "sealed" / "sheet_map.json", json.dumps(sealed, ensure_ascii=False, indent=1) + "\n"))
    manifest(a.out, "ir-batch-sheet", a, done)
    progress.update(done=1)
    if a.recheck_dir:
        print(f"sheets A, B and C: {sealed['rows']} rows, {len(sealed['differing'])} articles differ between the "
              f"versions, {len(sealed['shared'])} shared")
        return
    print(f"sheets A and B: {sealed['articles']['A']} and {sealed['articles']['B']} articles, {sealed['rows']['A']} and "
          f"{sealed['rows']['B']} rows, {len(sealed['shared'])} articles on both; on no sheet: "
          f"{len(sealed['no_rows'])} without a row, {len(sealed['no_accepted_answer'])} without an accepted answer")


def cmd_score(a) -> None:
    run = IB.Run(a.run_dir, PROMPTS)
    sealed = json.loads((a.out / "sealed" / "sheet_map.json").read_text(encoding="utf-8"))
    if sealed.get("arms"):
        return score_arms(a, sealed)
    if sealed.get("together"):
        return score_together(a, run, sealed)
    names = SH.READERS if sealed.get("paired") else ("A", "B")
    files = {s: a.out / "read" / f"verdicts_{s}.tsv" for s in names}
    progress.phase("score", total=1, unit="run")
    filled = {s: SH.verdicts(p, sealed["expected"][s]) for s, p in files.items()}
    counts = SH.run_counts(run)
    both = SH.paired_counts(sealed, filled) if sealed.get("paired") else None
    read = both["F"] if both else SH.reading_counts(sealed, filled["A"], filled["B"])
    extra = a.out / "sealed" / "sanction_map.json"
    if extra.is_file():
        files["sanction"] = a.out / "read" / "verdicts_sanction.tsv"
        read = SH.add_sanction_rows(read, SH.verdicts(files["sanction"], json.loads(extra.read_text(encoding="utf-8"))["expected"]))
    got = {"note": "review candidates, not errors", "verdict_sha256": {s: runs.sha256(p) for s, p in files.items()},
           "run": counts, "reading": read, "decision": SH.decide(counts, read, a.plan_articles, bool(sealed.get("full")))}
    if both:                                          # F is `reading` above; the recheck's own figures beside it
        again = SH.run_counts(IB.Run(a.run_dir.parent / sealed["recheck_dir"], PROMPTS))
        got.update(recheck_run=again, recheck_reading=both["R"], paired=both["paired"],
                   recheck_decision=SH.decide(counts, both["R"], a.plan_articles, True, again),
                   recheck_not_used=both["recheck_not_used"], articles_that_differ=both["articles_that_differ"])
    path = write(a.out / "score" / "reading.json", json.dumps(got, ensure_ascii=False, indent=1) + "\n")
    manifest(a.out, "ir-batch-sheet", a, [path, *files.values()])
    progress.update(done=1)
    print(json.dumps(got, ensure_ascii=False, indent=1))


def score_together(a, run, sealed: dict) -> None:
    """sym/p10: every figure twice, `strict` (an openly incomplete row is faulty) and `open_allowed`."""
    files = {s: a.out / "read" / f"verdicts_{s}.tsv" for s in SH.READERS}
    progress.phase("score", total=1, unit="run")
    qualified = {tuple(x.split("\t")) for x in sealed["qualified"]}
    filled = {s: SH.verdicts(p, sealed["expected"][s], True, qualified) for s, p in files.items()}
    counts = SH.run_counts(run)
    again = SH.run_counts(IB.Run(a.run_dir.parent / sealed["recheck_dir"], PROMPTS))
    terms = SH.together_counts(sealed, filled)
    extra, rows = a.out / "sealed" / "sanction_map.json", None
    if extra.is_file():
        files["sanction"] = a.out / "read" / "verdicts_sanction.tsv"
        other = json.loads(extra.read_text(encoding="utf-8"))
        rows = SH.verdicts(files["sanction"], other["expected"], False, {tuple(x.split("\t")) for x in other["qualified"]})
    got = {"note": "review candidates, not errors. `strict`: an openly incomplete row counts as faulty; `open_allowed`: "
                   "as right. Which of the two the terms use is the owner's to decide.",
           "verdict_sha256": {s: runs.sha256(p) for s, p in files.items()}, "run": counts, "recheck_run": again}
    for term, both in terms.items():
        read = both["F"]
        if rows:
            read = SH.add_sanction_rows(read, rows if term == "strict" else {k: SH.allow_open(r) for k, r in rows.items()})
        got[term] = {"reading": read, "decision": SH.decide(counts, read, a.plan_articles, True),
                     "recheck_reading": both["R"], "paired": both["paired"],
                     "recheck_decision": SH.decide(counts, both["R"], a.plan_articles, True, again),
                     "recheck_not_used": both["recheck_not_used"], "articles_that_differ": both["articles_that_differ"]}
    path = write(a.out / "score" / "reading.json", json.dumps(got, ensure_ascii=False, indent=1) + "\n")
    manifest(a.out, "ir-batch-sheet", a, [path, *files.values()])
    progress.update(done=1)
    print(json.dumps(got, ensure_ascii=False, indent=1))


def main(argv: list[str] | None = None) -> None:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--run-dir", type=Path, required=True, help="the run directory of the batch")
    common.add_argument("--out", type=Path, required=True, help="directory of the sheets, the verdicts and the count")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("sheet", parents=[common])
    p.add_argument("--recheck-dir", type=Path, help="the recheck run of the same list: three sheets over both versions")
    p.add_argument("--list", type=Path, required=True, help="TSV with a column article: the articles to read")
    p.add_argument("--seed", default=SH.SEED, help="seed of the order, the split and the shared articles")
    p.add_argument("--shared", type=int, default=SH.SHARED, help="articles put on both sheets")
    p.add_argument("--sanction-rows", type=int, default=0,
                   help="make only the sanction sheet (sym/p9, term D): sanction rows of the listed articles up to this many")
    p.add_argument("--new-run", type=Path, help="the first run of the other prompt version over the same list")
    p.add_argument("--new-reask", type=Path, help="its targeted second request (sym/p11)")
    p.add_argument("--new-recheck", type=Path, help="its recheck run")
    p.add_argument("--audit", action="store_true", help="after the verdicts: the sheet of the phrases said carried")
    p.set_defaults(fn=cmd_sheet)
    p = sub.add_parser("score", parents=[common])
    p.add_argument("--plan-articles", type=int, default=82866, help="articles of the whole plan, for the cost of the rest")
    p.set_defaults(fn=cmd_score)
    a = ap.parse_args(argv)
    try:
        if not (a.run_dir / "config.json").is_file():
            raise IB.Stop(f"{a.run_dir}: not a batch run directory")
        a.out.mkdir(parents=True, exist_ok=True)
        a.fn(a)
    except IB.Stop as e:
        print(str(e), file=sys.stderr)
        raise SystemExit(e.code) from None


if __name__ == "__main__":
    main()
