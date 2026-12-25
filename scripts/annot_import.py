#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""NM1: import the label studies into the span-keyed annotation store (docs/contracts/annot.md). No model is called.

  python scripts/annot_import.py [--study RUN] [--agree RUN] [--other RUN] [--modal-labels RUN] [--workers N] [--out-dir DIR]

A RUN is a run id under out/runs or a directory; each defaults to the run of the label study it names (see the constants). Writes records.jsonl, unmatched.jsonl (ambiguous and unmatched lines with
a reason), summary.json, summary.md and check_sample.tsv (a seeded sample of matches to read against the text). Without
--out-dir a run is made under out/runs with a manifest (inputs by sha256, corpus pin, code commit, command). On a terminal
a dashboard is drawn (q stops); --plain prints status lines. Label files and earlier runs are only read.
"""
from __future__ import annotations

import argparse
import json
import os
import random
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.annot import corpus, importers, record, store            # noqa: E402
from lawlean.platform import atomicio, dashkit, progress              # noqa: E402
from lawlean.quality import runio                                     # noqa: E402
from lawlean.quality.stagerun import stage_run                        # noqa: E402

STAGE = store.STAGE
STUDY = "20261222-132046-cannot_study-2c92"
AGREE = "20261222-135225-cannot_agree-0d2f"
OTHER = "20261222-140607-cannot_other-4cd0"
MODAL = "20261222-150659-modal_label-1d65"
SEED = 20261225
SAMPLE_TEXT, SAMPLE_OFFSET = 30, 10     # check sample: located by the clause text / by the extraction offset


class View:
    """Dashboard on a terminal, status lines otherwise; the job view gets the same phases."""

    def __init__(self, plain: bool) -> None:
        self.board = dashkit.Dashboard() if dashkit.use_tui(plain) else None
        self.ticker = dashkit.Ticker(10.0)
        self.t0, self.log, self.drawn = time.monotonic(), [], 0.0
        self.name = ""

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
            print(f"[{int(time.monotonic() - self.t0):4d}s] annot: {msg}", file=sys.stderr, flush=True)

    def step(self, name: str, done: int, total: int, **counts) -> None:
        progress.step(name, done, total or None)
        now = time.monotonic()
        new, self.name = name != self.name, name
        if not self.board:
            if new or self.ticker.due() or done == total:
                self.say(f"{name} {done:,}/{total:,} " + " ".join(f"{k} {v:,}" for k, v in counts.items()))
            return
        if "q" in self.board.keys():
            raise KeyboardInterrupt
        if not new and done != total and now - self.drawn < 0.2:
            return
        self.drawn = now
        th, size = self.board.theme(), self.board.size()
        text = f"{name}  {done:,}/{total:,}  " + "  ".join(f"{k} {v:,}" for k, v in counts.items())
        self.board.draw(dashkit.batch_screen(size, th, dashkit.Line(("Annotation import (NM1)", "title")),
                                             [dashkit.progress_line(done, max(total, 1), size[0] - 5, th, text)],
                                             log=self.log, rtitle=dashkit.Line((f"{int(now - self.t0)} s", "dim")),
                                             keys=[("q", "stop")]))


def run_dir(ws: Path, value: str) -> Path:
    for p in (Path(value), ws / "out" / "runs" / value):
        if p.is_dir():
            return p.resolve()
    raise SystemExit(f"run not found: {value}")


def check_sample(records: list[dict], texts: dict, seed: int) -> list[str]:
    """Seeded sample of matches, each sentence with the located span in ⟦ ⟧, to be read against the label."""
    rng = random.Random(seed)
    rows = sorted(records, key=lambda r: r["id"])
    by_text = [r for r in rows if r["match"]["method"].startswith("sentence_ending")]
    by_offset = [r for r in rows if r["match"]["method"] == "extraction_offset"]
    out = ["id\tuid\tmethod\tsense\tsentence_with_span"]
    for pool, n in ((by_text, SAMPLE_TEXT), (by_offset, SAMPLE_OFFSET)):
        for r in rng.sample(pool, min(n, len(pool))):
            t, (a, b) = corpus.text_of(r, texts), r["sentence_span"]
            s = f"{t[a:r['start']]}⟦{t[r['start']:r['end']]}⟧{t[r['end']:b]}".replace("\t", " ").replace("\n", " ")
            out.append(f"{r['id']}\t{r['uid']}\t{r['match']['method']}\t{r['facets']['sense']}\t{s}")
    return out


def import_into(out: Path, ws: Path, src, repo: Path, files: list[Path], workers: int, view: View) -> dict:
    uids = {i.uid for i in src.items if i.uid}
    errors: list = []
    texts = corpus.unit_texts(repo, uids, workers, files=files, errors=errors,
                              progress=lambda d, t: view.step("parse corpus", d, t))
    view.say(f"{len(texts):,}/{len(uids):,} units found, {len(errors)} files not parsed")
    records, unmatched = [], []
    for n, item in enumerate(src.items, 1):
        rec, miss = importers.build(item, texts)
        (records if rec else unmatched).append(rec or miss)
        if n % 500 == 0 or n == len(src.items):
            view.step("locate", n, len(src.items), matched=len(records), other=len(unmatched))
    records.sort(key=lambda r: (r["uid"], r["start"], r["end"], r["id"]))
    unmatched.sort(key=lambda r: (r["source"], r["id"]))
    view.say("validate and write")
    store.write_records(out / store.RECORDS, records)
    atomicio.write_jsonl(out / "unmatched.jsonl", unmatched)
    keys = {}
    for r in records:
        keys[record.key_of(r)] = keys.get(record.key_of(r), 0) + 1
    summary = {
        "schema": "lawlean.annot-import/v1", "record_schema": record.SCHEMA_ID, "records": len(records), "spans": len(keys),
        "spans_labelled_twice": sum(1 for v in keys.values() if v > 1), "not_located": len(unmatched),
        "sources": importers.summarise(records, unmatched, src.non_label_lines),
        "parse_errors": errors[:20], "check_sample_seed": SEED,
        "label_inputs": {p.resolve().relative_to(ws).as_posix(): runio.sha256(p) for p in sorted(src.files)
                         if p.resolve().is_relative_to(ws)},
    }
    atomicio.write_text(out / "summary.json", json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
    atomicio.write_text(out / "summary.md", importers.summary_md(summary))
    atomicio.write_text(out / "check_sample.tsv", "\n".join(check_sample(records, texts, SEED)) + "\n")
    return summary


OUTPUTS = (store.RECORDS, "unmatched.jsonl", "summary.json", "summary.md", "check_sample.tsv")


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--study", help="the cannot-form study run (hits, packets, labels)")
    ap.add_argument("--agree", help="the second labelling run of that study")
    ap.add_argument("--other", help="the run that sub-classified the label 'other'")
    ap.add_argument("--modal-labels", help="the sense labelling run of the modal study")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="corpus parsing processes (1 = in this process)")
    ap.add_argument("--out-dir", type=Path, help="write the files here instead of a new run (no manifest)")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    a = ap.parse_args(argv)
    ws = runio.workspace().resolve()
    repo = ws / "data" / "legalize-kr"
    runs_given = [run_dir(ws, v) for v in (a.study or STUDY, a.agree or AGREE, a.other or OTHER, a.modal_labels or MODAL)]
    with View(a.plain) as view:
        view.say("read the label sources")
        src = importers.read_sources(ws, ROOT, *runs_given)
        view.say(f"{len(src.items):,} label lines")
        files = corpus.law_files(repo, {i.uid.split(".", 1)[0] for i in src.items if i.uid})
        if a.out_dir:
            a.out_dir.mkdir(parents=True, exist_ok=True)
            summary = import_into(a.out_dir, ws, src, repo, files, a.workers, view)
            where = a.out_dir
        else:
            pins = runio.pins(ws / "data", ("legalize-kr",))
            view.say("hash inputs")
            inputs = sorted(p.resolve() for p in src.files if p.resolve().is_relative_to(ws)) + files
            params = {"command": "scripts/annot_import.py " + " ".join(sys.argv[1:] if argv is None else argv),
                      "study": runs_given[0].name, "agree": runs_given[1].name, "other": runs_given[2].name,
                      "modal_labels": runs_given[3].name, "seed": SEED}
            with stage_run(ws, STAGE, params, inputs, pins) as sr:
                summary = import_into(sr.dir, ws, src, repo, files, a.workers, view)
                sr.artifacts += [(n, "annot") for n in OUTPUTS]
                sr.counts = {"unit": "row", "total": summary["records"] + summary["not_located"]}
            where = sr.dir
    print(where)
    print(json.dumps({k: {x: v[x] for x in ("total", "matched", "ambiguous", "unmatched")} for k, v in summary["sources"].items()}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
