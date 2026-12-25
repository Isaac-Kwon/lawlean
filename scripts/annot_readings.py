#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Check the reading table vocab/readings.tsv against the annotation store (docs/contracts/readings.md). No model is called.

  python scripts/annot_readings.py [--store RUN] [--table FILE] [--json]
  python scripts/annot_readings.py --review [--store RUN] [--out-dir DIR]
  python scripts/annot_readings.py --guide [--check]
  python scripts/annot_readings.py --label NAME [--lang en|ko]

A RUN is an annot_import run directory or a records.jsonl file; the newest successful run by default. The check fails
(exit status 1) when a label in the store has no row or more than one, or a row is malformed, and names the labels. Rows
without a label in the store are listed and are not an error. The check writes nothing. --review instead writes
readings_review.tsv, the clauses kept out of the constitutive default until decided (decisions already in
vocab/readings_review.tsv are kept), into a new run with a manifest or into --out-dir. On a terminal a dashboard is drawn
(q stops); --plain prints status lines.

The label guide (vocab/label_guide.json) explains every reading and label. --guide writes docs/labels.md and
docs/labels.ko.md from it and the reading table (--check only says whether they are current, exit 1 when not).
--label prints one entry: a reading name, a label, or codebook/label. Neither needs the annotation store.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.annot import cli, corpus, irscore_view, label_guide, readings, readings_review, record, store   # noqa: E402
from lawlean.corpus.ids import law_uid                    # noqa: E402
from lawlean.corpus.parse import parse_file               # noqa: E402
from lawlean.platform import atomicio                     # noqa: E402
from lawlean.quality import runio                         # noqa: E402

STAGE = "annot_readings"


def records_path(ws: Path, value: str | None) -> Path:
    if not value:
        run = store.latest_run(ws)
        if run is None:
            raise SystemExit("no annot_import run found; give --store")
        return run / store.RECORDS
    for p in (Path(value), ws / "out" / "runs" / value):
        if p.is_dir():
            return p.resolve() / store.RECORDS
        if p.is_file():
            return p.resolve()
    raise SystemExit(f"annotation store not found: {value}")


def review(path: Path, a, rows: list[dict], argv: list[str]) -> int:
    """readings_review.tsv from the store, keeping the decisions already in vocab/readings_review.tsv."""
    ws = runio.workspace().resolve()
    repo = ws / "data" / "legalize-kr"
    with irscore_view.View("Review list", a.plain) as view:
        view.say("read the store")
        records = list(store.read_records(path))
        table = readings.Table(rows)
        books = record.codebooks()
        wanted = [r for r in records if (table.get(*readings.label_of(r)) or {}).get("reading") in readings_review.HELD_READINGS
                  and r["codebook"] in books]
        view.say("read the texts")
        texts = corpus.unit_texts(repo, {r["uid"] for r in wanted}, workers=a.workers)
        files = corpus.law_files(repo, {r["uid"].split(".", 1)[0] for r in wanted})
        names = {}
        for f in files:
            meta = parse_file(f)["meta"]
            names[law_uid(str(meta.get("법령ID", "")).strip())] = str(meta.get("제목", "")).strip()
        view.say("apply the criterion")
        listed = readings_review.keep_decisions(readings_review.candidates(wanted, table, texts, names),
                                                readings_review.read())
        params = {"command": "scripts/annot_readings.py " + " ".join(argv), "store": path.parent.name}
        inputs = {path, a.table.resolve(), readings_review.LIST, *files}
        with cli.output(ws, STAGE, a.out_dir, params, {p for p in inputs if p.is_file()}) as out:
            atomicio.write_text(out.path("readings_review.tsv"), readings_review.dump(listed))
            out.counts = len(listed)
    print(out.dir)
    open_rows = sum(x["status"] == "needs_owner" for x in listed)
    print(json.dumps({"rows": len(listed), "needs_owner": open_rows,
                      "criteria": dict(Counter(x["criterion"] for x in listed))}))
    return 0


def show(name: str, lang: str) -> int:
    """One entry of the label guide on the terminal."""
    guide = label_guide.load()
    found = label_guide.find(guide, name)
    if not found:
        print(f"no entry {name!r}; give a reading, a label or codebook/label", file=sys.stderr)
        return 1
    names = {e["id"]: e for e in label_guide.entries(guide)}
    for e in found:
        print("\n".join(label_guide.entry_lines(e, names, lang, 1)[2:]))
    return 0


def write_guide(a) -> int:
    """docs/labels.md and docs/labels.ko.md from the guide data; --check writes nothing."""
    with irscore_view.View("Label guide", a.plain) as view:
        view.say("read the guide and the reading table")
        table = readings.load(a.table, drafts=True)
        guide = label_guide.load()
        if a.check:
            synced = label_guide.sync(label_guide.load(), table)
            bad = label_guide.problems(guide, table) + ([] if synced == guide else ["the guide does not follow the table"])
            old = label_guide.stale(guide)
        else:
            guide = label_guide.sync(guide, table)
            bad = label_guide.problems(guide, table)
            old = []
        if not bad and not a.check:
            view.say("write the documents")
            atomicio.write_text(label_guide.GUIDE, label_guide.dump(guide))
            for i, (lang, rel) in enumerate(label_guide.DOCS.items(), 1):
                atomicio.write_text(label_guide.ROOT / rel, label_guide.render(guide, lang))
                view.step("documents", i, len(label_guide.DOCS))
    for x in bad:
        print(x)
    for x in old:
        print(f"stale: {x}")
    print("FAILED" if bad or old else f"ok: {len(label_guide.entries(guide))} entries")
    return 1 if bad or old else 0


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--store", help="annotation store: an annot_import run directory or a records.jsonl file")
    ap.add_argument("--table", type=Path, default=readings.TABLE, help="reading table (default vocab/readings.tsv)")
    ap.add_argument("--json", action="store_true", help="print the whole result as JSON")
    ap.add_argument("--review", action="store_true", help="write the review list of clauses kept out of the constitutive default")
    ap.add_argument("--out-dir", type=Path, help="with --review: write the list here instead of a new run (no manifest)")
    ap.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="corpus parsing processes (1 = in this process)")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the screen")
    ap.add_argument("--guide", action="store_true", help="write docs/labels.md and docs/labels.ko.md from the label guide")
    ap.add_argument("--check", action="store_true", help="with --guide: write nothing, fail when a document is stale")
    ap.add_argument("--label", help="print one entry of the label guide (a reading, a label or codebook/label)")
    ap.add_argument("--lang", choices=("en", "ko"), default="en", help="language of --label")
    a = ap.parse_args(argv)
    if a.label:
        return show(a.label, a.lang)
    if a.guide:
        return write_guide(a)
    path = records_path(runio.workspace().resolve(), a.store)
    try:
        rows = readings.read_rows(a.table)
    except (OSError, readings.TableError) as e:
        print(e, file=sys.stderr)
        return 1
    if a.review:
        return review(path, a, rows, sys.argv[1:] if argv is None else argv)
    with irscore_view.View("Reading table check", a.plain) as view:
        view.say("count the store")
        with path.open(encoding="utf-8") as fh:
            total = sum(1 for ln in fh if ln.strip())

        def records():
            for n, r in enumerate(store.read_records(path), 1):
                if n % 2000 == 0 or n == total:
                    view.step("read records", n, total)
                yield r
        res = readings.check(rows, records())
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        print(f"rows {res['rows']} (draft {res['draft_rows']}), labels in the store {res['store_labels']}")
        for s, v in res["sources"].items():
            print(f"  {s}: {v['records']} records, {v['labels']} labels, {v['records_none']} records on a row without reading")
        for title, key in (("labels without a row", "missing"), ("labels with several rows", "repeated"),
                           ("malformed rows", "malformed"), ("rows without a label in the store (not an error)", "unused_rows")):
            print(f"{title}: {len(res[key])}" + "".join(f"\n  {x}" for x in res[key]))
        print("ok" if res["ok"] else "FAILED")
    return 0 if res["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
