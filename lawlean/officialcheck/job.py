# SPDX-License-Identifier: Apache-2.0
"""Shared run plumbing of the officialcheck analyses: cache snapshot, progress and dashboard, step outputs, view.json.

A run directory holds: lawgo_snapshot.jsonl (the cache files read), the intermediate files of each step, rows.jsonl (the
review candidates), sample.jsonl when asked for, summary.json, README.md and view.json."""
from __future__ import annotations

import json
import random
import sys
import time
from collections import deque
from pathlib import Path
from typing import Iterator

from lawlean.corpus.ids import normalize_title
from lawlean.graph import lawgo_links
from lawlean.platform import dashkit, progress, view

from . import lineage

SNAPSHOT = lawgo_links.SNAPSHOT_FILE
SEED = 20261215
REFERENCE_DATE = "2026-12-09"


def jsonl(path: Path) -> Iterator[dict]:
    with Path(path).open(encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def write_jsonl(path: Path, rows) -> int:
    """Write through a temporary file and replace, so a hard-linked input view of the same name is never truncated."""
    n = 0
    tmp = path.with_name(path.name + ".tmp")
    with tmp.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
            n += 1
    tmp.replace(path)
    return n


def title_norm(d: dict) -> str:
    """The normalised title of a law record; records without `title_norm` get it from `title`."""
    return d.get("title_norm") or normalize_title(d.get("title") or "")


def write_json(path: Path, doc) -> None:
    path.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def records(doc, key: str) -> Iterator[dict]:
    """Every dict of a cached answer that holds `key` (list answers give one object or a list of them)."""
    stack = [doc]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            if key in x:
                yield x
            stack.extend(reversed([v for v in x.values() if isinstance(v, (dict, list))]))
        elif isinstance(x, list):
            stack.extend(reversed(x))


def law_uid(law_id) -> str:
    return "L" + str(law_id).zfill(6)


class Job:
    """One analysis run writing into `dest`."""

    def __init__(self, dest: Path, graph: Path, cache: Path, data: Path, *, date: str = REFERENCE_DATE,
                 laws: list[str] | None = None, sample: int = 0, settle: float = 120.0, snapshot: Path | None = None,
                 plain: bool = True, title: str = "", findings: str | Path | None = None,
                 runs: Path | None = None) -> None:
        self.dest, self.graph, self.cache, self.data = Path(dest), Path(graph), Path(cache), Path(data)
        self.date, self.only, self.sample_n, self.settle = date, list(laws or []), sample, settle
        self.reuse, self.title = snapshot, title
        self.dest.mkdir(parents=True, exist_ok=True)
        self.steps: list[dict] = []
        self.outputs: list[dict] = []
        self.counts: dict = {}
        self.snapshot_paths: list[str] = []
        self.snapshot_rows: list[dict] = []
        self.spellings: set[str] = set()        # names to look for before a reference (names.py)
        self.units: set[str] = set()            # unit ids of the graph, filled by names.scan_refs
        self.defs_counts: dict = {}              # filled by terms
        self.findings, self.runs = findings, runs   # a run or file of earlier findings (triage) and the runs directory
        self.plain = plain
        self.board = None
        self._t0 = self._drawn = time.monotonic()
        self._said = 0.0
        self._phase = ""
        self._recent: deque = deque(maxlen=progress.PEEK_ROWS)

    # ---- screen and live progress
    def __enter__(self) -> "Job":
        self.board = dashkit.Dashboard() if dashkit.use_tui(self.plain) else None
        if self.board:
            self.board.enter()
        return self

    def __exit__(self, *exc) -> None:
        if self.board:
            self.board.leave()
            self.board = None

    def tick(self, phase: str, done: int = 0, total: int = 0, item: str | None = None, **counts) -> None:
        """Progress of a phase: dashboard or status line here, structured progress and the live peek for a job."""
        new = phase != self._phase
        if new:
            self._phase = phase
            self._recent.clear()
            progress.phase(phase, total=total or None, unit="item")
        if item is not None:
            self._recent.append((done, str(item)[:200]))
        now = time.monotonic()
        final = bool(total) and done >= total
        if not (new or final or now - self._drawn >= 0.25):
            return
        self._drawn = now
        progress.update(done=done, total=total or None)
        shown = {"done": done, **({"total": total} if total else {}), **counts}
        progress.panel(phase, shown, [f"item: {item}"] if item is not None else [])
        if progress.peek_due():
            progress.peek(["#", "item"], [list(x) for x in self._recent], shown, title=phase)
        if self.board is None:
            if new or final or now - self._said >= 10:
                self._said = now
                print(f"[{int(now - self._t0):4d}s] {phase}: {done:,}" + (f"/{total:,}" if total else ""),
                      file=sys.stderr, flush=True)
            return
        if "q" in self.board.keys():
            raise KeyboardInterrupt
        th, size = self.board.theme(), self.board.size()
        label = f"{phase}  {done:,}/{total:,}" if total else f"{phase}  {done:,}"
        head = [dashkit.progress_line(done, max(total, 1), size[0] - 5, th, label),
                dashkit.Line("   ".join(f"{k} {v:,}" for k, v in counts.items())),
                *[dashkit.Line(str(i)) for _, i in list(self._recent)[-6:]]]
        self.board.draw(dashkit.batch_screen(size, th, dashkit.Line((self.title, "title")), head,
                                             rtitle=dashkit.Line((f"{int(now - self._t0)} s", "dim")),
                                             keys=[("q", "stop")]))

    # ---- inputs
    def snapshot(self, targets: tuple[str, ...], required: tuple[str, ...]) -> None:
        """List (or take over) the cache files this run reads; everything later reads only these."""
        if self.reuse:
            src = next((p for p in (self.reuse, self.reuse / SNAPSHOT, self.reuse / "tool" / SNAPSHOT) if p.is_file()), None)
            if src is None:
                raise SystemExit(f"no {SNAPSHOT} in {self.reuse.name}")
            rows = [r for r in jsonl(src) if r["path"].split("/")[0] in targets]
            too_new: dict = {}
        else:
            def track(xs, desc):
                for i, x in enumerate(xs, 1):
                    self.tick("snapshot", i, len(xs), f"{x.parent.name}/{x.name}")
                    yield x
            # 0 means "every file": a file system time can be a little ahead of the clock
            rows, c = lawgo_links.take_snapshot(self.cache, targets, self.settle if self.settle > 0 else -3600.0, track)
            too_new = {k: v for k, v in c.items() if ":" in k}
        have = {r["path"].split("/")[0] for r in rows}
        missing = [t for t in required if t not in have]
        if missing:
            raise SystemExit(f"no cached answers for {', '.join(missing)} under the cache directory")
        lawgo_links.write_snapshot(self.dest / SNAPSHOT, rows)
        self.snapshot_paths = [r["path"] for r in rows]
        self.snapshot_rows = rows
        self.step("snapshot", "Snapshot the cache files read", "읽는 캐시 파일 스냅숏",
                  {"files": len(rows), **too_new}, [self.output(SNAPSHOT, len(rows), intermediate=True)])

    def cached(self, target: str, phase: str = "") -> Iterator[dict]:
        """The snapshot's answers of one target, as parsed JSON."""
        paths = [p for p in self.snapshot_paths if p.split("/")[0] == target]
        for i, rel in enumerate(paths, 1):
            self.tick(phase or f"read {target}", i, len(paths), rel)
            yield json.loads((self.cache / rel).read_bytes())

    def laws(self) -> dict[str, dict]:
        out = {}
        for d in jsonl(self.graph / "laws.jsonl"):
            d.setdefault("title_norm", title_norm(d))
            out[d["uid"]] = d
        return out

    def selected(self, laws: dict[str, dict], others: dict[str, dict] | None = None) -> set[str] | None:
        """The --laws restriction as uids, or None. `others` are more documents (rules, ordinances) that may be named."""
        if not self.only:
            return None
        known = {**(others or {}), **laws}
        by_title = {title_norm(d): u for u, d in known.items() if title_norm(d)}
        from lawlean.corpus.ids import normalize_title
        out = set()
        for x in self.only:
            uid = x if x in known else by_title.get(normalize_title(x))
            if uid is None:
                raise SystemExit(f"unknown law: {x}")
            out.add(uid)
        return out

    # ---- results
    def output(self, name: str, rows: int | None = None, intermediate: bool = False) -> str:
        oid = name.rsplit(".", 1)[0].lower().replace("-", "_").replace(".", "_")
        kind = {"jsonl": "table", "json": "json", "md": "markdown"}.get(name.rsplit(".", 1)[-1], "file")
        self.outputs.append({"id": oid, "name": name, "kind": kind, "rows": rows, "intermediate": intermediate})
        return oid

    def table(self, name: str, rows: list[dict], intermediate: bool = False) -> str:
        return self.output(name, write_jsonl(self.dest / name, rows), intermediate)

    def step(self, id: str, title: str, title_ko: str, counts: dict, outputs: list[str] | None = None) -> None:
        self.steps.append({"id": id, "title": title, "title_ko": title_ko, "counts": counts, "outputs": outputs or []})

    def finish(self, stage: str, title: str, title_ko: str, method: str, counts: dict, tables: list[tuple],
               titles_ko: dict | None = None, meta: dict | None = None) -> None:
        """Write sample, summary.json, README.md and view.json. `tables` = [(output id, title, title_ko, columns, rows)],
        the first being the candidates (rows.jsonl)."""
        self.counts = counts
        if self.sample_n and tables:
            rows = tables[0][4]
            picked = rows if len(rows) <= self.sample_n else [rows[i] for i in
                                                              sorted(random.Random(SEED).sample(range(len(rows)), self.sample_n))]
            self.table("sample.jsonl", picked)
        files = {r["path"]: (int(r.get("size") or 0), r.get("sha256") or "") for r in self.snapshot_rows}
        snap = self.dest / SNAPSHOT
        summary = {"stage": stage, "reference_date": self.date, "laws_filter": self.only, "counts": counts,
                   "snapshot_files": len(self.snapshot_paths), **(meta or {}),
                   "lineage": lineage.build(stage, cache_root=self.cache, files=files, index_sha256=lineage.sha256_file(snap),
                                            graph=self.graph, params={"date": self.date, **({"laws": self.only} if self.only else {}),
                                                                      **({"sample": self.sample_n} if self.sample_n else {}),
                                                                      **({"findings": str(self.findings)} if self.findings else {})})}
        write_json(self.dest / "summary.json", summary)
        self.output("summary.json")
        (self.dest / "README.md").write_text(method.strip() + "\n", encoding="utf-8", newline="\n")
        self.output("README.md")
        v = view.View(stage, title, title_ko, labels=["review_candidates", "rule_based"])
        for o in self.outputs:
            v.output(o["id"], o["name"], o["kind"], rows=o["rows"], bytes=(self.dest / o["name"]).stat().st_size,
                     intermediate=o["intermediate"])
        for s in self.steps:
            v.step(s["id"], s["title"], counts=s["counts"], title_ko=s["title_ko"], outputs=s["outputs"])
        v.counts("counts", "Counts", counts, title_ko="건수", titles_ko=titles_ko)
        for oid, t_en, t_ko, columns, rows in tables:
            keys = [c["key"] for c in columns]
            v.table(oid + "_table", t_en, oid, columns, [{k: r.get(k) for k in keys} for r in rows[:view.PREVIEW_ROWS]],
                    total=len(rows), title_ko=t_ko)
        v.text("method", "Method and caveats", method, title_ko="방법과 주의점")
        v.write(self.dest)
        progress.peek(["#", "item"], [], counts, title="done", force=True)
