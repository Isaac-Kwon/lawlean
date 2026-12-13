# SPDX-License-Identifier: Apache-2.0
"""Export of the law map, the parsing-only analyses (PA) and the reader analyses (RE) to `analyses/` of lawlean-data.

    python scripts/export_analyses.py --to <lawlean-data checkout> [--only map pa re] [--run STAGE=RUN_ID …]

Layout (docs/contracts/export.md §9):

    analyses/manifest.json                  inputs with sha256, code commit, budgets, holds, labels, every file with sizes
    analyses/map/lawmap.light.json          first paint: domains, groups, nodes, edges without samples
    analyses/map/lawmap.samples.json        lazy: the sample citations of each edge
    analyses/pa/<family>/…                  tables of one PA run, statute text columns removed, counts.json with precision
    analyses/re/bundles/<law>.jsonl         reading bundles without text: one line per article that has something to show
    analyses/re/impact/<law>.articles.jsonl, <law>.units.jsonl   amendment impact entries
    analyses/re/obligations/<law>.json      obligation sheet records without text

The tree carries no statute text, only analysis (export.md). Which families and columns may not be published is in
schemas/analyses.rules.json, which check_export (schemas/validate.py) reads as well."""
from __future__ import annotations

import concurrent.futures as cf
import fnmatch
import gzip
import hashlib
import json
import os
import re
import subprocess
import sys
from collections import defaultdict
from pathlib import Path
from typing import Callable

from lawlean.export.serial import ExportError, json_line, tsv_line, write_bytes, write_lines
from lawlean.export.sources import ROOT

RULES = json.loads((ROOT / "schemas" / "analyses.rules.json").read_text(encoding="utf-8"))
SCHEMA = "lawlean.analyses/v1"
MAX_RAW = RULES["budgets"]["per_file_raw_bytes"]
WORKSPACE = ROOT.parent.parent if ROOT.parent.name == ".wt" else ROOT.parent
JUDGE_DIR = WORKSPACE / "out" / "judge" / "20261213-pa-independent"

# PA families: run stage, exported files, columns removed (statute text and article headings), the independent
# judge file and what the family is.  A family or file in RULES["holds"] is never exported.
PA = {
    "style": {
        "stage": "survey_style", "judge": "style", "kind": "review_candidates",
        "label": "Rules S01-S07 and S09-S13 are drafting practice (unverified): the exact guidance clause was not "
                 "checked. Hits are review candidates, not errors.",
        "files": {"law_metrics.style.tsv": [], "rule_counts.tsv": [], "by_ministry.tsv": [],
                  "by_promulgation_year.tsv": [], "samples.tsv": ["key", "snippet"]},
    },
    "delegation_scope": {
        "stage": "survey_delegation_scope", "judge": "delegation_scope", "kind": "review_candidates",
        "label": "Classes follow the delegation wording; blanket clauses are review candidates for the "
                 "delegation-specificity requirement, not errors.",
        "files": {"delegations.scope.tsv": ["sentence", "article_title"], "law_metrics.delegation_scope.tsv": [],
                  "by_ministry.tsv": [], "samples.tsv": ["key", "sentence", "article_title"]},
    },
    "network": {
        "stage": "survey_network", "judge": None, "kind": "descriptive_metrics",
        "label": "Network metrics of the reference graph; descriptive, not findings. Community domain mismatches "
                 "are review candidates.",
        "files": {"law_metrics.network.tsv": [], "communities.tsv": [], "community_mismatch.tsv": [],
                  "top_laws.tsv": [], "top_articles.tsv": ["title"]},
    },
    "complexity": {
        "stage": "survey_complexity", "judge": None, "kind": "descriptive_metrics",
        "label": "Complexity metrics computed by rule; descriptive, not findings.",
        "files": {"law_metrics.complexity.tsv": [], "article_metrics.complexity.tsv": ["title"], "by_ministry.tsv": [],
                  "trend_by_year.tsv": [], "top_articles.tsv": ["title"]},
    },
    "boilerplate": {
        "stage": "survey_boilerplate", "judge": "boilerplate", "kind": "review_candidates",
        "label": "Deviants from a cluster's majority form are review candidates; many are fill-in names. "
                 "Statute text is not exported, only the difference.",
        "files": {"law_metrics.boilerplate.tsv": [], "clusters.tsv": ["majority_form"],
                  "deviants.tsv": ["text", "majority_form", "raw_text", "raw_majority"],
                  "yangbeol.tsv": ["text"], "yangbeol_deviants.tsv": ["text"],
                  "samples.tsv": ["key", "text", "majority_form", "raw_text", "raw_majority"]},
    },
    "bodies": {
        "stage": "survey_bodies", "judge": None, "kind": "registry",
        "label": "Registry of bodies named by 설치/둔다 patterns; the lane's own sample judged 17 of 30 registry "
                 "rows correct (generic names are the main miss). The stale/creator_newer flag is not exported.",
        "files": {"bodies.tsv": ["sentence"], "body_edges.tsv": [], "duplicate_names.tsv": [],
                  "near_duplicate_names.tsv": [], "law_metrics.bodies.tsv": []},
    },
}
# Hold-only families: named so the manifest lists them with the reason, and never read.
HELD_FAMILIES = {"penalty": "survey_penalty", "abbrev": "survey_abbrev", "procedure_periods": "survey_procedure_periods"}
SCRUB_KEYS = {"bodies": re.compile(r"creator_newer|stale")}

BUNDLE_DROP = {"text", "sentence", "scope", "raw", "definition", "defined_at", "title", "law_title", "dst_title",
               "label", "lineage", "bytes", "actor_phrase", "effective_clause", "surface"}
OBLIGATION_DROP = {"text", "label", "lineage", "actor_phrase", "surface"}
IMPACT_DROP = {"law_title", "title", "label", "lineage", "surface"}


class Log:
    def __init__(self, fn: Callable[[str], None] | None = None):
        self.fn = fn or (lambda m: print(m, file=sys.stderr, flush=True))

    def __call__(self, msg: str) -> None:
        self.fn(msg)


# ---- helpers ------------------------------------------------------------------------------------------------------

def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def gz_size(data: bytes) -> int:
    return len(gzip.compress(data, 9, mtime=0))


def entry(rel: str, data: bytes, **extra) -> dict:
    return {"path": rel, "bytes": len(data), "gz_bytes": gz_size(data), "sha256": hashlib.sha256(data).hexdigest(), **extra}


def put(root: Path, rel: str, data: bytes, **extra) -> dict:
    write_bytes(root / "analyses", rel, data)
    return entry(rel, data, **extra)


def compact(obj) -> bytes:
    return (json_line(obj) + "\n").encode("utf-8")


def run_dirs(out_root: Path, stage: str) -> list[Path]:
    pat = re.compile(rf"^\d{{8}}-\d{{6}}-{re.escape(stage)}-[0-9a-f]{{4}}$")
    return sorted(p for p in (out_root / "runs").iterdir() if pat.match(p.name))


def newest_run(out_root: Path, stage: str) -> Path:
    """Newest successful run of a stage that no manifest marks as superseded."""
    for p in reversed(run_dirs(out_root, stage)):
        try:
            m = json.loads((p / "manifest.json").read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if m.get("status") == "succeeded" and not m.get("superseded_by"):
            return p
    raise ExportError(f"no adopted (succeeded, not superseded) run of stage {stage}")


def read_tsv(p: Path) -> tuple[list[str], list[list[str]]]:
    lines = p.read_text(encoding="utf-8").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    return lines[0].split("\t"), [ln.split("\t") for ln in lines[1:]]


def scrub(obj, pattern: re.Pattern):
    if isinstance(obj, dict):
        return {k: scrub(v, pattern) for k, v in obj.items() if not pattern.search(k)}
    if isinstance(obj, list):
        return [scrub(v, pattern) for v in obj]
    return obj


def drop_keys(obj, keys: set[str]):
    if isinstance(obj, dict):
        return {k: drop_keys(v, keys) for k, v in obj.items() if k not in keys}
    if isinstance(obj, list):
        return [drop_keys(v, keys) for v in obj]
    return obj


def is_held(family: str, rel: str) -> dict | None:
    for h in RULES["holds"]:
        if h["family"] == family and any(fnmatch.fnmatch(rel, g) for g in h["files"]):
            return h
    return None


def clean_name(rel: str) -> None:
    for g in RULES["forbidden_name_globs"]:
        if fnmatch.fnmatch(rel.rpartition("/")[2], g):
            raise ExportError(f"{rel}: matches the forbidden name pattern {g}: {RULES['forbidden_name_reason']}")


def source_ref(run: Path, files: dict[str, str]) -> dict:
    return {"run_id": run.name, "stage": run.name[16:-5],
            "manifest_sha256": sha256_file(run / "manifest.json"), "files": dict(sorted(files.items()))}


# ---- law map ------------------------------------------------------------------------------------------------------

def export_map(root: Path, out_root: Path, run_id: str | None, log: Log):
    run = out_root / "runs" / run_id if run_id else newest_run(out_root, "lawmap")
    src = run / "lawmap.json"
    d = json.loads(src.read_bytes())
    cols = d["edge_columns"]
    if cols[-1] != "samples":
        raise ExportError("lawmap.json: expected the last edge column to be samples")
    light = {k: v for k, v in d.items() if k not in ("edges", "edge_columns")}
    light["edge_columns"] = cols[:-1]
    light["edges"] = [e[:-1] for e in d["edges"]]
    light["samples_file"] = "lawmap.samples.json"
    samples = {f"{e[0]}|{e[1]}|{e[2]}": e[-1] for e in d["edges"] if e[-1]}
    files = [put(root, "map/lawmap.light.json", compact(light), rows=len(light["edges"]), nodes=len(light["nodes"])),
             put(root, "map/lawmap.samples.json", compact({"key": "src|dst|kind", "samples": samples}),
                 rows=len(samples))]
    log(f"map: {len(light['nodes'])} nodes, {len(light['edges'])} edges, {len(samples)} edges with samples")
    return files, source_ref(run, {"lawmap.json": sha256_file(src)}), run


# ---- PA ----------------------------------------------------------------------------------------------------------

def independent_block(name: str | None, family: str) -> dict | None:
    if name is None:
        return None
    p = JUDGE_DIR / f"{name}.json"
    if not p.is_file():
        raise ExportError(f"independent judge file missing: {p.name}")
    j = json.loads(p.read_text(encoding="utf-8"))
    c = j["counts"]
    return {"judged_by": "independent", "date": "2026-12-13", "seed": j["seed"], "sample_n": sum(c.values()),
            "correct": c.get("correct", 0), "partly": c.get("partly", 0), "wrong": c.get("wrong", 0),
            "selection": j["selection"], "judged_run": j["run_id"],
            "items": [{"uid": it["id"].split("|")[0], "verdict": it["verdict"], "reason": it["reason"]}
                      for it in j["items"]]}


def precision_block(family: str, spec: dict, counts: dict) -> dict:
    lane = counts.get("precision")
    if family == "bodies" and lane:   # the stale group is held with the flag; totals without it
        groups = {k: v for k, v in lane["by_group"].items() if k != "stale"}
        lane = dict(lane, by_group=groups)
        for k in ("correct", "partly", "wrong", "sample_n"):
            lane[k] = sum(g[k] for g in groups.values())
    ind = independent_block(spec["judge"], family)
    if lane is None and ind is None:
        note = "not a detection: descriptive metrics; no precision sample was drawn" if spec["kind"] == "descriptive_metrics" \
            else "no precision sample recorded"
        return {"lane": None, "independent": None, "note": note}
    if ind is None:
        return {"lane": lane, "independent": None, "note": "no independent sample for the exported groups"}
    return {"lane": lane, "independent": ind, "note": "lane = self-judged by the stage's lane; independent = judge "
            "with a seeded sample that excludes the lane's items"}


def pa_family(root: Path, out_root: Path, family: str, spec: dict, override: str | None, log: Log):
    run = out_root / "runs" / override if override else newest_run(out_root, spec["stage"])
    srcs, files, columns = {}, [], {}
    names = list(spec["files"])
    for name in names + ["stats.json", "counts.json"]:
        rel = f"{family}/{name}"
        h = is_held(family, name)
        if h:
            log(f"pa/{family}: {name} held ({h['reason'][:60]}…)")
            continue
        clean_name(rel)
        p = run / name
        if not p.is_file():
            raise ExportError(f"{run.name}: expected file {name}")
        srcs[name] = sha256_file(p)
        if name == "counts.json":
            counts = json.loads(p.read_bytes())
        elif name == "stats.json":
            stats = json.loads(p.read_bytes())
    pat = SCRUB_KEYS.get(family)
    counts_out = {k: v for k, v in counts.items() if k != "precision"}
    stats_out = stats
    if pat:
        counts_out, stats_out = scrub(counts_out, pat), scrub(stats, pat)
    counts_out["precision"] = precision_block(family, spec, counts)
    files.append(put(root, f"pa/{family}/counts.json", compact(counts_out)))
    files.append(put(root, f"pa/{family}/stats.json", compact(stats_out)))
    held_cols = {c for hc in RULES["held_columns"] if hc["family"] == family for c in hc["columns"]}
    for name in names:
        if is_held(family, name):
            continue
        drop = set(spec["files"][name]) | held_cols
        header, rows = read_tsv(run / name)
        keep = [i for i, c in enumerate(header) if c not in drop]
        stem, _, ext = name.rpartition(".")
        lines = ["\t".join(r[i] for i in keep) for r in rows]
        # keep the source cell text as written (already escaped by the run's writer)
        names_out = write_lines(root / "analyses", f"pa/{family}/{name}", lines, "\t".join(header[i] for i in keep),
                                max_bytes=MAX_RAW)
        for n in names_out:
            data = (root / "analyses" / n).read_bytes()
            files.append(entry(n, data, family=family))
        columns[name] = [header[i] for i in keep]
        log(f"pa/{family}/{name}: {len(rows)} rows, columns dropped: {sorted(set(header) & drop) or '-'}")
    for f in files:
        f["family"] = family
    return files, source_ref(run, srcs), run, precision_block(family, spec, counts), columns


# ---- RE ----------------------------------------------------------------------------------------------------------

def _bundle_law(args):
    root, src, law = args
    raw = Path(src).read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    recs = [json.loads(ln) for ln in raw.decode("utf-8").split("\n") if ln]
    # law-level parts of `effective` are the same on every article: stored once in the header line
    eff = [r.get("effective") or {} for r in recs]
    common = {}
    if eff:
        for k in set().union(*eff):
            vals = [json.dumps(e.get(k), sort_keys=True) for e in eff]
            if len(set(vals)) == 1 and k in eff[0]:
                common[k] = eff[0][k]
    common = drop_keys(common, BUNDLE_DROP)
    lines, kept = [json_line({"kind": "law", "law": law, "effective": common})], 0
    for r in recs:
        if not r.get("parts"):
            continue
        r = drop_keys({k: v for k, v in r.items() if k != "law"}, BUNDLE_DROP)
        r["effective"] = {k: v for k, v in r.get("effective", {}).items() if k not in common}
        lines.append(json_line(r))
        kept += 1
    names = write_lines(root / "analyses", f"re/bundles/{law}.jsonl", lines, None, max_bytes=MAX_RAW)
    out = [entry(n, (root / "analyses" / n).read_bytes(), family="re_bundles") for n in names]
    return law, sha, out, len(recs), kept


def _group_lines(src: Path, drop: set[str], key: Callable[[dict], str]):
    law, lines = None, []
    with src.open("rb") as f:
        for ln in f:
            r = json.loads(ln)
            k = key(r)
            if k != law and lines:
                yield law, lines
                lines = []
            law = k
            lines.append(json_line(drop_keys(r, drop)))
    if lines:
        yield law, lines


def export_re_impact(root: Path, run: Path, log: Log):
    files, srcs = [], {}
    for name, suffix in (("impact_articles.jsonl", "articles"), ("impact_units.jsonl", "units")):
        src = run / name
        srcs[name] = sha256_file(src)
        seen, n = set(), 0
        bylaw: dict[str, list[str]] = defaultdict(list)
        for law, lines in _group_lines(src, IMPACT_DROP, lambda r: r["uid"].split(".")[0]):
            bylaw[law] += lines
        for law in sorted(bylaw):
            names = write_lines(root / "analyses", f"re/impact/{law}.{suffix}.jsonl", bylaw[law], None, max_bytes=MAX_RAW)
            for nm in names:
                files.append(entry(nm, (root / "analyses" / nm).read_bytes(), family="re_impact"))
            n += len(bylaw[law])
        log(f"re/impact {suffix}: {n} records in {len(bylaw)} laws")
    return files, srcs


def _obligation_law(args):
    root, src = args
    raw = Path(src).read_bytes()
    d = drop_keys(json.loads(raw), OBLIGATION_DROP)
    law = d["law"]
    data = compact(d)
    if len(data) > MAX_RAW:
        raise ExportError(f"obligations/{law}.json is {len(data)} bytes")
    write_bytes(root / "analyses", f"re/obligations/{law}.json", data)
    return law, hashlib.sha256(raw).hexdigest(), entry(f"re/obligations/{law}.json", data, family="re_obligations")


def export_re(root: Path, out_root: Path, overrides: dict, workers: int, log: Log, progress):
    runs = {s: (out_root / "runs" / overrides[s] if s in overrides else newest_run(out_root, s))
            for s in ("reader_bundle", "reader_impact", "reader_obligations")}
    files, inputs = [], []
    # bundles
    bdir = runs["reader_bundle"] / "bundles"
    todo = [(root, str(p), p.stem) for p in sorted(bdir.glob("L*.jsonl"))]
    shas, nrec, nkept = {}, 0, 0
    with cf.ProcessPoolExecutor(workers) as ex:
        for i, (law, sha, out, n, kept) in enumerate(ex.map(_bundle_law, todo, chunksize=8), 1):
            shas[law] = sha
            files += out
            nrec += n
            nkept += kept
            progress("bundles", i, len(todo))
    digest = hashlib.sha256("".join(f"{k} {v}\n" for k, v in sorted(shas.items())).encode()).hexdigest()
    inputs.append(source_ref(runs["reader_bundle"], {"bundles/": digest}))
    log(f"re/bundles: {len(todo)} laws, {nrec} articles, {nkept} with content kept")
    # impact
    f2, s2 = export_re_impact(root, runs["reader_impact"], log)
    files += f2
    inputs.append(source_ref(runs["reader_impact"], s2))
    progress("impact", 1, 1)
    # obligations
    odir = runs["reader_obligations"] / "obligations"
    todo = [(root, str(p)) for p in sorted(odir.glob("L*.json"))]
    shas = {}
    with cf.ProcessPoolExecutor(workers) as ex:
        for i, (law, sha, e) in enumerate(ex.map(_obligation_law, todo, chunksize=16), 1):
            shas[law] = sha
            files.append(e)
            progress("obligations", i, len(todo))
    digest = hashlib.sha256("".join(f"{k} {v}\n" for k, v in sorted(shas.items())).encode()).hexdigest()
    inputs.append(source_ref(runs["reader_obligations"], {"obligations/": digest}))
    return files, inputs, runs


# ---- manifest ------------------------------------------------------------------------------------------------------

def code_state() -> tuple[str, bool]:
    def git(*a):
        return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True, check=True).stdout
    return git("rev-parse", "HEAD").strip(), bool(git("status", "--porcelain", "--", "lawlean", "schemas", "scripts").strip())


def corpus_pin(run: Path) -> str:
    m = json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    return m["corpus"]["pins"][0]["commit"]


def export_analyses(dest: Path, out_root: Path, only: set[str], overrides: dict[str, str], workers: int = 0,
                    log: Callable[[str], None] | None = None, progress: Callable[[str, int, int], None] | None = None,
                    allow_dirty: bool = False) -> dict:
    log = Log(log)
    progress = progress or (lambda *_: None)
    commit, dirty = code_state()
    if dirty and not allow_dirty:
        raise ExportError("uncommitted changes under lawlean/, schemas/ or scripts/: commit first (the manifest records dirty=false)")
    old = dest / "analyses" / "manifest.json"
    if old.is_file():
        for f in json.loads(old.read_text(encoding="utf-8")).get("files", []):
            (dest / "analyses" / f["path"]).unlink(missing_ok=True)
    root = dest
    files, inputs, families, pins = [], [], {}, set()
    judge_inputs = {}
    if "map" in only:
        f, ref, run = export_map(root, out_root, overrides.get("lawmap"), log)
        files += [dict(x, family="map") for x in f]
        inputs.append(ref)
        pins.add(corpus_pin(run))
    if "pa" in only:
        for family, spec in PA.items():
            f, ref, run, prec, cols = pa_family(root, out_root, family, spec, overrides.get(spec["stage"]), log)
            files += f
            inputs.append(ref)
            pins.add(corpus_pin(run))
            families[family] = {"stage": spec["stage"], "run_id": run.name, "kind": spec["kind"], "label": spec["label"],
                                "precision": prec, "files": sorted(c for c in cols), "columns": cols}
            if spec["judge"]:
                jp = JUDGE_DIR / f"{spec['judge']}.json"
                judge_inputs[jp.name] = sha256_file(jp)
    if "re" in only:
        f, ri, runs = export_re(root, out_root, overrides, workers or (os.cpu_count() or 2), log, progress)
        files += f
        inputs += ri
        pins |= {corpus_pin(r) for r in runs.values()}
    if len(pins) > 1:
        raise ExportError(f"inputs come from different corpus pins: {sorted(pins)}")
    files.sort(key=lambda x: x["path"])
    by_family: dict[str, dict] = {}
    for x in files:
        b = by_family.setdefault(x["family"], {"files": 0, "bytes": 0, "gz_bytes": 0})
        b["files"] += 1
        b["bytes"] += x["bytes"]
        b["gz_bytes"] += x["gz_bytes"]
    total = {"files": len(files), "bytes": sum(x["bytes"] for x in files), "gz_bytes": sum(x["gz_bytes"] for x in files)}
    held = [{"family": h["family"], "files": h["files"], "reason": h["reason"]} for h in RULES["holds"]] + \
           [{"family": h["family"], "columns": h["columns"], "reason": h["reason"]} for h in RULES["held_columns"]]
    doc = {
        "schema": SCHEMA,
        "corpus_pins": [{"commit": c, "name": "legalize-kr"} for c in sorted(pins)],
        "exporter": {"commit": commit, "dirty": dirty},
        "inputs": sorted(inputs, key=lambda r: (r["stage"], r["run_id"])),
        "judge_inputs": [{"file": k, "sha256": v} for k, v in sorted(judge_inputs.items())],
        "budgets": RULES["budgets"],
        "holds": held,
        "labels": {"findings": "review candidates, not errors", "statute_text": "not exported; read from the pinned corpus",
                   "precision": "lane = self-judged by the stage's lane; independent = judged by an independent seeded sample"},
        "families": dict(sorted(families.items())),
        "by_family": dict(sorted(by_family.items())),
        "total": total,
        "files": files,
    }
    write_bytes(root / "analyses", "manifest.json",
                (json.dumps(doc, ensure_ascii=False, sort_keys=True, indent=1) + "\n").encode("utf-8"))
    log(f"analyses: {total['files']} files, {total['bytes']} bytes, {total['gz_bytes']} gzip bytes")
    return doc
