"""Shared plumbing of the parsing-only analyses: inputs, in-force split, tables, seeded sampling, run lifecycle."""
from __future__ import annotations

import json
import random
import statistics
from collections import defaultdict
from contextlib import contextmanager
from pathlib import Path
from typing import Iterable, Iterator

from lawlean.platform import pins as pins_mod
from lawlean.quality import runio
from lawlean.quality.stagerun import stage_run

LATER = "not_yet_in_force"
IN_FORCE = "in_force"
SAMPLE_N = 30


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


def judged_counts(rows: list[dict]) -> dict:
    c: dict = defaultdict(lambda: defaultdict(int))
    for r in rows:
        c[r["group"]][r["verdict"] or "unjudged"] += 1
    return {g: dict(v) for g, v in c.items()}


class Ctx:
    """What a survey function receives: input directories, seed, a progress callback, the pin date."""

    def __init__(self, graph: Path, analyses: Path | None, rules: Path | None, seed: int, judged: dict | None,
                 progress=None, legal: Path | None = None) -> None:
        self.graph, self.analyses, self.rules, self.legal = graph, analyses, rules, legal
        self.seed, self.judged = seed, judged
        self.pinned_at = pinned_at()
        self._progress = progress or (lambda phase, done=0, total=0: None)

    def progress(self, phase: str, done: int = 0, total: int = 0) -> None:
        self._progress(phase, done, total)


class Life:
    """The output side of a survey run: `dir`, `out(name, artifact)` (registers a file) and `counts`."""

    def __init__(self, dir: Path, sr=None) -> None:
        self.dir, self.sr, self.counts, self.descriptions = dir, sr, {}, {}

    def out(self, name: str, artifact: str = "survey") -> Path:
        return self.sr.output(name, artifact) if self.sr else self.dir / name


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
        doc = {"schema": "lawlean.survey-manifest/v1", "stage": stage, "params": params, "counts": life.counts, "count_descriptions": life.descriptions,
               "corpus_pins": {n: c["pin"] for n, c in pins.items()},
               "inputs": [{"run": run_id_of(p), "file": p.name, "sha256": runio.sha256(p)} for p in inputs],
               "outputs": [{"file": p.name, "sha256": runio.sha256(p)} for p in sorted(out.iterdir())
                           if p.is_file() and p.name != "survey_manifest.json"]}
        write_json(out / "survey_manifest.json", doc)
        return
    with stage_run(ws, stage, params, inputs, pins) as sr:
        life = Life(sr.dir, sr)
        yield life
        write_json(life.out("counts.json"), {**life.counts, "descriptions": life.descriptions})  # the manifest schema allows only unit/total/ok in counts
        sr.counts = {"unit": "row", "total": int(next(iter(life.counts.values()), 0))}
