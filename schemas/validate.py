#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate the contract examples against the schemas. Needs jsonschema.

    python schemas/validate.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

from jsonschema import Draft202012Validator

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"
CONTRACTS = HERE.parent / "docs" / "contracts"
# file name prefix of an example -> schema file
BY_PREFIX = {"run.": "run.v1.json", "stage.": "stage.v1.json", "collection.": "collection.v1.json", "view.": "view.v1.json"}
# TSV index headers (docs/contracts/export.md §6), keyed by the index name in export.json
TSV_COLUMNS = {
    "laws": "law_uid law_id mst title kind ministries status promulgated effective issued parent_uid n_articles has_sym has_lean",
    "terms": "term law_uid defined_in form scope n_uses",
    "term_uses": "term src",
    "symbols": "group name kind arity src n_articles",
    "symbol_uses": "name article owner",
    "edges_summary": "src_law dst_law kind count",
}


def check_run_links(doc: dict, label: str) -> int:
    """Rules of run.md that JSON Schema cannot express."""
    bad = 0
    rid = doc.get("run_id", "")
    if rid[16:-5] != doc.get("stage", {}).get("id"):
        print(f"FAIL {label}: run_id stage part {rid[16:-5]!r} differs from stage.id")
        bad += 1
    want = {i["run_id"] for i in doc.get("inputs", []) if i.get("type") == "run"}
    want |= {doc["base_run"]} if doc.get("base_run") else set()
    if set(doc.get("parent_runs", [])) != want:
        print(f"FAIL {label}: parent_runs must equal the runs named by inputs and base_run")
        bad += 1
    return bad


def check_view_links(doc: dict, label: str) -> int:
    """Cross-references of view.md that JSON Schema cannot express (the same checks as lawlean.platform.view.validate)."""
    sys.path.insert(0, str(HERE.parent))
    from lawlean.platform import view
    problems = view.validate(doc)
    for x in problems:
        print(f"FAIL {label}: {x}")
    return len(problems)


def check_openapi() -> int:
    """The OpenAPI draft parses and its file $refs exist (skipped without PyYAML)."""
    try:
        import yaml
    except ImportError:
        print("skip daemon-openapi.yaml (PyYAML not installed)")
        return 0
    p = CONTRACTS / "daemon-openapi.yaml"
    doc = yaml.safe_load(p.read_text(encoding="utf-8"))
    refs, stack = set(), [doc]
    while stack:
        x = stack.pop()
        if isinstance(x, dict):
            if isinstance(x.get("$ref"), str) and not x["$ref"].startswith("#"):
                refs.add(x["$ref"])
            stack.extend(x.values())
        elif isinstance(x, list):
            stack.extend(x)
    missing = sorted(r for r in refs if not (p.parent / r).resolve().is_file())
    for r in missing:
        print(f"FAIL daemon-openapi.yaml: missing $ref file {r}")
    if not missing:
        print(f"ok   daemon-openapi.yaml ({len(doc.get('paths', {}))} paths)")
    return len(missing)


def load(p: Path):
    return json.loads(p.read_text(encoding="utf-8"))


def check(schema: dict, doc, label: str) -> int:
    errors = sorted(Draft202012Validator(schema).iter_errors(doc), key=lambda e: list(map(str, e.path)))
    for e in errors:
        print(f"FAIL {label}: {'/'.join(map(str, e.path)) or '.'}: {e.message}")
    if not errors:
        print(f"ok   {label}")
    return len(errors)


def uid_key(uid: str):
    """Natural unit order (docs/contracts/export.md §3)."""
    doc, *segs = uid.split(".")
    out = []
    for s in segs:
        num, _, branch = s[1:].partition("_")
        out.append(("APISHY".index(s[0]), int(num), int(branch or 0)))
    return (doc, out)


# Repository files of an export tree that are not export data (docs/contracts/export.md Â§1 lists only
# export.json, laws/ and index/). Matched at the root of the tree only; data files are never skipped.
REPO_DIRS = {".git", ".github", "scripts"}
REPO_FILES = {"README.md", "CITATION.cff", ".gitattributes", ".gitignore", "AGENTS.md", "CLAUDE.md", "LICENSE"}


def is_repo_file(rel: str) -> bool:
    parts = rel.split("/")
    return parts[0] in REPO_DIRS or (len(parts) == 1 and parts[0] in REPO_FILES)


def check_export(root: Path, lean_root: Path | None = None) -> int:
    """Schema of every record, canonical serialization, LF, size limit, sort order, listed files exist."""
    schema = load(HERE / "export.v2.json")
    bad = 0

    def one(defname, doc, label):
        e = list(Draft202012Validator({"$ref": f"#/$defs/{defname}", "$defs": schema["$defs"]}).iter_errors(doc))
        for x in e:
            print(f"FAIL {label}: {'/'.join(map(str, x.path)) or '.'}: {x.message}")
        return len(e)

    def fail(msg):
        print(f"FAIL {msg}")
        return 1

    kinds = {"export.json": "export", "meta.json": "meta", "conversion.json": "conversion", "index.json": "lean_index",
             "quantities.json": "quantities",
             "units": "unit", "refs_out": "ref", "sym": "sym", "vocab": "vocab",
             "clauses": "clause", "notes": "note", "findings": "finding",
             "provenance.json": "provenance", "rules": "rule", "lineage": "lineage"}
    sort_keys = {"lineage": lambda r: uid_key(r["article"]),
                 "rule": lambda r: (uid_key(r["unit"]), r["type"]),
                 "unit": lambda r: uid_key(r["uid"]), "sym": lambda r: uid_key(r["article"]),
                 "vocab": lambda r: r["name"], "clause": lambda r: (uid_key(r["uid"]), r["n"]),
                 "note": lambda r: (uid_key(r["unit"]), r["kind"]), "finding": lambda r: (uid_key(r["unit"]), r["kind"]),
                 "ref": lambda r: (uid_key(r["src"]), r["kind"], r.get("dst") or r.get("dst_law") or "", r.get("span") or [-1, -1])}
    listed = set()
    tsv_kind = {}  # path -> index name, from export.json
    exp = load(root / "export.json")
    for name, paths in exp.get("indexes", {}).items():
        tsv_kind.update((x, name) for x in paths)
    run_key = lambda r: (r["stage"], r["run_id"])  # noqa: E731
    if exp.get("source_runs") != sorted(exp.get("source_runs", []), key=run_key):
        bad += fail("export.json: source_runs not sorted by stage, run_id")
    n = 0
    for p in sorted(x for x in root.rglob("*") if x.is_file()):
        rel = p.relative_to(root).as_posix()
        if is_repo_file(rel):
            continue
        raw = p.read_bytes()
        n += 1
        if len(raw) > 5_000_000 or b"\r" in raw or raw.startswith(b"\xef\xbb\xbf") or not raw.endswith(b"\n"):
            bad += fail(f"{rel}: size, line ending or BOM rule")
        text = raw.decode("utf-8")
        if p.suffix == ".json":
            doc = json.loads(text)
            bad += one(kinds[p.name], doc, rel)
            if text != json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=1) + "\n":
                bad += fail(f"{rel}: not canonical JSON")
            if p.name == "export.json":
                listed.update(x for v in doc.get("indexes", {}).values() for x in v)
            if p.name == "meta.json":
                listed.update(x for v in doc.get("files", {}).values() for x in v)
                if not {run_key(r) for r in doc.get("source_runs", [])} <= {run_key(r) for r in exp["source_runs"]}:
                    bad += fail(f"{rel}: source_runs not a subset of export.json source_runs")
                lean = [x for k, v in doc.get("files", {}).items() if k.startswith("lean_") for x in v]
                if any(not x.startswith(f"laws/{doc.get('sym_group')}/lean/") for x in lean):
                    bad += fail(f"{rel}: lean files must be under laws/<sym_group>/lean/")
        elif p.suffix == ".jsonl":
            kind = kinds[p.name.split(".")[0]]
            rows = [json.loads(ln) for ln in text.split("\n")[:-1]]
            for i, (ln, row) in enumerate(zip(text.split("\n"), rows)):
                bad += one(kind, row, f"{rel}:{i + 1}")
                if ln != json.dumps(row, ensure_ascii=False, sort_keys=True, separators=(",", ":")):
                    bad += fail(f"{rel}:{i + 1}: not canonical")
            if rows != sorted(rows, key=sort_keys[kind]):
                bad += fail(f"{rel}: not sorted")
        elif p.suffix == ".tsv":
            lines = text.split("\n")[:-1]
            if len({ln.count("\t") for ln in lines}) != 1:
                bad += fail(f"{rel}: ragged TSV")
            want = TSV_COLUMNS.get(tsv_kind.get(rel, ""))
            if want is None:
                bad += fail(f"{rel}: TSV not listed in export.json indexes")
            elif lines[0].split("\t") != want.split():
                bad += fail(f"{rel}: header differs from export.md §6")
    if exp.get("lean"):  # split trees: the Lean files are in `lean`, with their own export.json
        if lean_root is None:
            listed = {x for x in listed if "/lean/" not in x}
        else:
            bad += one("lean_export", load(lean_root / "export.json"), "lean export.json")
    bad += sum(fail(f"listed but missing: {x}") for x in sorted(listed)
               if not ((lean_root if lean_root and exp.get("lean") and "/lean/" in x else root) / x).is_file())
    if not bad:
        print(f"ok   export/ ({n} files)")
    return bad


def main() -> int:
    bad = 0
    for p in sorted(HERE.glob("*.v[0-9].json")):
        Draft202012Validator.check_schema(load(p))
    for p in sorted(EXAMPLES.glob("*.json")):
        name = next((v for k, v in BY_PREFIX.items() if p.name.startswith(k)), None)
        if name is None:
            print(f"FAIL {p.name}: no schema for this name")
            bad += 1
            continue
        bad += check(load(HERE / name), load(p), p.name)
        if name == "run.v1.json":
            bad += check_run_links(load(p), p.name)
        if name == "view.v1.json":
            bad += check_view_links(load(p), p.name)
    bad += check_export(EXAMPLES / "export")
    bad += check_openapi()
    print("all examples valid" if not bad else f"{bad} error(s)")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
