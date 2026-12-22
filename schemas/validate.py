#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Validate the contract examples against the schemas. Needs jsonschema.

    python schemas/validate.py
"""
from __future__ import annotations

import fnmatch
import gzip
import hashlib
import json
import re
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
REPO_DIRS = {".git", ".github", "scripts", "docs", "tests", ".pytest_cache", "__pycache__"}
REPO_FILES = {"README.md", "CITATION.cff", ".gitattributes", ".gitignore", "AGENTS.md", "CLAUDE.md", "LICENSE", "requirements.txt"}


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
             "provenance.json": "provenance", "compile_status.json": "compile_status", "rules": "rule", "lineage": "lineage"}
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
        if is_repo_file(rel) or rel.startswith("analyses/"):
            continue  # analyses/ is checked by check_analyses (docs/contracts/export.md §9)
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
    if (root / "analyses" / "manifest.json").is_file():
        bad += check_analyses(root)
    return bad


ANALYSES_RULES = HERE / "analyses.rules.json"
PRIVACY = [re.compile(rb"[A-Za-z]:[\\/]+(?:Users|Documents)"), re.compile(rb"/(?:Users|home|mnt)/[A-Za-z0-9._-]+/"),
           re.compile(rb"\"(?:host|hostname|machine)\"\s*:"), re.compile(rb"[\"'(\s](?:out/runs|\.wt)/")]


STATUS_CC_KEYS = {"row", "target", "kind", "decided", "case_no", "deadline", "legislative_action", "action_date", "part", "raw",
                  "source", "result"}
STATUS_FLAG_KEYS = {"row", "uid", "in_force", "effective", "basis"}
STATUS_KINDS = {"unconstitutional", "nonconforming", "limited_unconstitutional", "limited_constitutional", "other"}


def check_status_file(rel: str, raw: bytes, on_disk: dict, fail) -> int:
    """re/status/ (export.md section 9): index.tsv (law_uid, file) names existing shards; every shard line is a cc or a flag row with
    the documented keys only (no clause text) and belongs to a law the index maps to that shard."""
    bad = 0
    lines = raw.decode("utf-8").split("\n")[:-1]
    if rel == "re/status/index.tsv":
        if not lines or lines[0] != "law_uid\tfile":
            return fail(f"{rel}: header must be law_uid, file")
        for ln in lines[1:]:
            f = ln.split("\t")
            if len(f) != 2 or f[1] not in on_disk or not f[1].startswith("re/status/"):
                bad += fail(f"{rel}: bad row {ln!r}")
        if lines[1:] != sorted(lines[1:]):
            bad += fail(f"{rel}: rows not sorted")
        return bad
    index = on_disk.get("re/status/index.tsv")
    owned = {ln.split("\t")[0] for ln in index.read_text(encoding="utf-8").split("\n")[1:] if ln.split("\t")[-1:] == [rel]} if index else set()
    for i, ln in enumerate(lines, 1):
        r = json.loads(ln)
        kind = r.get("row")
        if kind == "cc":
            extra = set(r) - STATUS_CC_KEYS
            uid = r.get("target")
            if r.get("kind") not in STATUS_KINDS:
                bad += fail(f"{rel}:{i}: unknown kind {r.get('kind')!r}")
        elif kind == "flag":
            extra = set(r) - STATUS_FLAG_KEYS
            uid = r.get("uid")
            if not isinstance(r.get("in_force"), bool) or r.get("basis") not in ("clause", "article", "law"):
                bad += fail(f"{rel}:{i}: flag needs boolean in_force and basis clause, article or law")
        else:
            bad += fail(f"{rel}:{i}: row must be cc or flag")
            continue
        if extra:
            bad += fail(f"{rel}:{i}: keys not published {sorted(extra)} (clause and statute text stay out)")
        if not isinstance(uid, str) or uid.partition(".")[0] not in owned:
            bad += fail(f"{rel}:{i}: uid {uid!r} is not a law the index maps to this file")
    return bad


def check_analyses(root: Path) -> int:
    """analyses/ (export.md §9): manifest schema, files = manifest, sizes and sha256, budgets, holds, privacy, text-free."""
    rules = load(ANALYSES_RULES)
    base = root / "analyses"
    bad = 0

    def fail(msg):
        print(f"FAIL analyses/{msg}")
        return 1

    man = load(base / "manifest.json")
    bad += check(load(HERE / "analyses.v1.json"), man, "analyses/manifest.json")
    if man.get("exporter", {}).get("dirty") is not False:
        bad += fail("manifest.json: exporter.dirty must be false")
    holds = rules["holds"]
    if man.get("holds") != [{"family": h["family"], "files": h["files"], "reason": h["reason"]} for h in holds] + \
            [{"family": h["family"], "columns": h["columns"], "reason": h["reason"]} for h in rules["held_columns"]]:
        bad += fail("manifest.json: holds differ from schemas/analyses.rules.json")
    held_stage = {h["stage"]: h["family"] for h in holds if h.get("stage")}
    for r in man.get("inputs", []):
        if r["stage"] in held_stage:
            bad += fail(f"manifest.json: input {r['run_id']} belongs to held family {held_stage[r['stage']]}")
    listed_sup = {r["run_id"] for r in man.get("superseded_inputs", {}).get("runs", [])}
    for r in man.get("inputs", []):
        if r.get("graph_superseded_by") and r["run_id"] not in listed_sup:
            bad += fail(f"manifest.json: input {r['run_id']} reads a superseded graph run but is not in superseded_inputs")
    for fam in man.get("families", {}):
        if any(h["family"] == fam and h["files"] == ["*"] for h in holds):
            bad += fail(f"manifest.json: held family {fam} is exported")
    for fam, f in man.get("families", {}).items():
        pr = f.get("precision", {})
        if pr.get("lane") is None and pr.get("independent") is None and not pr.get("note"):
            bad += fail(f"manifest.json: family {fam} has no precision block or reason")
        if f.get("kind") == "review_candidates" and "review candidate" not in f.get("label", ""):
            bad += fail(f"manifest.json: family {fam} label must say review candidates")
        for g, lab in f.get("group_labels", {}).items():
            if not lab.startswith("informational"):
                bad += fail(f"manifest.json: family {fam} group {g} label must be informational")
        if pr.get("independent") and pr["independent"].get("judged_by") != "independent":
            bad += fail(f"manifest.json: family {fam} independent block must say judged_by independent")
        # judge details of a held output are never published: no file name, items, selection or seed of it
        ind = pr.get("independent") or {}
        hold_globs = [g for h in holds if h["family"] == fam for g in h["files"]]
        if hold_globs:
            def names_held(text):
                return [t for t in re.findall(r"[\w.\-]+\.tsv", text) if any(fnmatch.fnmatch(t, g) for g in hold_globs)]
            judged_text = " ".join(str(ind.get(k, "")) for k in ("judged_file", "selection"))
            if ind and names_held(judged_text) and not ind.get("held_outputs"):
                bad += fail(f"manifest.json: family {fam} independent block describes a held output")
            if ind.get("held_outputs") and any(k in ind for k in ("items", "judged_file", "selection", "seed")):
                bad += fail(f"manifest.json: family {fam} judge block of held outputs must be totals only")
            shown = json.dumps(f, ensure_ascii=False)
            cj = base / "pa" / fam / "counts.json"
            if cj.is_file():
                shown += cj.read_text(encoding="utf-8")
            if names_held(shown):
                bad += fail(f"{fam}: a held file name appears in the manifest or counts.json")
            if '"items"' in json.dumps(pr.get("independent") or {}) and ind.get("held_outputs"):
                bad += fail(f"manifest.json: family {fam} has item-level judge rows of held outputs")
    listed = {f["path"]: f for f in man.get("files", [])}
    on_disk = {p.relative_to(base).as_posix(): p for p in base.rglob("*") if p.is_file() and p.name != "manifest.json"}
    for rel in sorted(set(on_disk) - set(listed)):
        bad += fail(f"{rel}: on disk but not in the manifest")
    for rel in sorted(set(listed) - set(on_disk)):
        bad += fail(f"{rel}: in the manifest but missing")
    cols_bad = set(rules["forbidden_columns"]) | {c for h in rules["held_columns"] for c in h["columns"]}
    key_res = [(c, re.compile(rb'"' + re.escape(c.encode()) + rb'"\s*:')) for c in sorted(cols_bad)]
    b = rules["budgets"]
    fam_gz: dict[str, int] = {}
    fam_raw: dict[str, int] = {}
    total_raw = 0
    total_gz = 0
    for rel, p in sorted(on_disk.items()):
        raw = p.read_bytes()
        parts = rel.split("/")
        name = parts[-1]
        for g in rules["forbidden_name_globs"]:
            if fnmatch.fnmatch(name, g):
                bad += fail(f"{rel}: forbidden name ({rules['forbidden_name_reason']})")
        if parts[0] == "pa" and len(parts) == 3:
            for h in holds:
                if h["family"] == parts[1] and any(fnmatch.fnmatch(name, g) for g in h["files"]):
                    bad += fail(f"{rel}: held ({h['reason'][:80]})")
        if b"\r" in raw or raw.startswith(b"\xef\xbb\xbf") or not raw.endswith(b"\n"):
            bad += fail(f"{rel}: line ending, BOM or final newline rule")
        limit = b["raw_exceptions"].get(rel, b["per_file_raw_bytes"])
        if len(raw) > limit:
            bad += fail(f"{rel}: {len(raw)} bytes over the {limit} byte file budget")
        gzn = len(gzip.compress(raw, 9, mtime=0))
        if gzn > b["gz_exceptions"].get(rel, b["per_file_gz_bytes"]):
            bad += fail(f"{rel}: {gzn} gzip bytes over the file budget")
        total_gz += gzn
        fam = listed.get(rel, {}).get("family", "?")
        fam_gz[fam] = fam_gz.get(fam, 0) + gzn
        fam_raw[fam] = fam_raw.get(fam, 0) + len(raw)
        total_raw += len(raw)
        m = listed.get(rel)
        if m and (m["bytes"] != len(raw) or m["sha256"] != hashlib.sha256(raw).hexdigest() or m["gz_bytes"] != gzn):
            bad += fail(f"{rel}: size or sha256 differs from the manifest")
        for pat in PRIVACY:
            if pat.search(raw):
                bad += fail(f"{rel}: host name, absolute path or run path")
                break
        if name.endswith(".tsv"):
            header = raw.split(b"\n", 1)[0].decode("utf-8").split("\t")
            for c in header:
                if c in cols_bad:
                    bad += fail(f"{rel}: column {c} is not published")
            lines = raw.decode("utf-8").split("\n")[:-1]
            if len({ln.count("\t") for ln in lines}) != 1:
                bad += fail(f"{rel}: ragged TSV")
            if "title" in header and "article" in header and len(lines) > 1:
                row = lines[1].split("\t")
                if ".A" in row[header.index("article")] and row[header.index("title")]:
                    bad += fail(f"{rel}: article headings are not published")
        else:
            for c, rx in key_res:
                if rx.search(raw):
                    bad += fail(f"{rel}: key {c} is not published")
        if rel.endswith(".json"):
            doc = json.loads(raw)
            if raw.decode("utf-8") != json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n":
                bad += fail(f"{rel}: not canonical JSON")
        elif rel.endswith(".jsonl"):
            for i, ln in enumerate(raw.decode("utf-8").split("\n")[:-1], 1):
                if ln != json.dumps(json.loads(ln), ensure_ascii=False, sort_keys=True, separators=(",", ":")):
                    bad += fail(f"{rel}:{i}: not canonical")
                    break
        if parts[:2] == ["re", "status"]:
            bad += check_status_file(rel, raw, on_disk, fail)
        if parts[:2] == ["pa", "abbrev"] and name.startswith("items"):
            hdr, *rows = [ln.split("\t") for ln in raw.decode("utf-8").split("\n")[:-1]]
            if "label" not in hdr or any(r[hdr.index("kind")] == "before_definition_article"
                                         and r[hdr.index("label")] != "informational" for r in rows):
                bad += fail(f"{rel}: before_definition_article rows must carry the label informational")
        if name == "rule_counts.tsv" and parts[:2] == ["pa", "style"]:
            hdr, *rows = [ln.split("\t") for ln in raw.decode("utf-8").split("\n")[:-1]]
            for r in rows:
                basis = r[hdr.index("basis")]
                if "practice" in basis and basis != "practice (unverified)":
                    bad += fail(f"{rel}: {r[0]} must be labelled practice (unverified)")
    for fam, n in fam_gz.items():
        cap = b["family_gz_bytes"].get(fam)
        if cap is not None and n > cap:
            bad += fail(f"family {fam}: {n} gzip bytes over its budget {cap}")
    for fam, n in fam_raw.items():
        cap = b["family_raw_bytes"].get(fam)
        if cap is not None and n > cap:
            bad += fail(f"family {fam}: {n} raw bytes in git over its budget {cap}")
    if total_raw > b["total_raw_bytes"]:
        bad += fail(f"total {total_raw} raw bytes in git over the budget {b['total_raw_bytes']}")
    if total_gz > b["total_gz_bytes"]:
        bad += fail(f"total {total_gz} gzip bytes over the budget {b['total_gz_bytes']}")
    if not bad:
        print("     raw by family: " + ", ".join(f"{k} {v}" for k, v in sorted(fam_raw.items())))
        print(f"ok   analyses/ ({len(on_disk)} files, {total_raw} raw bytes of {b['total_raw_bytes']}, "
              f"{total_gz} gzip bytes of {b['total_gz_bytes']})")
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
