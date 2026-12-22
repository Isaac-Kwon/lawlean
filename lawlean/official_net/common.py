# SPDX-License-Identifier: Apache-2.0
"""What the analyses of this package share: the pinned view of the response cache, the live board and the result files
(rows.jsonl, summary.json, README.md, snapshot.jsonl, steps/, view.json)."""
from __future__ import annotations

import hashlib
import json
import random
import sys
import time
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.llmops import lawgo, lawgo_net
from lawlean.officialcheck import lineage
from lawlean.platform import atomicio, dashkit, iosafe, progress, view


PIN_DATE = "20261209"
SNAPSHOT = "snapshot.jsonl"
SAMPLE = "sample.jsonl"
SEED = 20261215                  # the seed of --sample: the same run gives the same rows


class MissingData(Exception):
    """The collected answers an analysis needs are not there."""


class Cache:
    """Cached answers, with a record (path, size, sha256) of every file read. With `only` (an earlier record) only
    those files are read; a file that no longer has the recorded hash is counted and skipped."""

    def __init__(self, root: Path, only: dict[str, str] | None = None) -> None:
        self.root, self.only = Path(root), only
        self.read: dict[str, tuple[int, str]] = {}
        self.skipped: Counter = Counter()

    def files(self, target: str, pattern: str) -> list[Path]:
        out = sorted((self.root / target).glob(pattern))
        if self.only is not None:
            out = [f for f in out if f.relative_to(self.root).as_posix() in self.only]
        return out

    def load(self, path: Path):
        rel = path.relative_to(self.root).as_posix()
        data = path.read_bytes()
        sha = hashlib.sha256(data).hexdigest()
        if self.only is not None and self.only.get(rel) != sha:
            self.skipped["changed_since_snapshot"] += 1
            return None
        try:
            doc = json.loads(data)
        except ValueError:
            self.skipped["not_json"] += 1
            return None
        self.read[rel] = (len(data), sha)
        return doc

    def list_docs(self, target: str, pattern: str = "all*.json", board: "Board | None" = None):
        """Every object of every cached page of a corpus-wide list."""
        files = self.files(target, pattern)
        if not files:
            raise MissingData(f"no cached {target} answers in {self.root}")
        for i, f in enumerate(files):
            if board:
                board.tick(i + 1, len(files))
            doc = self.load(f)
            if doc is not None:
                yield from lawgo.dicts(doc)

    def law_docs(self, target: str, board: "Board | None" = None):
        """(law uid, [documents of its newest cached version]) for a per-law target."""
        found: dict[str, dict[int, list]] = defaultdict(lambda: defaultdict(list))
        for f in self.files(target, "L*.json"):
            m = lawgo_net.RE_FILE.fullmatch(f.name)
            if m:
                found[m[1]][int(m[2])].append((int(m[3] or 1), f))
        if not found:
            raise MissingData(f"no cached {target} answers in {self.root}")
        for i, (uid, versions) in enumerate(sorted(found.items())):
            if board:
                board.tick(i + 1, len(found))
            docs = [self.load(f) for _, f in sorted(versions[max(versions)])]
            yield uid, [d for d in docs if d is not None]

    def write_snapshot(self, path: Path) -> str:
        text = "".join(json.dumps({"path": k, "size": s, "sha256": h}, ensure_ascii=False) + "\n"
                       for k, (s, h) in sorted(self.read.items()))
        atomicio.write_text(path, text)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()


class Scope:
    """The `--laws` restriction: law uids, ids or titles given on the command line (`@file` reads one per line).
    With the pinned laws (`pin`) they are resolved to uids (`ok`, `any`, `unresolved`); without, `has(*names)` matches
    a uid, id or title. An empty restriction lets everything through."""

    def __init__(self, wanted: list[str] | None, pin: dict[str, dict] | None = None) -> None:
        self.wanted: list[str] = []
        for v in wanted or []:
            if v.startswith("@"):
                self.wanted += [x.strip() for x in Path(v[1:]).read_text(encoding="utf-8").splitlines() if x.strip()]
            elif v.strip():
                self.wanted.append(v.strip())
        self.keys: set[str] = set()
        for v in self.wanted:
            self.keys |= {v, lawgo.norm_title(v)}
            if v.isdigit():
                self.keys.add("L" + v.zfill(6))
        self.uids: set[str] | None = None
        self.unresolved: list[str] = []
        if not self.wanted or pin is None:
            return
        by_title: dict[str, list[str]] = defaultdict(list)
        for uid, d in pin.items():
            by_title[lawgo.norm_title(str(d.get("title", "")))].append(uid)
        self.uids = set()
        for x in self.wanted:
            uid = x if x in pin else "L" + x.zfill(6) if x.isdigit() and "L" + x.zfill(6) in pin else None
            found = [uid] if uid else by_title.get(lawgo.norm_title(x), [])
            self.uids.update(found)
            if not found:
                self.unresolved.append(x)

    def ok(self, uid: str) -> bool:
        return self.uids is None or uid in self.uids

    def any(self, *uids: str) -> bool:
        return self.uids is None or any(u in self.uids for u in uids)

    def has(self, *names) -> bool:
        return not self.keys or any(n and (str(n) in self.keys or lawgo.norm_title(str(n)) in self.keys) for n in names)

    def __bool__(self) -> bool:
        return bool(self.wanted)


def read_snapshot(ref: str, runs_dir: Path | None) -> dict[str, str]:
    """{path: sha256} of a snapshot given as a file, a run directory or a run id."""
    p = Path(ref)
    if not p.exists() and runs_dir:
        p = Path(runs_dir) / ref
    if p.is_dir():
        p = p / SNAPSHOT
    if not p.is_file():
        raise MissingData(f"no {SNAPSHOT} at {ref}")
    return {r["path"]: r["sha256"] for r in lawgo.jsonl(p)}


class Board:
    """Progress of one analysis: the job's structured progress and, in a terminal, a full-screen view (q stops);
    plain status lines otherwise."""

    def __init__(self, title: str, plain: bool = False) -> None:
        self.title, self.t0 = title, time.monotonic()
        self.screen = dashkit.Dashboard() if dashkit.use_tui(plain) else None
        self.ticker = dashkit.Ticker(10.0)
        self.name, self.done, self.total, self.drawn = "", 0, 0, 0.0
        self.finished: list[str] = []
        self.counts: dict = {}

    def __enter__(self) -> "Board":
        if self.screen:
            self.screen.enter()
        return self

    def __exit__(self, *exc) -> None:
        if self.screen:
            self.screen.leave()

    def step(self, name: str, total: int = 0) -> None:
        if self.name:
            self.finished.append(f"{self.name}: {self.done:,}")
        self.name, self.done, self.total = name, 0, total
        progress.phase(name, total or None, "item")
        if not self.screen:
            print(f"[{int(time.monotonic() - self.t0):4d}s] {name}", file=sys.stderr, flush=True)
        self.draw(force=True)

    def tick(self, done: int, total: int | None = None) -> None:
        self.done, self.total = done, total or self.total
        progress.update(done=done, total=self.total or None)
        if not self.screen and self.ticker.due():
            print(f"[{int(time.monotonic() - self.t0):4d}s] {self.name}: {done:,}/{self.total or '?'}", file=sys.stderr,
                  flush=True)
        self.draw()

    def peek(self, rows: list[dict], counts: dict | None = None, force: bool = False) -> None:
        """A live excerpt for the progress state view (at most about every 10 s)."""
        self.counts = counts or self.counts
        if rows and (force or progress.peek_due()):
            cols = list(rows[-1])[:8]
            progress.peek(cols, [[r.get(c) for c in cols] for r in rows[-10:]], self.counts, title=self.name,
                          force=force)

    def draw(self, force: bool = False) -> None:
        if not self.screen:
            return
        now = time.monotonic()
        if not force and now - self.drawn < 0.25:
            return
        self.drawn = now
        if "q" in self.screen.keys():
            raise KeyboardInterrupt
        th, size = self.screen.theme(), self.screen.size()
        head = [dashkit.progress_line(self.done, max(self.total, 1), size[0] - 5, th,
                                      f"{self.name}  {self.done:,}/{self.total:,}" if self.total
                                      else f"{self.name}  {self.done:,}")]
        head += [dashkit.Line((f"{k}: {v:,}", "dim")) for k, v in list(self.counts.items())[:8]]
        self.screen.draw(dashkit.batch_screen(size, th, dashkit.Line((self.title, "title")), head,
                                              log=self.finished, rtitle=dashkit.Line((f"{int(now - self.t0)} s", "dim")),
                                              keys=[("q", "stop")]))


def jsonl_write(path: Path, rows) -> Path:
    iosafe.check_output_name(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    atomicio.write_jsonl(path, rows)          # `dest` may be the directory whose files are hard-linked inputs
    return path


class Result:
    """Collects the steps of an analysis and writes its files. `classes` {class: (English, Korean)}."""

    def __init__(self, stage: str, title: str, title_ko: str, classes: dict[str, tuple[str, str]], a=None,
                 scope: "Scope | None" = None) -> None:
        self.stage, self.title, self.title_ko, self.classes = stage, title, title_ko, classes
        self.sample, self.scope = int(getattr(a, "sample", 0) or 0), scope
        self.args = a
        self.steps: list[tuple[str, str, str, list, dict]] = []

    def step(self, id: str, title: str, title_ko: str, rows: list, counts: dict | None = None) -> None:
        """One step of the method; its intermediate rows go to steps/<id>.jsonl."""
        self.steps.append((id, title, title_ko, rows, counts or {"rows": len(rows)}))

    def write(self, dest: Path, cache: Cache, rows: list[dict], columns: list[dict], counts: dict,
              method: list[str], meta: dict, chart: dict | None = None, extra: dict[str, list] | None = None) -> None:
        dest = Path(dest)
        dest.mkdir(parents=True, exist_ok=True)
        jsonl_write(dest / "rows.jsonl", rows)
        snapshot = cache.write_snapshot(dest / SNAPSHOT)
        by_class = dict(Counter(r["class"] for r in rows))
        picked: list[dict] = []
        if self.sample:
            picked = rows if len(rows) <= self.sample else [rows[i] for i in sorted(
                random.Random(SEED).sample(range(len(rows)), self.sample))]
            jsonl_write(dest / SAMPLE, picked)
        scoped = {"laws_filter": self.scope.wanted, **({"laws_unresolved": self.scope.unresolved}
                                                      if self.scope.unresolved else {})} if self.scope else {}
        summary = {"stage": self.stage, "rows": len(rows), "counts": counts, "classes": by_class, **meta, **scoped,
                   **({"sample": len(picked), "sample_seed": SEED} if self.sample else {}),
                   "snapshot_sha256": snapshot, "cache_files": len(cache.read), "cache_skipped": dict(cache.skipped),
                   "lineage": lineage.build(self.stage, cache_root=cache.root, files=cache.read, index_sha256=snapshot,
                                            graph=getattr(self.args, "units", None),
                                            params=lineage.params_of(self.args) if self.args is not None else {})}
        atomicio.write_text(dest / "summary.json", json.dumps(summary, ensure_ascii=False, indent=1) + "\n")
        readme = [f"# {self.title}", "", "Rows are review candidates, not errors.", "", "## Method", ""]
        readme += [f"- {x}" for x in method]
        if self.scope:
            readme += [f"- Restricted with --laws to: {', '.join(self.scope.wanted)}."]
        if self.sample:
            readme += [f"- sample.jsonl: {len(picked)} rows picked with seed {SEED} for hand judgement."]
        readme += ["", "## Classes", "", "| class | meaning | rows |", "|---|---|---|"]
        readme += [f"| {k} | {en} | {by_class.get(k, 0)} |" for k, (en, _) in self.classes.items()]
        atomicio.write_text(dest / "README.md", "\n".join(readme) + "\n")

        v = view.View(self.stage, self.title, self.title_ko, labels=["review_candidates", "rule_based"])
        for sid, title, title_ko, srows, scounts in self.steps:
            jsonl_write(dest / "steps" / f"{sid}.jsonl", srows)
            v.step(sid, title, counts=scounts, title_ko=title_ko)
            v.output(f"step_{sid}", f"steps/{sid}.jsonl", "table", rows=len(srows), step=sid, intermediate=True)
        v.output("rows", "rows.jsonl", "table", rows=len(rows))
        if self.sample:
            v.output("sample", SAMPLE, "table", rows=len(picked))
        v.output("summary", "summary.json", "json")
        v.output("readme", "README.md", "markdown")
        for name, erows in (extra or {}).items():
            jsonl_write(dest / f"{name}.jsonl", erows)
        v.counts("counts", "Counts", {**{f"class.{k}": n for k, n in by_class.items()}, **counts},
                 title_ko="건수", titles_ko={f"class.{k}": ko for k, (_, ko) in self.classes.items()},
                 descriptions={f"class.{k}": en for k, (en, _) in self.classes.items()})
        if chart:
            v.chart("chart", chart["title"], "hbar", series=[{"name": chart["title"], "points": chart["points"]}],
                    title_ko=chart["title_ko"])
        v.table("table", self.title, "rows", columns,
                [{c["key"]: view._cell(r.get(c["key"])) for c in columns} for r in rows[:view.PREVIEW_ROWS]],
                total=len(rows), labels=["review_candidates"], title_ko=self.title_ko)
        v.write(dest)
