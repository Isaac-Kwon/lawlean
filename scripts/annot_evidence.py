#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Independent evidence features for the spans of the annotation store (docs/contracts/annot-evidence.md). No model is called.

  python scripts/annot_evidence.py [--annot RUN] [--sanctions RUN] [--english-cache DIR] [--drafting-candidates]
                                   [--sample N] [--seed N] [--workers N] [--out-dir DIR]

A RUN is a run id under out/runs or a directory. Writes evidence.jsonl (one row per span), summary.json, summary.md and
links_sample.tsv (a seeded sample of sanction links to read against the text). Without --out-dir a run is made under
out/runs with a manifest (inputs by sha256, corpus pin, code commit, command, seed). The English text is read from
cached law.go.kr answers when they are there; no request is made. On a terminal a dashboard is drawn (q stops); --plain
prints status lines. Earlier runs are only read.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.annot import corpus, evidence, evidence_english, evidence_report, store   # noqa: E402
from lawlean.platform import atomicio, dashkit, progress                               # noqa: E402
from lawlean.quality import runio                                                      # noqa: E402
from lawlean.quality.stagerun import stage_run                                         # noqa: E402

STAGE = "annot_evidence"
SANCTIONS = "20261213-125555-extract_rules-db03"
SEED = 20261225
SAMPLE = 40
OUTPUTS = ("evidence.jsonl", "summary.json", "summary.md", "links_sample.tsv")


class View:
    """Dashboard on a terminal, status lines otherwise; the job view gets the same phases."""

    def __init__(self, plain: bool) -> None:
        self.board = dashkit.Dashboard() if dashkit.use_tui(plain) else None
        self.ticker = dashkit.Ticker(10.0)
        self.t0, self.log, self.drawn, self.name = time.monotonic(), [], 0.0, ""

    def __enter__(self) -> "View":
        if self.board:
            self.board.enter()
        return self

    def __exit__(self, *exc) -> None:
        if self.board:
            self.board.leave()

    def say(self, msg: str) -> None:
        self.log = [*self.log, msg][-200:]
        if not self.board:
            print(f"[{int(time.monotonic() - self.t0):4d}s] evidence: {msg}", file=sys.stderr, flush=True)

    def step(self, name: str, done: int, total: int, **counts) -> None:
        progress.step(name, done, total or None)
        now = time.monotonic()
        new, self.name = name != self.name, name
        text = f"{name}  {done:,}/{total:,}  " + "  ".join(f"{k} {v:,}" for k, v in counts.items())
        if not self.board:
            if new or self.ticker.due() or done == total:
                self.say(text)
            return
        if "q" in self.board.keys():
            raise KeyboardInterrupt
        if not new and done != total and now - self.drawn < 0.2:
            return
        self.drawn = now
        th, size = self.board.theme(), self.board.size()
        self.board.draw(dashkit.batch_screen(size, th, dashkit.Line(("Annotation evidence", "title")),
                                             [dashkit.progress_line(done, max(total, 1), size[0] - 5, th, text)],
                                             log=self.log, rtitle=dashkit.Line((f"{int(now - self.t0)} s", "dim")),
                                             keys=[("q", "stop")]))


def run_dir(ws: Path, value: str) -> Path:
    for p in (Path(value), ws / "out" / "runs" / value):
        if p.is_dir():
            return p.resolve()
    raise SystemExit(f"run not found: {value}")


def evidence_into(out: Path, records: list[dict], sanction_records: list[dict], repo: Path, files: list[Path],
                  workers: int, english_dir: Path, drafting: bool, seed: int, sample: int, sanctions_run: str,
                  annot_run: str, view: View) -> tuple[dict, dict]:
    spans = evidence.spans_of(records)
    law_uids = {s["uid"].split(".", 1)[0] for s in spans}
    errors: list = []
    units = evidence.Units(corpus.unit_texts(repo, None, workers, files=files, errors=errors,
                                             progress=lambda d, t: view.step("parse corpus", d, t)))
    view.say("index sanction citations and voidness sentences")
    sanctions = evidence.SanctionIndex(sanction_records)
    voids = evidence.VoidIndex(units)
    english, status = evidence_english.load(english_dir, law_uids)
    view.say(f"English text: {status['state']}")
    by_hash = {(uid, corpus.text_sha256(t)): t for uid, ts in units.texts.items() for t in ts}
    cache: dict[str, dict | None] = {}
    rows = []
    for n, span in enumerate(spans, 1):
        if span["uid"] not in cache:
            cache[span["uid"]] = evidence_english.feature(span["uid"], english)
        rows.append(evidence.row_of(span, by_hash.get((span["uid"], span["text_sha256"])), sanctions, voids, units,
                                    cache[span["uid"]], drafting))
        if n % 2000 == 0 or n == len(spans):
            view.step("features", n, len(spans))
    view.say("report and write")
    atomicio.write_jsonl(out / "evidence.jsonl", rows)
    summary = {"schema": "lawlean.annot-evidence-summary/v1", "record_schema": evidence.SCHEMA_ID,
               "rule": evidence.RULE, "inputs": {"annot_run": annot_run, "sanctions_run": sanctions_run},
               **evidence_report.build(records, rows),
               "sanction_citations": sanctions.n_citations, "cited_uids": len(sanctions.cited),
               "cited_uids_without_unit": sum(u not in units.count for u in sanctions.cited
                                              if u.split(".", 1)[0] in law_uids),
               "english": {**{k: v for k, v in status.items() if k != "files"}, "files_read": len(status["files"])},
               "drafting_candidates": sum(r.get("drafting_candidate", False) for r in rows) if drafting else None,
               "sample_seed": seed, "parse_errors": errors[:20]}
    atomicio.write_text(out / "summary.json", json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    atomicio.write_text(out / "summary.md", evidence_report.summary_md(summary))
    atomicio.write_text(out / "links_sample.tsv",
                        "\n".join(evidence_report.link_sample(sanction_records, units, seed, sample)) + "\n")
    return summary, status


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--annot", help="annotation store: an annot_import run directory or a records.jsonl file, inside the workspace")
    ap.add_argument("--sanctions", help="rule extraction run that holds sanctions.jsonl")
    ap.add_argument("--english-cache", type=Path, help="cached law.go.kr answers with the English law texts")
    ap.add_argument("--drafting-candidates", action="store_true",
                    help="also mark punished cannot-form predicates as drafting review candidates")
    ap.add_argument("--sample", type=int, default=SAMPLE, help="number of sanction links written to read by hand")
    ap.add_argument("--seed", type=int, default=SEED, help="seed of that sample")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="corpus parsing processes (1 = in this process)")
    ap.add_argument("--out-dir", type=Path, help="write the files here instead of a new run (no manifest)")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    a = ap.parse_args(argv)
    ws = runio.workspace().resolve()
    repo = ws / "data" / "legalize-kr"
    annot = Path(a.annot).resolve() if a.annot and Path(a.annot).exists() else (
        run_dir(ws, a.annot) if a.annot else store.latest_run(ws))
    if annot is None:
        raise SystemExit("no annot_import run found; give --annot")
    records_file = annot / store.RECORDS if annot.is_dir() else annot
    sanctions_dir = run_dir(ws, a.sanctions or SANCTIONS)
    sanctions_file = sanctions_dir / "sanctions.jsonl"
    english_dir = (a.english_cache or ws / "data" / "collection" / "lawgo-api").resolve()
    annot_run = annot.name if annot.is_dir() else annot.parent.name
    with View(a.plain) as view:
        view.say("read the annotation store and the sanction records")
        records = list(store.read_records(records_file))
        sanction_records = list(store.read_records(sanctions_file))
        law_uids = {r["uid"].split(".", 1)[0] for r in records}
        files = corpus.law_files(repo, law_uids)
        common = (records, sanction_records, repo, files, a.workers, english_dir, a.drafting_candidates, a.seed,
                  a.sample, sanctions_dir.name, annot_run, view)
        if a.out_dir:
            a.out_dir.mkdir(parents=True, exist_ok=True)
            summary, _ = evidence_into(a.out_dir, *common)
            where = a.out_dir
        else:
            pins = runio.pins(ws / "data", ("legalize-kr",))
            view.say("hash inputs")
            inputs = [records_file.resolve(), sanctions_file] + files
            params = {"command": "scripts/annot_evidence.py " + " ".join(sys.argv[1:] if argv is None else argv),
                      "annot": annot_run, "sanctions": sanctions_dir.name, "seed": a.seed, "sample": a.sample,
                      "drafting_candidates": a.drafting_candidates, "rule": evidence.RULE}
            with stage_run(ws, STAGE, params, inputs, pins) as sr:
                summary, status = evidence_into(sr.dir, *common)
                outputs = list(OUTPUTS)
                if status["files"]:            # the cached answers read for the English text, by hash
                    atomicio.write_text(sr.dir / "english_inputs.json",
                                        json.dumps(status["files"], indent=1) + "\n")
                    outputs.append("english_inputs.json")
                sr.artifacts += [(n, "annot") for n in outputs]
                sr.counts = {"unit": "row", "total": summary["spans"]}
            where = sr.dir
    print(where)
    print(json.dumps({"spans": summary["spans"], "coverage": summary["span_coverage"],
                      "english": summary["english"]["state"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
