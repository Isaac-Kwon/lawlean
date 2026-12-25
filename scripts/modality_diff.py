#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""NM3: what the modality detector says on every clause of the pinned corpus, and the difference between two such runs.

  python scripts/modality_diff.py snapshot [--limit N] [--workers N] [--out-dir DIR]
  python scripts/modality_diff.py score --store PATH [--workers N] [--out-dir DIR]
  python scripts/modality_diff.py diff --before RUN_DIR --after RUN_DIR [--seed S] [--per-change N] [--out-dir DIR]

`snapshot` walks the pinned legalize-kr text once with the two clause splitters of the harness and records the class every
clause gets on each path: `decompose.jsonl.gz` (the clauses of `nlp.decompose`: its own class, the class `nlp.actions.lemma`
gives, action and verb, and the class of the modal study) and `kiwi.jsonl.gz` (the clauses of `nlp.clauses.analyze`, and per
unit the ending class the structure baseline reads). `diff` compares two snapshots field by field: `transitions.tsv`
(count of changed clauses per path and old/new class, with example unit ids), `changes.jsonl.gz` and `sample.tsv`
(a seeded sample of distinct changed clauses per transition, to be read). `score` gives the agreement of the detector with
the labels of an annotation store, per tier and label source (lawlean/nlp/modality_score.py). No model is called.
"""
from __future__ import annotations

import argparse
import difflib
import gzip
import json
import os
import random
import sys
import time
from collections import Counter, defaultdict
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.corpus.parse import parse_file                            # noqa: E402
from lawlean.platform import dashkit, progress as job_progress          # noqa: E402
from lawlean.quality import runio                                      # noqa: E402
from lawlean.quality.stagerun import stage_run                         # noqa: E402
from lawlean.survey import common                                      # noqa: E402
from lawlean.survey.cannot import extract as cx, run as hs1            # noqa: E402

STAGE = "modality_diff"
SEED = 20261225


class Board:
    """Progress: the shared dashboard on a terminal, status lines otherwise."""

    def __init__(self, title: str, total: int, plain: bool) -> None:
        self.title, self.total, self.t0 = title, total, time.monotonic()
        self.board = dashkit.Dashboard() if dashkit.use_tui(plain) else None
        self.ticker = dashkit.Ticker(0.3 if self.board else 15.0)

    def __enter__(self) -> "Board":
        if self.board:
            self.board.enter()
        return self

    def __exit__(self, *exc) -> None:
        if self.board:
            self.board.leave()

    def step(self, done: int, note: str = "") -> None:
        if done < self.total and not self.ticker.due():
            return
        job_progress.step(self.title, done, self.total, unit="item")
        spent = time.monotonic() - self.t0
        status = f"{self.title}: {done}/{self.total}, {dashkit.dur(spent)} spent, {dashkit.dur(spent / max(1, done) * (self.total - done))} left {note}"
        if not self.board:
            print(status, file=sys.stderr, flush=True)
            return
        if "q" in self.board.keys():
            raise KeyboardInterrupt
        width = self.board.size()[0]
        self.board.draw([dashkit.cut(f"NM3 modality {self.title} (q stops)", width), "",
                         f"[{'#' * (40 * done // max(1, self.total)):<40}] {100 * done // max(1, self.total)}%",
                         dashkit.cut(status, width)])


# ---------- snapshot ----------

def _unit_rows(text: str):
    """The clause rows of one unit text on both paths."""
    from lawlean.nlp import actions, clauses
    from lawlean.nlp.decompose import decompose
    from lawlean.survey.modal import extract
    from lawlean.survey.structure import baseline
    dec = []
    if text and text.strip():
        for off, sent in extract.split_provisos(extract.merge_paren_splits(cx.split_sentences(text))):
            sent = extract.strip_heading(sent)
            if not sent or extract.is_amendment(sent):
                continue
            try:
                cs = decompose(sent)
            except Exception:  # noqa: BLE001 - a sentence the splitter cannot read yields no clause
                continue
            for c in cs:
                t = c["text"]
                lm = actions.lemma(t)
                cl = extract.classify(t)
                dec.append([off, t, c["mod"], lm[2] if lm else "", lm[0] if lm else "", lm[1] if lm else "", cl[0], cl[1], cl[2]])
    cls = clauses.analyze(text) if text and text.strip() else []
    kiwi = [[c["s"], c["kind"], c["conj"], c["proviso"], c["modality"], c["mod_shared"], c["text"]] for c in cls]
    end = baseline.split_unit(text) if cls else {}
    return dec, kiwi, [end.get("ending", ""), end.get("proviso_ending", "")]


def _scan_file(args: tuple[str, str]):
    path, pin_date = args
    f = Path(path)
    rows: list[tuple[str, list, list, list]] = []
    try:
        doc = parse_file(f)
        got: list = []

        def hits(text: str):
            got.append(_unit_rows(text))
            yield {"offset": len(got) - 1}

        for h in hs1.scan_doc(doc, f.stem, pin_date, hits, lambda h: ""):
            dec, kiwi, end = got[h["offset"]]
            rows.append((h["uid"], dec, kiwi, end))
    except Exception as e:  # noqa: BLE001
        return rows, f"{path}: {type(e).__name__}: {e}"
    return rows, ""


def snapshot(a, ws: Path) -> int:
    repo = ws / "data" / "legalize-kr"
    pin_date = common.pinned_at()
    files = sorted((repo / "kr").glob("*/*.md"))
    if a.limit:
        files = files[: a.limit]
    params = {"command": f"scripts/modality_diff.py snapshot --workers {a.workers}" + (f" --limit {a.limit}" if a.limit else ""),
              "limit": a.limit, "pin_date": pin_date}

    def work(out: Path) -> dict:
        n = Counter()
        errors = []
        jobs = [(str(f), pin_date) for f in files]
        with gzip.open(out / "decompose.jsonl.gz", "wt", encoding="utf-8", newline="\n", compresslevel=3) as d, \
                gzip.open(out / "kiwi.jsonl.gz", "wt", encoding="utf-8", newline="\n", compresslevel=3) as k, \
                ProcessPoolExecutor(max_workers=a.workers) as ex, Board("snapshot", len(jobs), a.plain) as board:
            for i, (rows, err) in enumerate(ex.map(_scan_file, jobs, chunksize=2), 1):
                if err:
                    errors.append(err)
                for uid, dec, kiwi, end in rows:
                    n["units"] += 1
                    n["decompose_clauses"] += len(dec)
                    n["kiwi_clauses"] += len(kiwi)
                    d.write(json.dumps([uid, dec], ensure_ascii=False) + "\n")
                    k.write(json.dumps([uid, end, kiwi], ensure_ascii=False) + "\n")
                board.step(i, f"{n['units']} units")
        common.write_json(out / "summary.json", {"files": len(files), "errors": errors, **n})
        return {"unit": "row", "total": n["decompose_clauses"] + n["kiwi_clauses"]}

    return _run(a, ws, params, files, work, [("decompose.jsonl.gz", "survey"), ("kiwi.jsonl.gz", "survey"), ("summary.json", "summary")])


# ---------- diff ----------

def _lines(path: Path):
    with gzip.open(path, "rt", encoding="utf-8") as fh:
        for ln in fh:
            yield json.loads(ln)


def _pairs(before: Path, after: Path, name: str):
    x, y = _lines(before / name), _lines(after / name)
    for p in x:
        q = next(y)
        # the number of clauses of a unit may differ where the splitter changed; changed_rows aligns them
        if p[0] != q[0] or name != "decompose.jsonl.gz" and len(p[-1]) != len(q[-1]):
            raise SystemExit(f"{name}: the snapshots do not align at {p[0]} / {q[0]}")
        yield p, q
    if next(y, None) is not None:
        raise SystemExit(f"{name}: the second snapshot is longer")


def changed_rows(before: Path, after: Path):
    """(path, uid, clause text, old, new) of every clause field that differs. `path` names the caller-visible field."""
    for p, q in _pairs(before, after, "decompose.jsonl.gz"):
        # where the splitter itself changed, clauses of equal text are still compared field by field, and each
        # differing stretch is one "decompose.split" change (the old clause texts joined, the number before and after)
        match = difflib.SequenceMatcher(None, [r[1] for r in p[1]], [s[1] for s in q[1]], autojunk=False)
        same = []
        for tag, i1, i2, j1, j2 in match.get_opcodes():
            if tag == "equal":
                same += zip(p[1][i1:i2], q[1][j1:j2])
            else:
                yield ("decompose.split", p[0], " | ".join(r[1] for r in (p[1][i1:i2] or q[1][j1:j2])),
                       str(i2 - i1), str(j2 - j1))
        for r, s in same:
            for path, i in (("decompose.mod", 2), ("lemma.modality", 3), ("modal_study.class", 6)):
                if r[i] != s[i]:
                    yield path, p[0], r[1], r[i], s[i]
            if (r[4], r[5]) != (s[4], s[5]):
                yield "lemma.verb", p[0], r[1], f"{r[4]}/{r[5]}", f"{s[4]}/{s[5]}"
            if (r[7], r[8]) != (s[7], s[8]):
                yield "modal_study.verb", p[0], r[1], f"{r[7]}/{r[8]}", f"{s[7]}/{s[8]}"
    for p, q in _pairs(before, after, "kiwi.jsonl.gz"):
        for r, s in zip(p[2], q[2]):
            if r[6] != s[6]:
                raise SystemExit(f"kiwi text differs at {p[0]}")
            if r[4] != s[4]:
                yield "clauses.modality", p[0], r[6], r[4], s[4]
        for path, i in (("xk8.ending", 0), ("xk8.proviso_ending", 1)):
            if p[1][i] != q[1][i]:
                text = next((c[6] for c in reversed(q[2]) if c[1] == "main"), q[2][-1][6] if q[2] else "")
                yield path, p[0], text, p[1][i], q[1][i]


def diff(a, ws: Path) -> int:
    params = {"command": f"scripts/modality_diff.py diff --before {a.before.name} --after {a.after.name} --seed {a.seed} --per-change {a.per_change}",
              "seed": a.seed, "before": a.before.name, "after": a.after.name}
    if a.replaces:
        params["replaces"] = a.replaces          # that run is superseded by this one; it is not edited
    inputs = [d / n for d in (a.before, a.after) for n in ("decompose.jsonl.gz", "kiwi.jsonl.gz")]

    def work(out: Path) -> dict:
        count: Counter = Counter()
        texts: dict[tuple, dict[str, str]] = defaultdict(dict)
        with gzip.open(out / "changes.jsonl.gz", "wt", encoding="utf-8", newline="\n", compresslevel=3) as fh:
            for path, uid, text, old, new in changed_rows(a.before, a.after):
                key = (path, "*" if path.endswith("verb") else old, "*" if path.endswith("verb") else new)
                count[key] += 1
                texts[key].setdefault(text, f"{uid}\t{old}\t{new}" if path.endswith("verb") else uid)
                fh.write(json.dumps({"path": path, "uid": uid, "old": old, "new": new, "text": text}, ensure_ascii=False) + "\n")
        trans, samples = [], []
        for key in sorted(count, key=lambda k: (k[0], -count[k], k)):
            path, old, new = key
            trans.append({"path": path, "old": old, "new": new, "n": count[key], "distinct_texts": len(texts[key]),
                          "examples": " ".join(v.split("\t")[0] for v in list(texts[key].values())[:3])})
            pool = sorted(texts[key])
            for t in random.Random(f"{a.seed}|{'|'.join(key)}").sample(pool, min(a.per_change, len(pool))):
                samples.append({"path": path, "old": old, "new": new, "where": texts[key][t].replace("\t", " "), "text": t})
        common.write_tsv(out / "transitions.tsv", ["path", "old", "new", "n", "distinct_texts", "examples"], trans)
        common.write_tsv(out / "sample.tsv", ["path", "old", "new", "where", "text"], samples)
        for r in trans:
            print(f"{r['path']:20} {r['old']:>14} -> {r['new']:<14} {r['n']}", file=sys.stderr)
        return {"unit": "row", "total": sum(count.values())}

    return _run(a, ws, params, inputs, work, [("changes.jsonl.gz", "survey"), ("transitions.tsv", "survey"), ("sample.tsv", "survey")])


# ---------- score ----------

def score(a, ws: Path) -> int:
    from lawlean.annot import corpus, store
    from lawlean.nlp import modality_score
    records_file = a.store / store.RECORDS if a.store.is_dir() else a.store
    recs = modality_score.records(records_file)
    wanted = {r["uid"] for r in recs if modality_score.verdict(r)[0]}
    pin_date = common.pinned_at()
    repo = ws / "data" / "legalize-kr"
    files = corpus.law_files(repo, {u.split(".", 1)[0] for u in wanted})
    params = {"command": f"scripts/modality_diff.py score --store {a.store.name}", "store": a.store.name, "records": len(recs),
              "pin_date": pin_date}
    if a.replaces:
        params["replaces"] = a.replaces          # that run is superseded by this one; it is not edited

    def work(out: Path) -> dict:
        with Board("score: corpus", len(files), a.plain) as board:
            texts = corpus.unit_texts(repo, wanted, workers=a.workers, pin_date=pin_date, files=files,
                                      progress=lambda i, n: board.step(i))
        with Board("score: records", len(recs), a.plain) as board:
            res = modality_score.score(recs, texts, progress=lambda i, n: board.step(i))
        common.write_tsv(out / "score.tsv", list(modality_score.COLUMNS), res["rows"])
        common.write_json(out / "summary.json", {"note": modality_score.NOTE, "store": a.store.name, "records": len(recs),
                                                 "scored": res["scored"], "not_scorable": res["not_scorable"]})
        print(modality_score.NOTE, file=sys.stderr)
        for r in res["rows"]:
            print(" ".join(str(r[c]) for c in modality_score.COLUMNS), file=sys.stderr)
        return {"unit": "row", "total": res["scored"]}

    return _run(a, ws, params, [records_file] + files, work, [("score.tsv", "survey"), ("summary.json", "summary")])


def _run(a, ws: Path, params: dict, inputs: list[Path], work, outputs: list[tuple[str, str]]) -> int:
    if a.out_dir:
        a.out_dir.mkdir(parents=True, exist_ok=True)
        print(json.dumps(work(a.out_dir), ensure_ascii=False))
        print(a.out_dir)
        return 0
    with stage_run(ws, STAGE, params, inputs, runio.pins(ws / "data", ("legalize-kr",))) as sr:
        sr.counts = work(sr.dir)
        sr.artifacts += outputs
    print(sr.dir)
    print(json.dumps(sr.counts, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("snapshot", help="record the class of every clause of the pinned corpus")
    s.add_argument("--limit", type=int, help="read only the first N law files (trial)")
    s.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="scan processes")
    d = sub.add_parser("diff", help="compare two snapshot runs")
    d.add_argument("--before", type=Path, required=True, help="snapshot run directory before the change")
    d.add_argument("--after", type=Path, required=True, help="snapshot run directory after the change")
    d.add_argument("--seed", type=int, default=SEED, help="sampling seed")
    d.add_argument("--per-change", type=int, default=40, help="distinct clauses sampled per changed class pair")
    c = sub.add_parser("score", help="agreement of the detector with the labels of an annotation store, per tier and source")
    c.add_argument("--store", type=Path, required=True, help="annotation store: an annot_import run directory or a records.jsonl file, inside the workspace")
    c.add_argument("--workers", type=int, default=min(8, os.cpu_count() or 1), help="scan processes")
    d.add_argument("--replaces", metavar="RUN_ID", help="run id of an earlier diff this run supersedes (recorded in the manifest params)")
    c.add_argument("--replaces", metavar="RUN_ID", help="run id of an earlier score this run supersedes (recorded in the manifest params)")
    for p in (s, d, c):
        p.add_argument("--out-dir", type=Path, help="write the files here instead of a new run (trial, no manifest)")
        p.add_argument("--plain", "--no-tui", action="store_true", help="status lines instead of the progress screen")
    return ap


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    ws = runio.workspace()
    return {"snapshot": snapshot, "diff": diff, "score": score}[a.cmd](a, ws)


if __name__ == "__main__":
    sys.exit(main())
