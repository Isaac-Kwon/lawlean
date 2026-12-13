# SPDX-License-Identifier: Apache-2.0
"""Register output made before this contract, without moving or changing it (run.md, origin `imported`).

The manifest goes to ``out/legacy/…/manifest.json`` with a ``ref.json`` beside it naming the workspace-relative
directory that the output paths are relative to.

* ``lawlean/out`` of the main checkout -> ``out/legacy/<pin date>/`` (stage ``legacy``)
* wave-1 ``out/runs/*-q1-*`` directories with their own manifest format -> ``out/legacy/q1/<run_id>/``
"""
from __future__ import annotations

import datetime as dt
import json
import secrets
from pathlib import Path

from . import pins, runs
from .config import Config

# path below lawlean/out -> artifact id
LEGACY_ARTIFACTS = (
    ("laws.jsonl", "laws"), ("units.jsonl", "units"), ("parsed/", "parsed_docs"),
    ("enumerate_report.json", "enumerate_report"), ("edges.jsonl", "edges"), ("terms.jsonl", "terms"),
    ("term_uses.jsonl", "term_uses"), ("law_nodes.csv", "law_graph"), ("law_edges.csv", "law_graph"),
    ("law_order.json", "law_graph"), ("article_order/", "article_order"), ("graph_report.json", "graph_report"),
    ("unresolved_names.json", "graph_report"), ("analysis/", "analysis"), ("predicates/", "predicates"),
    ("terms/", "term_clusters"), ("terms/term_types.tsv", "term_types"),
)
Q1_ARTIFACTS = {"law_dates.jsonl": "law_dates", "law_dates.duckdb": "law_dates_db", "clauses.jsonl": "clauses",
                "compare.md": "report", "summary.md": "report", "verb_freq.jsonl": "verb_freq",
                "grounding.jsonl": "grounding"}


def _stamp(value: str) -> str:
    """RFC 3339 with offset; a naive time is taken as local."""
    return dt.datetime.fromisoformat(value).astimezone().isoformat(timespec="seconds")


def _save(cfg: Config, directory: Path, manifest: dict, root: Path) -> runs.Run:
    directory.mkdir(parents=True, exist_ok=True)
    runs.atomic_write(directory / "ref.json", runs.dumps({"root": cfg.rel(root)}))
    run = runs.Run(directory, manifest, root)
    run.save()
    return run


def default_legacy_dir(cfg: Config) -> Path:
    return cfg.workspace / "lawlean" / "out"


def import_pipeline_out(cfg: Config, source: Path | None = None, say=print) -> runs.Run:
    """Hash and register the pre-contract pipeline output. A second call returns the existing run."""
    source = (source or default_legacy_dir(cfg)).resolve()
    if not source.is_dir():
        raise runs.RunError(f"no legacy output at {source}")
    if not source.is_relative_to(cfg.workspace.resolve()):
        raise runs.RunError(f"{source} is outside the workspace")
    day = pins.pinned_at().replace("-", "")
    directory = cfg.out / "legacy" / day
    old = runs.read(directory / "manifest.json", cfg.workspace)
    if old:
        say(f"already registered: {old.id}")
        return old
    outputs = []
    for rel, artifact in LEGACY_ARTIFACTS:
        p = source / rel.rstrip("/")
        if p.exists():
            say(f"hashing {rel}")
            outputs.append(runs.describe(p, rel.rstrip("/"), artifact))
    if not outputs:
        raise runs.RunError(f"{source} holds no known output")
    made = dt.datetime.fromtimestamp((source / outputs[0]["path"].rstrip("/")).stat().st_mtime).astimezone()
    rid = f"{made:%Y%m%d-%H%M%S}-legacy-{secrets.token_hex(2)}"
    return _save(cfg, directory, {
        "schema": runs.SCHEMA, "run_id": rid, "stage": {"id": "legacy", "version": 1}, "origin": "imported",
        "status": "succeeded", "created_at": made.isoformat(timespec="seconds"), "inputs": [],
        "corpus": {"lock_sha256": None, "pins": []}, "params": {}, "code": None, "model": None,
        "outputs": outputs, "parent_runs": [],
        "note": "pipeline output from before lawlean.run/v1; referenced in place; corpus commits were not recorded",
    }, source)


def import_q1(cfg: Config, say=print) -> list[runs.Run]:
    """Wave-1 manifests have other keys. Their files stay where they are and are only referenced."""
    done = []
    for f in sorted((cfg.out / "runs").glob("*-q1-*/manifest.json")):
        old = json.loads(f.read_text(encoding="utf-8"))
        if old.get("schema") == runs.SCHEMA and isinstance(old.get("stage"), dict):
            continue
        rid = f.parent.name
        directory = cfg.out / "legacy" / "q1" / rid
        if (directory / "manifest.json").is_file():
            continue
        stage = rid[16:-5]
        heads = [{"name": n, "commit": v["head"]} for n, v in sorted((old.get("corpus_pins") or {}).items())]
        outputs = []
        for o in old.get("outputs", []):
            p = f.parent / o["file"]
            if not p.is_file():
                say(f"{rid}: {o['file']} is missing, skipped")
                continue
            d = runs.describe(p, o["file"], Q1_ARTIFACTS.get(o["file"], "report"))
            if d["sha256"] != o["sha256"]:
                say(f"{rid}: {o['file']} changed since the run")
            outputs.append(d)
        inputs = []
        for i in old.get("inputs", []):
            path = Path(i["file"].replace("\\", "/"))
            rel = cfg.rel(path) if path.is_absolute() else "lawlean/" + path.as_posix()
            if not Path(rel).is_absolute():
                inputs.append({"type": "file", "file": rel, "sha256": i["sha256"]})
        bad = [p["name"] for p in heads if pins.pinned().get(p["name"]) != p["commit"]]
        m = {"schema": runs.SCHEMA, "run_id": rid, "stage": {"id": stage, "version": 1}, "origin": "imported",
             "status": "succeeded" if old.get("status") == "ok" else "failed",
             "created_at": _stamp(old["started"]), "started_at": _stamp(old["started"]),
             "ended_at": _stamp(old["finished"]), "inputs": inputs,
             "corpus": {"lock_sha256": old.get("corpus_lock_sha256"), "pins": heads},
             "params": old.get("params") or {},
             "code": ({"repo": "lawlean", "commit": old["code_commit"], "dirty": bool(old.get("code_dirty"))}
                      if old.get("code_commit") else None),
             "model": None, "outputs": outputs, "parent_runs": []}
        if m["status"] == "failed":
            m["error"] = {"message": f"recorded status: {old.get('status')}"}
        if bad:
            m["note"] = f"{runs.NO_ADOPT} recorded a non-pin HEAD for {', '.join(bad)}"
        done.append(_save(cfg, directory, m, f.parent))
        say(f"imported {rid}" + (f" ({m['note']})" if bad else ""))
    return done
