# SPDX-License-Identifier: Apache-2.0
"""Resolve the input runs: lawlean.run/v1 run directories, or a plain directory of pipeline outputs.

A plain directory (the pre-contract `out/`) gets the stage id `legacy` and a run_id derived from the content of
its files, so it is the same on every machine."""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path

from lawlean.export.extras import ANALYSIS_FILES, CLAUSE_FILES
from lawlean.export.provenance import CHECK_ROLES
from lawlean.export.serial import ExportError

ROOT = Path(__file__).resolve().parents[2]
RUN_ID = re.compile(r"^\d{8}-\d{6}-[a-z0-9]+([_-][a-z0-9]+)*-[0-9a-f]{4}$")
ROLES = {
    "enumerate": ("laws.jsonl", "units.jsonl", "parsed"),
    "graph": ("edges.jsonl", "terms.jsonl", "term_uses.jsonl"),
    "sym": ("answers.jsonl",),
    "clauses": CLAUSE_FILES,
}


@dataclass(frozen=True)
class Run:
    path: Path
    stage: str
    run_id: str

    def ref(self) -> dict:
        return {"run_id": self.run_id, "stage": self.stage}


def corpus_lock() -> dict:
    return json.loads((ROOT / "corpus.lock.json").read_text(encoding="utf-8"))


def pins() -> dict[str, str]:
    return {c["name"]: c["commit"] for c in corpus_lock()["corpora"]}


def corpus_dir(name: str) -> Path | None:
    """The local clone of a corpus, or None when this machine has none."""
    from lawlean.platform import config
    try:
        return config.load().corpus(name)
    except (FileNotFoundError, OSError):
        return None


def _sha(paths: list[Path]) -> str:
    h = hashlib.sha256()
    for p in paths:
        with p.open("rb") as fh:
            for block in iter(lambda: fh.read(1 << 20), b""):
                h.update(block)
    return h.hexdigest()


def sym_docs(path: Path) -> list[Path]:
    """Sym documents (sym/SPEC.md), the other form a sym input can take."""
    return sorted(path.glob("*.sym.json"))


def open_run(spec: str, out_root: Path) -> Run:
    """`spec` is a run directory, a run_id under <out_root>/runs, or `<directory>@<run_id>`."""
    path_part, sep, given = spec.rpartition("@")
    if not (sep and RUN_ID.match(given)):
        path_part, given = spec, ""
    path = Path(path_part)
    if not path.is_dir():
        path = out_root / "runs" / path_part
    if not path.is_dir():
        raise ExportError(f"no run directory for {spec!r}")
    manifest = path / "manifest.json"
    if manifest.is_file():
        m = json.loads(manifest.read_text(encoding="utf-8"))
        if m.get("schema") == "lawlean.run/v1":
            # the run helper of lane Q writes the stage as a string and "ok" for success
            stage = m["stage"]["id"] if isinstance(m.get("stage"), dict) else m.get("stage")
            if m.get("status") != ("succeeded" if isinstance(m.get("stage"), dict) else "ok"):
                raise ExportError(f"{spec}: run status is {m.get('status')!r}, only succeeded runs are exported")
            lock = pins()
            for p in (m.get("corpus") or {}).get("pins") or []:
                if lock.get(p["name"]) != p["commit"]:
                    raise ExportError(f"{spec}: built from {p['name']} {p['commit']}, not the pinned commit")
            return Run(path, stage, m["run_id"])
    if given:
        return Run(path, given[16:-5], given)
    files = [path / f for names in ROLES.values() for f in names if (path / f).is_file()]
    files += sym_docs(path) + [path / f for f in ANALYSIS_FILES if (path / f).is_file()]
    files += [path / f for names in CHECK_ROLES.values() for f in names if (path / f).is_file()]
    if not files:
        raise ExportError(f"{spec}: no pipeline outputs found")
    date = corpus_lock()["pinned_at"].replace("-", "")
    return Run(path, "legacy", f"{date}-000000-legacy-{_sha(files)[:4]}")


def assign(runs: list[Run]) -> dict[str, Run]:
    """role -> run providing it. A later run on the command line overrides an earlier one."""
    out: dict[str, Run] = {}
    for run in runs:
        # a check or rule run describes other records; its file names must not be read as primary inputs
        checks = [role for role, names in CHECK_ROLES.items() if all((run.path / n).is_file() for n in names)]
        if checks:
            for role in checks:
                out[role] = run
            continue
        found = [role for role, names in ROLES.items() if all((run.path / n).exists() for n in names)]
        if "sym" not in found and sym_docs(run.path):
            found.append("sym")
        if any((run.path / f).is_file() for f in ANALYSIS_FILES):
            found.append("analysis")
        if not found:
            raise ExportError(f"{run.path}: provides none of {', '.join([*ROLES, 'analysis'])}")
        for role in found:
            out[role] = run
    missing = [r for r in ("enumerate", "graph") if r not in out]
    if missing:
        raise ExportError(f"no input run for: {', '.join(missing)}")
    return out
