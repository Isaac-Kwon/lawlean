# SPDX-License-Identifier: Apache-2.0
"""Shared plumbing of the parsing-only analyses: inputs, in-force split, tables, seeded sampling, run lifecycle."""
from __future__ import annotations

import json
import random
import statistics
from collections import defaultdict, deque
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable, Iterator

from lawlean.platform import pins as pins_mod
from lawlean.platform import progress as prog
from lawlean.quality import runio
from lawlean.quality.stagerun import stage_run

LATER = "not_yet_in_force"
IN_FORCE = "in_force"
SAMPLE_N = 30
PROGRESS_EVERY = 100_000      # rows between two progress calls of a reading loop (a test sets it to 1)


def pinned_at() -> str:
    return pins_mod.pinned_at()


def resolve_run(arg: str | Path, ws: Path) -> Path:
    """A run id under out/runs, or a directory."""
    p = Path(arg)
    if p.is_dir():
        return p.resolve()
    q = ws / "out" / "runs" / str(arg)
    if q.is_dir():
        return q
    raise FileNotFoundError(f"run not found: {arg}")


def run_id_of(p: Path) -> str | None:
    for q in (p, *p.parents):
        if q.parent.name == "runs":
            return q.name
    return None


def jsonl(path: Path) -> Iterator[dict]:
    with path.open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def load_laws(graph: Path) -> dict[str, dict]:
    """uid -> law record with the added fields `ministry` (first ministry or '') and `status_at_pin`."""
    at = pinned_at()
    out = {}
    for d in jsonl(graph / "laws.jsonl"):
        d["ministry"] = (d.get("ministries") or [""])[0]
        d["force"] = IN_FORCE if (d.get("effective") or "") <= at else LATER
        out[d["uid"]] = d
    return out


def article_of(uid: str) -> str:
    """L010719.A3_2.P1.I2 -> L010719.A3_2"""
    parts = uid.split(".")
    return ".".join(parts[:2])


def law_of(uid: str) -> str:
    return uid.split(".", 1)[0]


def describe(xs: list[float]) -> dict:
    if not xs:
        return {"n": 0}
    s = sorted(xs)
    q = lambda f: s[min(len(s) - 1, int(f * (len(s) - 1) + 0.5))]
    return {"n": len(s), "mean": round(statistics.fmean(s), 4), "p50": q(0.5), "p90": q(0.9), "p99": q(0.99), "max": s[-1]}


def cell(v) -> str:
    if v is None:
        return ""
    if isinstance(v, float):
        return f"{v:.6g}"
    return str(v).replace("\t", " ").replace("\r", " ").replace("\n", " ")


def write_tsv(path: Path, columns: list[str], rows: Iterable[dict]) -> int:
    n = 0
    with path.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("\t".join(columns) + "\n")
        for r in rows:
            fh.write("\t".join(cell(r.get(c)) for c in columns) + "\n")
            n += 1
    return n


def read_tsv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        head = fh.readline().rstrip("\n").split("\t")
        return [dict(zip(head, line.rstrip("\n").split("\t"))) for line in fh if line.strip()]


def write_json(path: Path, doc) -> None:
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def split_stats(rows: list[dict], key: str, value) -> dict:
    """describe() of value(row) per force status (in force at the pin / not yet)."""
    by = defaultdict(list)
    for r in rows:
        by[r["force"]].append(value(r))
    return {k: describe(by.get(k, [])) for k in (IN_FORCE, LATER)}


def sample_rows(rows: list, key: str, seed: int, n: int = SAMPLE_N) -> list:
    """Seeded sample of n rows, independent of input order (sorted by `key` first)."""
    rows = sorted(rows, key=lambda r: r[key])
    rng = random.Random(seed)
    return rows if len(rows) <= n else sorted(rng.sample(rows, n), key=lambda r: r[key])


def merge_judgements(samples: list[dict], judged: dict | None, group: str) -> list[dict]:
    """Add `verdict` and `reason` from a judgement file {"rows": {"<group>|<key>": {verdict, reason}}}."""
    j = (judged or {}).get("rows", {})
    out = []
    for s in samples:
        e = j.get(f"{group}|{s['key']}", {})
        out.append({**s, "group": group, "verdict": e.get("verdict", ""), "reason": e.get("reason", "")})
    return out


PRECISION_CLASS = {"candidate": "correct", "correct": "correct", "benign": "partly", "partly": "partly"}


def precision(judged_by_group: dict, judged_file: dict | None) -> dict:
    """Precision record of the judged samples: sample_n (judged rows), correct (candidate/correct: the item holds as flagged),
    partly (benign: a true detection with nothing to review), wrong (every other verdict), judged_by, date; by_group as well."""
    tot = {"sample_n": 0, "correct": 0, "partly": 0, "wrong": 0}
    by = {}
    for g, c in sorted((judged_by_group or {}).items()):
        row = {"sample_n": 0, "correct": 0, "partly": 0, "wrong": 0}
        for v, n in c.items():
            if v == "unjudged":
                continue
            row["sample_n"] += n
            row[PRECISION_CLASS.get(v, "wrong")] += n
        by[g] = row
        for k in tot:
            tot[k] += row[k]
    j = judged_file or {}
    return {**tot, "judged_by": f"{j.get('made_by', '')} ({j.get('model', '')})".strip(), "date": j.get("date", ""), "by_group": by}


def judged_counts(rows: list[dict]) -> dict:
    c: dict = defaultdict(lambda: defaultdict(int))
    for r in rows:
        c[r["group"]][r["verdict"] or "unjudged"] += 1
    return {g: dict(v) for g, v in c.items()}


class Ctx:
    """What a survey function receives: input directories, seed, a progress callback, the pin date.

    `progress(phase, done, total, item=..., counts=...)` is the one call of a step: it feeds the status line callback, the
    structured progress of the job (`lawlean.platform.progress`, a no-op outside a job) and the live peek (the recent
    `item`s and the counts, at most every PEEK_EVERY seconds; the shared helper caps rows, columns and bytes). It also
    records the phases in order, which become the steps of view.json."""

    def __init__(self, graph: Path, analyses: Path | None, rules: Path | None, seed: int, judged: dict | None,
                 progress=None, legal: Path | None = None) -> None:
        self.graph, self.analyses, self.rules, self.legal = graph, analyses, rules, legal
        self.seed, self.judged = seed, judged
        self.pinned_at = pinned_at()
        self._progress = progress or (lambda phase, done=0, total=0: None)
        self.phases: dict[str, dict] = {}
        self._phase = None
        self._recent: deque = deque(maxlen=prog.PEEK_ROWS)

    def progress(self, phase: str, done: int = 0, total: int = 0, item=None, counts: dict | None = None,
                 sample: tuple | None = None) -> None:
        self._progress(phase, done, total)
        if phase != self._phase:
            self._phase = phase
            self._recent.clear()
            prog.phase(phase, total=total or None, unit="item")
            self.phases.setdefault(phase, {"done": 0, "total": 0})
        st = self.phases[phase]
        st["done"], st["total"] = max(done, st["done"]), max(total, st["total"])
        prog.update(done=done, total=total or None)
        if item is not None:
            self._recent.append((done, str(item)))
            if sample:                                           # (input, output) excerpts for the Live I/O tab
                prog.sample(str(item), str(sample[0]), str(sample[1]))
        prog.panel(phase, {"done": done, **({"total": total} if total else {}), **(counts or {})},
                   [f"item: {item}"] if item is not None else [])       # the stage region: per-family counts come in `counts`
        if prog.peek_due():
            prog.peek(["#", "item"], [[n, i] for n, i in self._recent],
                      {"done": done, **({"total": total} if total else {}), **(counts or {})}, title=phase)


class Life:
    """The output side of a survey run: `dir`, `out(name, artifact)` (registers a file) and `counts`."""

    def __init__(self, dir: Path, sr=None) -> None:
        self.dir, self.sr, self.counts, self.descriptions, self.precision = dir, sr, {}, {}, None

    def out(self, name: str, artifact: str = "survey") -> Path:
        return self.sr.output(name, artifact) if self.sr else self.dir / name

    def write_view(self, stage: str, title: str, summary: str = "", labels: tuple[str, ...] = ("review_candidates", "rule_based"),
                   phases: dict | None = None) -> None:
        """view.json of the run (docs/contracts/view.md): a step per phase `phases` (Ctx.phases) names, the files as outputs,
        the counts, the judged precision and a table view per result file with Korean and English column labels (viewspec)."""
        from lawlean.platform import view
        from . import viewspec
        viewspec.build(self.dir, stage, title, self.counts, self.descriptions, self.precision, phases or {}, summary, labels)
        if self.sr:
            self.sr.artifacts.append((view.FILE, "view"))


@contextmanager
def lifecycle(stage: str, params: dict, inputs: list[Path], out: Path | None) -> Iterator[Life]:
    """With `out` the files go there (a platform tool run) and survey_manifest.json lists every input with its
    sha256; otherwise a run directory with manifest.json is made under out/runs."""
    ws = runio.workspace()
    pins = runio.pins(ws / "data", ("legalize-kr",))
    if out is not None:
        out.mkdir(parents=True, exist_ok=True)
        life = Life(out)
        yield life
        doc = {"schema": "lawlean.survey-manifest/v1", "stage": stage, "params": params, "counts": life.counts, "count_descriptions": life.descriptions, "precision": life.precision,
               "corpus_pins": {n: c["pin"] for n, c in pins.items()},
               "inputs": [{"run": run_id_of(p), "file": p.name, "sha256": runio.sha256(p)} for p in inputs],
               "outputs": [{"file": p.name, "sha256": runio.sha256(p)} for p in sorted(out.iterdir())
                           if p.is_file() and p.name != "survey_manifest.json"]}
        write_json(out / "survey_manifest.json", doc)
        return
    with stage_run(ws, stage, params, inputs, pins) as sr:
        life = Life(sr.dir, sr)
        yield life
        write_json(life.out("counts.json"), {**life.counts, "descriptions": life.descriptions, **({"precision": life.precision} if life.precision else {})})  # the manifest schema allows only unit/total/ok in counts
        sr.counts = {"unit": "row", "total": int(next(iter(life.counts.values()), 0))}
