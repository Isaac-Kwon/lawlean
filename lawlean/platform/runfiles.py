# SPDX-License-Identifier: Apache-2.0
"""Resolve the run arguments of the tools (``--graph``, ``--rules``, ``--legal`` ...) to the files they read.

A script takes one directory per argument. A run of the contract layout (docs/contracts/run.md) does not hold all
of those files there: a 02_build_graph run has edges and terms, while laws.jsonl, units.jsonl and parsed/ are in the
run it read them from, and the result files of a tool run are under tool/. ``Views`` finds each file in the run that
holds it and, only when some file is not directly in the given directory, builds a view directory of hard links
(``<base>/<n>/runs/<run id>/``, so the directory name is still the run id). An old flat directory is used as it is.

``real`` maps a path in a view back to the file of the producing run (manifests record that one).
"""
from __future__ import annotations

import json
import os
import shutil
import tempfile
from collections import deque
from pathlib import Path

READ_LOG = "LAWLEAN_READ_LOG"       # set by the executor: the files of runs a tool stage read are appended to this file

GRAPH_NAMES = ("laws.jsonl", "units.jsonl", "parsed/", "edges.jsonl", "terms.jsonl", "term_uses.jsonl",
               "law_nodes.csv", "law_edges.csv", "law_order.json", "edges_lawgo_admrule.jsonl",
               "edges_lawgo_ordinance.jsonl", "delegation_fills.jsonl", "lawgo_snapshot.jsonl")

_ORIGIN: dict[Path, tuple[Path, dict[str, Path]]] = {}      # view dir -> (given run dir, {relative name: source})


def resolve_run(arg: str | Path, ws: Path) -> Path:
    """A directory, or a run id under <workspace>/out/runs (or out/legacy)."""
    p = Path(arg)
    if p.is_dir():
        return p.resolve()
    for base in ("runs", "legacy"):
        q = Path(ws) / "out" / base / str(arg)
        if q.is_dir():
            return q.resolve()
    raise FileNotFoundError(f"run not found: {arg}")


def run_id_of(p: Path) -> str | None:
    for q in (p, *p.parents):
        if q.parent.name == "runs":
            return q.name
    return None


def real(path: str | Path) -> Path:
    """The producing run's file for a path inside a view; any other path unchanged."""
    p = Path(path)
    for view, (given, sources) in _ORIGIN.items():
        if p == view:
            return given
        if view in p.parents:
            parts = p.relative_to(view).parts
            for n in range(len(parts), 0, -1):
                src = sources.get("/".join(parts[:n]))
                if src is not None:
                    return src.joinpath(*parts[n:])
    return p


def _manifest(d: Path) -> dict:
    try:
        m = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return m if isinstance(m, dict) else {}


def _root(d: Path) -> Path:
    """Where the outputs of the run are (an imported run keeps them elsewhere, ref.json)."""
    if (d / "ref.json").is_file():
        from . import runs
        r = runs.read(d / "manifest.json")
        if r:
            return r.root
    return d


def _run_of(d: Path, run_id: str) -> Path | None:
    out = d.parent.parent
    for q in (d.parent / run_id, out / "runs" / run_id):
        if q.is_dir():
            return q
    return next((q for q in (out / "legacy").glob(f"**/{run_id}") if q.is_dir()), None)


def _exists(p: Path, name: str) -> bool:
    return p.is_dir() if name.endswith("/") else p.is_file()


def _own(d: Path, name: str, subdirs: tuple[str, ...], alts: tuple[str, ...] = ()) -> Path | None:
    root = _root(d)
    for rel in (name, *alts, *(f"{s}/{name}" for s in subdirs)):
        if _exists(root / rel.rstrip("/"), name):
            return root / rel.rstrip("/")
    return None


def locate(d: Path, name: str, subdirs: tuple[str, ...] = ("tool",), alts: tuple[str, ...] = (),
           parents: bool = False) -> Path | None:
    """The file (``name`` ending in "/": the directory) of a run: its own, else with ``parents`` the one its manifest
    says it read, else the one of a parent run."""
    queue, seen = deque([d]), {d.name}
    while queue:
        cur = queue.popleft()
        found = _own(cur, name, subdirs, alts)
        if found:
            return found
        if not parents:
            return None
        m = _manifest(cur)
        inputs = [i for i in m.get("inputs") or [] if isinstance(i, dict) and i.get("run_id")]
        for i in inputs:                              # the very file this run was built from
            if i.get("file") == name:
                src = _run_of(cur, i["run_id"])
                if src and (found := _own(src, name, subdirs)):
                    return found
        for rid in [i["run_id"] for i in inputs] + list(m.get("parent_runs") or []):
            if rid not in seen:
                seen.add(rid)
                src = _run_of(cur, rid)
                if src:
                    queue.append(src)
    return None


def find_file(run_dir: str | Path, name: str, subdirs: tuple[str, ...] = ("tool",)) -> Path:
    """One result file of a run given as a directory."""
    found = locate(Path(run_dir), name, subdirs)
    if found is None:
        raise FileNotFoundError(f"{name} not found in run {run_dir}")
    _log([found])
    return found


def _log(paths) -> None:
    target = os.environ.get(READ_LOG)
    if target:
        with open(target, "a", encoding="utf-8") as fh:
            fh.writelines(f"{p}\n" for p in paths)


def _link(src: Path, dst: Path) -> None:
    dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copyfile(src, dst)


class Views:
    """The run arguments of one command. ``out``: the directory the command writes to (in a platform run the views
    go to the run's work directory, otherwise to <workspace>/out/tmp). Views are removed on exit."""

    def __init__(self, ws: Path, out: Path | None = None) -> None:
        self.ws, self.out = Path(ws), Path(out).resolve() if out else None
        self.base: Path | None = None
        self.made: list[Path] = []

    def __enter__(self) -> "Views":
        return self

    def __exit__(self, *exc) -> None:
        for view in self.made:
            _ORIGIN.pop(view, None)
        if self.base:
            shutil.rmtree(self.base, ignore_errors=True)      # hard links and copies made here, nothing else

    def _new(self, run_id: str) -> Path:
        if self.base is None:
            if self.out and self.out.parent.name == "work":
                parent = self.out.parent
            else:
                parent = self.ws / "out" / "tmp"
            parent.mkdir(parents=True, exist_ok=True)
            self.base = Path(tempfile.mkdtemp(prefix="view-", dir=parent)).resolve()
        view = self.base / str(len(self.made)) / "runs" / run_id
        view.mkdir(parents=True)
        self.made.append(view)
        return view

    def run(self, arg: str | Path, required: tuple[str, ...] = (), optional: tuple[str, ...] = (),
            subdirs: tuple[str, ...] = ("tool",), alts: dict[str, tuple[str, ...]] | None = None,
            parents: bool = False) -> Path:
        """A directory holding the named files of the run ``arg`` under those names."""
        given = resolve_run(arg, self.ws)
        found = {}
        for name in (*required, *optional):
            p = locate(given, name, subdirs, (alts or {}).get(name, ()), parents)
            if p is not None:
                found[name.rstrip("/")] = p
            elif name in required:
                where = "it or its parent runs" if parents else "it"
                raise FileNotFoundError(f"{name} not found for run {given} (looked in {where})")
        _log(found.values())
        if all(p == given / name for name, p in found.items()):
            return given
        view = self._new(run_id_of(given) or given.name)
        for name, src in found.items():
            if src.is_dir():
                (view / name).mkdir(parents=True, exist_ok=True)
                for f in src.rglob("*"):
                    if f.is_file():
                        _link(f, view / name / f.relative_to(src))
            else:
                _link(src, view / name)
        if (given / "manifest.json").is_file() and "manifest.json" not in found:
            _link(given / "manifest.json", view / "manifest.json")
            found["manifest.json"] = given / "manifest.json"
        _ORIGIN[view] = (given, found)
        return view

    def graph(self, arg: str | Path, required: tuple[str, ...] = ("laws.jsonl",)) -> Path:
        """A graph run argument: laws, units, parsed/ and edges from the run or the runs it was built from."""
        return self.run(arg, required, tuple(n for n in GRAPH_NAMES if n not in required), parents=True)
