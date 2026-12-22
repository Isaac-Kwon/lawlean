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
    analyses/re/status/<nnn>.jsonl          court status rows and clause-level in-force flags (RV5b, export/status.py)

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
JUDGE_DIRS = {"r1": WORKSPACE / "out" / "judge" / "20261213-pa-independent",
              "r2": WORKSPACE / "out" / "judge" / "20261213-pa-independent-r2",
              "r3": WORKSPACE / "out" / "judge" / "20261213-pa-independent-r3"}

# PA families: run stage, exported files, columns removed (statute text and article headings), the independent
# judge file and what the family is.  A family or file in RULES["holds"] is never exported.
PA = {
    "style": {
        "stage": "survey_style", "judge": "r1/style", "kind": "review_candidates",
        "label": "Rules S01-S07 and S09-S13 are drafting practice (unverified): the exact guidance clause was not "
                 "checked. Hits are review candidates, not errors.",
        "files": {"law_metrics.style.tsv": [], "rule_counts.tsv": [], "by_ministry.tsv": [],
                  "by_promulgation_year.tsv": [], "samples.tsv": ["key", "snippet"]},
    },
    "delegation_scope": {
        "stage": "survey_delegation_scope", "judge": "r1/delegation_scope", "kind": "review_candidates",
        "label": "Classes follow the delegation wording; blanket clauses are review candidates for the "
                 "delegation-specificity requirement, not errors.",
        "files": {"delegations.scope.tsv": ["sentence", "article_title", "law", "law_kind", "ministry"], "law_metrics.delegation_scope.tsv": [],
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
        "stage": "survey_boilerplate", "judge": "r3/boilerplate", "kind": "review_candidates",
        "label": "Deviants from a cluster's majority form are review candidates; many are fill-in names. "
                 "Statute text is not exported, only the difference.",
        "files": {"law_metrics.boilerplate.tsv": [], "clusters.tsv": ["majority_form"],
                  "deviants.tsv": ["text", "majority_form", "raw_text", "raw_majority"],
                  "yangbeol.tsv": ["text", "title"], "yangbeol_deviants.tsv": ["text", "title"],
                  "samples.tsv": ["key", "text", "majority_form", "raw_text", "raw_majority"]},
    },
    "bodies": {
        "stage": "survey_bodies", "judge": "r3/bodies", "kind": "registry",
        "label": "Registry of bodies named by 설치/둔다 patterns; the lane's own sample judged 17 of 30 registry "
                 "rows correct (generic names are the main miss). The stale/creator_newer flag is not exported.",
        "files": {"bodies.tsv": ["sentence"], "body_edges.tsv": [], "duplicate_names.tsv": [],
                  "near_duplicate_names.tsv": [], "law_metrics.bodies.tsv": [], "samples.tsv": ["key", "sentence"]},
    },
    "abbrev": {
        "stage": "survey_abbrev", "judge": "r3/abbrev", "kind": "review_candidates",
        "label": "Defined-term and abbreviation consistency review candidates. before_definition_article rows are "
                 "informational: citing an article by its number before the definition is normal drafting, not a "
                 "defect. The other groups are review candidates.",
        "group_labels": {"before_definition_article": "informational"},
        "files": {"law_metrics.abbrev.tsv": [], "by_ministry.tsv": [],
                  "items.tsv": ["evidence", "law", "ministry"], "samples.tsv": ["key", "evidence", "sentence"]},
    },
    "penalty": {
        "stage": "survey_penalty", "judge": "r2/penalty", "kind": "review_candidates",
        "label": "Penalty maxima per law (prison months, fine, 과태료) as read from the sanction records; "
                 "unusual values are review candidates, not errors. The outlier and ratio outputs "
                 "are not exported until the owner confirms the ratio.",
        "files": {"law_metrics.penalty.tsv": [], "fine_caps.tsv": []},
    },
    "procedure_periods": {
        "stage": "survey_procedure_periods", "judge": "r2/procedure_periods", "kind": "review_candidates",
        "label": "Periods grouped by the procedure they are bound to; outliers are review candidates, not errors.",
        "files": {"law_metrics.procedure_periods.tsv": [], "distribution.tsv": [], "outliers.tsv": ["sentence", "law", "law_kind", "ministry"],
                  "periods.items.tsv": ["sentence", "law", "law_kind", "ministry"], "samples.tsv": ["key", "sentence"]},
    },
}
# Hold-only families: named so the manifest lists them with the reason, and never read.
SCRUB_KEYS = {"bodies": re.compile(r"creator_newer|stale"),
              "penalty": re.compile(r"ratio|scatter|provisional|outlier|judged")}
# precision groups of the lane's block that belong to files that are not exported
PRECISION_DROP = {"bodies": {"stale"}, "penalty": {"ratio_outside", "outlier"}}
HELD_NOTE = "outputs held pending review"

BUNDLE_DROP = {"article", "law_kind", "parts", "n_lower_articles", "n_used", "n_admrule", "n_ordinance", "n_mentions",
               "match", "phrase", "text", "sentence", "scope", "raw", "definition", "defined_at", "title", "law_title", "dst_title",
               "label", "lineage", "bytes", "actor_phrase", "effective_clause", "surface"}
OBLIGATION_DROP = {"text", "label", "lineage", "actor_phrase", "surface", "article", "where"}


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
        if m.get("status") in ("succeeded", "ok") and not m.get("superseded_by"):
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


# keys that name a category but collide with a column that is never published (the name check is on keys)
RENAME_KEYS = {"procedure_periods": {"sentence": "in_sentence"}}


def rename_keys(obj, names: dict[str, str]):
    if isinstance(obj, dict):
        return {names.get(k, k): rename_keys(v, names) for k, v in obj.items()}
    if isinstance(obj, list):
        return [rename_keys(v, names) for v in obj]
    return obj


HTML_TAG = re.compile(r"</?(?:img|a|br|table|tr|td|span|div|p|font)\b[^>]*(?:>|$)", re.I)


def strip_markup(obj):
    """Cuts opening, closing and self-closing tags out of strings (a truncated image tag in the source text is not a label)."""
    if isinstance(obj, str):
        return HTML_TAG.sub("", obj).rstrip() if "<" in obj else obj
    if isinstance(obj, dict):
        return {k: strip_markup(v) for k, v in obj.items()}
    if isinstance(obj, list):
        return [strip_markup(v) for v in obj]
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


def _run_manifest(run: Path) -> dict:
    try:
        return json.loads((run / "manifest.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def source_ref(run: Path, files: dict[str, str]) -> dict:
    """An input of the export: the run, the code that made it, and the graph run it read (with the note when
    that graph run has been superseded since)."""
    m = _run_manifest(run)
    code = m.get("code") or {}
    params = m.get("params") or {}
    graph = params.get("graph_run") or (params.get("input_runs") or {}).get("graph")
    ref = {"run_id": run.name, "stage": run.name[16:-5],
           "manifest_sha256": sha256_file(run / "manifest.json"), "files": dict(sorted(files.items())),
           "code_commit": code.get("commit") or m.get("code_commit"), "code_dirty": code.get("dirty")}
    if graph:
        ref["graph_run"] = graph
        newer = _run_manifest(run.parent / graph).get("superseded_by")
        if newer:
            ref["graph_superseded_by"] = newer
    return ref


# ---- law map ----------------------------------------------------------------------------------------------------

LEVELS = [{"id": "law", "ko": "법률"}, {"id": "presidential_decree", "ko": "대통령령"},
          {"id": "pm_decree", "ko": "총리령·각령"}, {"id": "ministry_decree", "ko": "부령"},
          {"id": "rule", "ko": "규칙"}, {"id": "admrule", "ko": "행정규칙"}, {"id": "ordinance", "ko": "조례"}]


def node_level(kind: str) -> str:
    """The level of a map node from the kind string of the corpus (the viewer reads `level`, not `kind`)."""
    if kind == "대통령령":
        return "presidential_decree"
    if kind in ("총리령", "각령"):
        return "pm_decree"
    if kind.endswith("부령") or kind == "경제기획원령":
        return "ministry_decree"
    if kind.endswith("규칙"):
        return "rule"
    return "law"


def instrument_level(text: str) -> str | None:
    """Level of a delegation target named only by its instrument word (no resolved id)."""
    if text in ("조례", "교육규칙"):
        return "ordinance"
    if text in ("고시", "훈령", "예규", "지침", "정관", "공고", "규정"):
        return "admrule"
    if text in ("대통령령", "총리령", "각령"):
        return "decree"
    if text.endswith("부령"):
        return "ministry_decree"
    if text.endswith("규칙"):
        return "institution_rule"
    return None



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
    # the node lineage (how a node got its domain, parent and source file) is only read when a node is opened
    lineage = {n["uid"]: n["lineage"] for n in light["nodes"] if n.get("lineage")}
    light["nodes"] = [{k: v for k, v in n.items() if k != "lineage"} for n in light["nodes"]]
    light["node_lineage_file"] = "lawmap.lineage.json"
    for n in light["nodes"]:
        n["level"] = node_level(n.get("kind") or "")
    light["levels"] = LEVELS
    samples = {f"{e[0]}|{e[1]}|{e[2]}": e[-1] for e in d["edges"] if e[-1]}
    files = [put(root, "map/lawmap.light.json", compact(light), rows=len(light["edges"]), nodes=len(light["nodes"])),
             put(root, "map/lawmap.samples.json", compact({"key": "src|dst|kind", "samples": samples}),
                 rows=len(samples)),
             put(root, "map/lawmap.lineage.json", compact({"key": "node uid", "lineage": lineage}), rows=len(lineage))]
    log(f"map: {len(light['nodes'])} nodes, {len(light['edges'])} edges, {len(samples)} edges with samples")
    return files, source_ref(run, {"lawmap.json": sha256_file(src)}), run


DELEG_COLS = ["law", "decree", "ministry_decree", "institution_rule", "admrule", "ordinance", "unresolved"]
_NODE_TO_DELEG = {"law": "law", "presidential_decree": "decree", "pm_decree": "decree",
                  "ministry_decree": "ministry_decree", "rule": "institution_rule"}


def deleg_level(low: dict, node_level_of: dict[str, str]) -> str:
    dst = low.get("dst") or ""
    if dst[:1] == "L" and dst in node_level_of:
        return _NODE_TO_DELEG[node_level_of[dst]]
    if dst[:1] == "R":
        return "admrule"
    if dst[:1] == "O":
        return "ordinance"
    return instrument_level(low.get("instrument") or low.get("target_kind") or "") or "unresolved"


def export_delegation_levels(root: Path, impact_run: Path, nodes: list[dict], log: Log) -> list[dict]:
    """Delegations of each law by the level of the target (the `lower` rows of the impact articles): one row per
    domain and one per law. Counts rows of kind delegation, the same rows the impact files list."""
    lvl = {n["uid"]: n["level"] for n in nodes}
    dom = {n["uid"]: n.get("domain") or "" for n in nodes}
    by_law: dict[str, dict[str, int]] = {}
    with (impact_run / "impact_articles.jsonl").open("rb") as f:
        for ln in f:
            r = json.loads(ln)
            law = r["uid"].split(".")[0]
            for x in r.get("lower", []):
                if x.get("kind") == "delegation":
                    c = by_law.setdefault(law, {k: 0 for k in DELEG_COLS})
                    c[deleg_level(x, lvl)] += 1
    by_dom: dict[str, dict[str, int]] = {}
    for law, c in by_law.items():
        d = by_dom.setdefault(dom.get(law, ""), {k: 0 for k in DELEG_COLS})
        for k, v in c.items():
            d[k] += v

    def table(key: str, rows: dict[str, dict[str, int]]) -> bytes:
        out = ["\t".join([key] + DELEG_COLS + ["total"])]
        for k in sorted(rows):
            out.append("\t".join([k] + [str(rows[k][c]) for c in DELEG_COLS] + [str(sum(rows[k].values()))]))
        return ("\n".join(out) + "\n").encode("utf-8")

    files = [put(root, "map/delegation_levels.by_domain.tsv", table("domain", by_dom), family="map", rows=len(by_dom)),
             put(root, "map/delegation_levels.by_law.tsv", table("law_uid", by_law), family="map", rows=len(by_law))]
    log(f"map/delegation_levels: {len(by_law)} laws, {len(by_dom)} domains, "
        f"{sum(sum(c.values()) for c in by_law.values())} delegations")
    return files


def map_nodes(root: Path) -> list[dict]:
    p = root / "analyses" / "map" / "lawmap.light.json"
    return json.loads(p.read_bytes())["nodes"] if p.is_file() else []


# ---- PA ----------------------------------------------------------------------------------------------------------

def independent_block(name: str | None, family: str) -> dict | None:
    if name is None:
        return None
    rnd, _, nm = name.partition("/")
    p = JUDGE_DIRS[rnd] / f"{nm}.json"
    if not p.is_file():
        raise ExportError(f"independent judge file missing: {p.name}")
    j = json.loads(p.read_text(encoding="utf-8"))
    c = j["counts"]
    held_names = " ".join(str(j.get(k, "")) for k in ("file", "selection"))
    if any(is_held(family, tok.strip("()+,")) for tok in held_names.split()):
        # a sample of held outputs: totals only, no file names, items or selection that would describe them
        return {"judged_by": "independent", "held_outputs": True, "date": "2026-12-13", "sample_n": sum(c.values()),
                "correct": c.get("correct", 0), "partly": c.get("partly", 0), "wrong": c.get("wrong", 0),
                "round": 2 if name.startswith("r2/") else 1, "judged_run": j["run_id"], "note": HELD_NOTE}
    return {"judged_by": "independent", "date": "2026-12-13", "seed": j["seed"], "sample_n": sum(c.values()),
            "correct": c.get("correct", 0), "partly": c.get("partly", 0), "wrong": c.get("wrong", 0),
            "selection": j["selection"], "judged_run": j["run_id"], "judged_file": j["file"],
            "round": 2 if name.startswith("r2/") else 1,
            "items": [{"uid": it["id"].split("|")[0], "verdict": it["verdict"], "reason": it["reason"]}
                      for it in j["items"]]}


def _verdicts(b: dict) -> str:
    parts = [f"{b['correct']} of {b['sample_n']} correct"]
    if b.get("partly"):
        parts.append(f"{b['partly']} partly")
    if b.get("wrong"):
        parts.append(f"{b['wrong']} wrong")
    return ", ".join(parts)


def precision_label(prec: dict, spec: dict) -> dict:
    """Display text of a family's precision, so a viewer does not carry its own wording."""
    lane, ind = prec.get("lane"), prec.get("independent")
    out = {"lane": None, "independent": None}
    if lane:
        out["lane"] = f"self-judged by the stage's lane ({lane['date']}): {_verdicts(lane)}"
    if ind and ind.get("held_outputs"):
        out["independent"] = (f"independent sample of held outputs, round {ind['round']} ({ind['date']}): "
                              f"{_verdicts(ind)}; {HELD_NOTE}, so it does not describe the published tables")
    elif ind:
        out["independent"] = (f"independent seeded sample, round {ind['round']} ({ind['date']}): {_verdicts(ind)}; "
                              f"judged on {ind['judged_file']}")
    if prec.get("lane_note"):
        out["lane"] = prec["lane_note"]
    out["text"] = "; ".join(v for v in (out["lane"], out["independent"]) if v) or prec["note"]
    return out


def precision_block(family: str, spec: dict, counts: dict) -> dict:
    lane = counts.get("precision")
    lane_note = None
    if lane and family in PRECISION_DROP:   # groups of files that are held; totals without them
        groups = {k: v for k, v in lane["by_group"].items() if k not in PRECISION_DROP[family]}
        if groups:
            lane = dict(lane, by_group=groups)
            for k in ("correct", "partly", "wrong", "sample_n"):
                lane[k] = sum(g[k] for g in groups.values())
        else:
            lane = None
            lane_note = ("none for the published tables: the stage's own sample covered only held outputs "
                         "(" + HELD_NOTE + ")")
    ind = independent_block(spec["judge"], family)
    if lane is None and ind is None:
        note = "not a detection: descriptive metrics; no precision sample was drawn" if spec["kind"] == "descriptive_metrics" \
            else "no precision sample recorded"
        return {"lane": None, "independent": None, "note": note}
    if ind is None:
        return {"lane": lane, "independent": None, "note": "no independent sample for the exported groups"}
    out = {"lane": lane, "independent": ind, "note": "lane = self-judged by the stage's lane; independent = judge "
           "with a seeded sample that excludes the lane's items"}
    if lane_note:
        out["lane_note"] = lane_note
    return out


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
    if family in RENAME_KEYS:
        counts_out = rename_keys(counts_out, RENAME_KEYS[family])
        stats_out = rename_keys(stats_out, RENAME_KEYS[family])
    counts_out["precision"] = precision_block(family, spec, counts)
    if spec.get("group_labels"):
        counts_out["group_labels"] = spec["group_labels"]
    files.append(put(root, f"pa/{family}/counts.json", compact(counts_out)))
    files.append(put(root, f"pa/{family}/stats.json", compact(stats_out)))
    held_cols = {c for hc in RULES["held_columns"] if hc["family"] == family for c in hc["columns"]}
    for name in names:
        if is_held(family, name):
            continue
        drop = set(spec["files"][name]) | held_cols
        header, rows = read_tsv(run / name)
        if "article" in header and "uid" in header:   # article == uid on every row: stored once
            a, u = header.index("article"), header.index("uid")
            if all(r[a] == r[u] for r in rows):
                drop.add("article")
        keep = [i for i, c in enumerate(header) if c not in drop]
        stem, _, ext = name.rpartition(".")
        out_header = [header[i] for i in keep]
        if name.startswith("law_metrics.") and out_header[0] == "uid":   # one key name in every law_metrics table
            out_header[0] = "law_uid"
        lines = ["\t".join(strip_markup(r[i]) for i in keep) for r in rows]
        if name == "items.tsv" and spec.get("group_labels") and "kind" in header:   # label column of the groups
            k = header.index("kind")
            out_header.append("label")
            lines = [ln + "\t" + spec["group_labels"].get(r[k], "review_candidate") for ln, r in zip(lines, rows)]
        # keep the source cell text as written (already escaped by the run's writer)
        names_out = write_lines(root / "analyses", f"pa/{family}/{name}", lines, "\t".join(out_header),
                                max_bytes=MAX_RAW)
        for n in names_out:
            data = (root / "analyses" / n).read_bytes()
            files.append(entry(n, data, family=family))
        columns[name] = out_header
        log(f"pa/{family}/{name}: {len(rows)} rows, columns dropped: {sorted(set(header) & drop) or '-'}")
    for f in files:
        f["family"] = family
    return files, source_ref(run, srcs), run, precision_block(family, spec, counts), columns


# ---- RE ----------------------------------------------------------------------------------------------------------

SHARD_CAP = 1_000_000   # raw bytes of a shard that holds several laws (one fetch of the viewer)


def lean(obj):
    """Drops null, false, empty and "" values: a reader treats an absent key as empty/false (export.md §9)."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            v = lean(v)
            if v is None or v is False or v == [] or v == {} or v == "":
                continue
            out[k] = v
        return out
    if isinstance(obj, list):
        return [lean(v) for v in obj]
    return obj


WHY_CODES = {"scope guessed by rule": "s1", "term filled in from a delegation (delegation_fill)": "d1",
             "no actor of the table in the unit or its parents": "a1", "relative clause, not a table actor": "a2",
             "inherited from the parent unit": "a3", "no target article found by the rule": "m1",
             "a range 제N조부터 제M조까지 gave only its end points": "m2",
             "several 준용 clauses in one sentence; the rule may have kept only some targets": "m3"}


def shrink(obj, uid: str, law: str):
    """Ids inside a record are written relative to it: the record's own uid becomes "~", the law's uid "^"
    (`~.P1` = <uid>.P1, `^.A3` = <law>.A3); known `why` texts become codes (manifest codes.why); `defined_law`
    (the law part of `defined_in`) is dropped."""
    if isinstance(obj, dict):
        return {k: (WHY_CODES.get(v, v) if k == "why" and isinstance(v, str)
                    else v if k in ("u", "uid", "law") else shrink(v, uid, law))
                for k, v in obj.items() if k != "defined_law"}
    if isinstance(obj, list):
        return [shrink(v, uid, law) for v in obj]
    if isinstance(obj, str) and obj[:1] == "L":
        for pre, mark in ((uid, "~"), (law, "^")):
            if obj == pre or obj.startswith(pre + "."):
                return mark + obj[len(pre):]
    return obj


def pack_shards(root: Path, kind: str, per_law: dict[str, list[str]], family: str) -> list[dict]:
    """Packs the lines of consecutive laws into shards of about SHARD_CAP bytes: re/<kind>/<nnn>.jsonl, and
    re/<kind>/index.tsv (law_uid, file; a law over the file limit has several rows). Returns manifest entries."""
    entries, index, cur, size, n = [], [], [], 0, 0

    def flush():
        nonlocal cur, size, n
        if not cur:
            return
        n += 1
        lines = [ln for _, ls in cur for ln in ls]
        names = write_lines(root / "analyses", f"re/{kind}/{n:03d}.jsonl", lines, None, max_bytes=MAX_RAW)
        for nm in names:
            entries.append(entry(nm, (root / "analyses" / nm).read_bytes(), family=family))
        index.extend((law, nm) for law, _ in cur for nm in names)
        cur, size = [], 0

    for law in sorted(per_law):
        ls = per_law[law]
        sz = sum(len(x.encode("utf-8")) + 1 for x in ls)
        if cur and size + sz > SHARD_CAP:
            flush()
        cur.append((law, ls))
        size += sz
        if size > SHARD_CAP:
            flush()
    flush()
    data = ("\n".join(["law_uid\tfile"] + [f"{a}\t{b}" for a, b in index]) + "\n").encode("utf-8")
    entries.append(put(root, f"re/{kind}/index.tsv", data, family=family, rows=len(index)))
    return entries


def _titles_of(obj, found: dict) -> None:
    """Collects id -> title pairs of a bundle record before the titles are dropped from it."""
    if isinstance(obj, dict):
        for idk, tk in (("dst", "dst_title"), ("law", "law_title")):
            if obj.get(tk) and isinstance(obj.get(idk), str):
                found[obj[idk]] = obj[tk]
        for v in obj.values():
            _titles_of(v, found)
    elif isinstance(obj, list):
        for v in obj:
            _titles_of(v, found)


def _bundle_law(args):
    src, law = args
    raw = Path(src).read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    recs = [json.loads(ln) for ln in raw.decode("utf-8").split("\n") if ln]
    titles: dict[str, str] = {}
    _titles_of(recs, titles)
    # law-level parts of `effective` are the same on every article: stored once in the header line
    eff = [r.get("effective") or {} for r in recs]
    common = {}
    if eff:
        for k in set().union(*eff):
            vals = [json.dumps(e.get(k), sort_keys=True) for e in eff]
            if len(set(vals)) == 1 and k in eff[0]:
                common[k] = eff[0][k]
    common = lean(drop_keys(common, BUNDLE_DROP))
    flags = {}
    for k in ("in_force", "later_text"):
        vals = {bool(r.get(k)) for r in recs}
        if len(vals) == 1:
            flags[k] = vals.pop()
    head = {"kind": "law", "law": law, "effective": common}
    head.update({k: v for k, v in flags.items() if v})
    lines, kept = [json_line(head)], 0
    for r in recs:
        if not r.get("parts"):
            continue
        r = drop_keys({k: v for k, v in r.items() if k != "law" and k not in flags}, BUNDLE_DROP)
        r["effective"] = {k: v for k, v in r.get("effective", {}).items() if k not in common}
        for e in r.get("delegation", {}).get("lower_articles", []):
            if e.get("cites") == r["uid"]:
                del e["cites"]
        lines.append(json_line(lean(shrink(strip_markup(r), r["uid"], law))))
        kept += 1
    return law, sha, lines, len(recs), kept, titles


def _group_lines(src: Path, key: Callable[[dict], str], make: Callable[[dict], dict | None]):
    with src.open("rb") as f:
        for ln in f:
            r = json.loads(ln)
            out = make(r)
            if out is not None:
                yield key(r), json_line(out)


def _trim(row: list) -> list:
    """Trailing nulls and false values of a row are absent (a reader reads a short row as padded)."""
    while row and (row[-1] is None or row[-1] is False):
        row.pop()
    return row


def _impact_article(r: dict) -> dict | None:
    """Depth-1 entries only: deeper entries are what following those entries gives (counts keep the totals)."""
    d1 = [e for e in r["entries"] if e.get("depth") == 1]
    out = {"u": r["uid"], "a": [[e["article"], e["kind"], e["via"], e["src_units"], e["target_units"]] for e in d1],
           "c": r.get("counts"), "d": r.get("deleted"), "l": r.get("later_text"), "t": r.get("entries_truncated"),
           "lw": [_trim([x.get("kind"), x.get("level"), x.get("unit"), x.get("instrument"), x.get("dst"), x.get("via"),
                         x.get("link"), x.get("target_kind"), x.get("uncertain"), x.get("issuer")])
                  for x in r.get("lower", [])]}
    out = lean(shrink(out, r["uid"], r["uid"].split(".")[0]))
    return out if (out.get("a") or out.get("lw")) else None


def _impact_unit(r: dict) -> dict | None:
    d1 = [e for e in r["entries"] if e.get("depth", 1) == 1]
    out = lean(shrink({"u": r["uid"], "e": [[e["src"], e["kind"], e["via"]] for e in d1],
                       "t": r.get("entries_truncated")}, r["uid"], r["uid"].split(".")[0]))
    return out if out.get("e") else None


def export_re_impact(root: Path, run: Path, log: Log, dst_seen: set):
    files, srcs = [], {}

    def impact_article(r):
        dst_seen.update(x["dst"] for x in r.get("lower", []) if x.get("dst"))
        return _impact_article(r)

    for name, suffix, make in (("impact_articles.jsonl", "impact", impact_article),
                               ("impact_units.jsonl", "impact_units", _impact_unit)):
        src = run / name
        srcs[name] = sha256_file(src)
        bylaw: dict[str, list[str]] = defaultdict(list)
        n = 0
        for law, line in _group_lines(src, lambda r: r["uid"].split(".")[0], make):
            bylaw[law].append(line)
            n += 1
        files += pack_shards(root, suffix, bylaw, "re_impact")
        log(f"re/{suffix}: {n} records in {len(bylaw)} laws")
    return files, srcs


def _obligation_law(src):
    raw = Path(src).read_bytes()
    d = json.loads(raw)
    d = lean(shrink(drop_keys(d, OBLIGATION_DROP), d["law"], d["law"]))
    return d["law"], hashlib.sha256(raw).hexdigest(), json_line(d)


def export_re(root: Path, out_root: Path, overrides: dict, workers: int, log: Log, progress, nodes: list[dict] = ()):
    runs = {s: (out_root / "runs" / overrides[s] if s in overrides else newest_run(out_root, s))
            for s in ("reader_bundle", "reader_impact", "reader_obligations")}
    files, inputs = [], []
    bdir = runs["reader_bundle"] / "bundles"
    todo = [(str(p), p.stem) for p in sorted(bdir.glob("L*.jsonl"))]
    shas, nrec, nkept, per_law, titles = {}, 0, 0, {}, {}
    with cf.ProcessPoolExecutor(workers) as ex:
        for i, (law, sha, lines, n, kept, tt) in enumerate(ex.map(_bundle_law, todo, chunksize=8), 1):
            shas[law], per_law[law] = sha, lines
            titles.update(tt)
            nrec += n
            nkept += kept
            progress("bundles", i, len(todo))
    files += pack_shards(root, "bundles", per_law, "re_bundles")
    per_law = {}
    digest = hashlib.sha256("".join(f"{k} {v}\n" for k, v in sorted(shas.items())).encode()).hexdigest()
    inputs.append(source_ref(runs["reader_bundle"], {"bundles/": digest}))
    log(f"re/bundles: {len(todo)} laws, {nrec} articles, {nkept} with content kept")
    dst_seen: set[str] = set()
    f2, s2 = export_re_impact(root, runs["reader_impact"], log, dst_seen)
    files += f2
    inputs.append(source_ref(runs["reader_impact"], s2))
    progress("impact", 1, 1)
    # one shared id -> title lookup for every id a re/ file names (laws, administrative rules, ordinances)
    for n in nodes:
        titles.setdefault(n["uid"], n["title"])
    graph = newest_run(out_root, "graph")
    gsrc = {}
    for name, key in (("edges_lawgo_admrule.jsonl", "dst_law"), ("edges_lawgo_ordinance.jsonl", "dst")):
        gsrc[name] = sha256_file(graph / name)
        with (graph / name).open("rb") as f:
            for ln in f:
                r = json.loads(ln)
                if r.get(key) in dst_seen and r.get("title"):
                    titles.setdefault(r[key], r["title"])
    inputs.append(source_ref(graph, gsrc))
    missing = sorted(d for d in dst_seen if d not in titles and d[:1] in "RO")
    log(f"re/titles.tsv: graph run {graph.name}; {len(missing)} rule/ordinance ids without a title")
    rows = "".join(f"{k}\t{v}\n" for k, v in sorted(titles.items()))
    files.append(put(root, "re/titles.tsv", ("id\ttitle\n" + rows).encode("utf-8"), family="re_bundles", rows=len(titles)))
    log(f"re/titles.tsv: {len(titles)} ids")
    odir = runs["reader_obligations"] / "obligations"
    todo = [str(p) for p in sorted(odir.glob("L*.json"))]
    shas = {}
    with cf.ProcessPoolExecutor(workers) as ex:
        for i, (law, sha, line) in enumerate(ex.map(_obligation_law, todo, chunksize=16), 1):
            shas[law] = sha
            per_law[law] = [line]
            progress("obligations", i, len(todo))
    files += pack_shards(root, "obligations", per_law, "re_obligations")
    digest = hashlib.sha256("".join(f"{k} {v}\n" for k, v in sorted(shas.items())).encode()).hexdigest()
    inputs.append(source_ref(runs["reader_obligations"], {"obligations/": digest}))
    f3, i3, r3 = export_re_status(root, out_root, overrides, log)
    files += f3
    inputs += i3
    runs.update(r3)
    return files, inputs, runs


def export_re_status(root: Path, out_root: Path, overrides: dict, log: Log):
    """RV5b: re/status/ from the newest adopted cc_status run (court rows) and enumerate run (flags). Optional: without a
    cc_status run nothing is written and the reading view shows "not recorded"."""
    from lawlean.export import status as st
    runs = {}
    try:
        runs["cc_status"] = out_root / "runs" / overrides["cc_status"] if "cc_status" in overrides else newest_run(out_root, "cc_status")
    except ExportError:
        log("re/status: no adopted cc_status run, skipped")
        return [], [], {}
    cc_file = runs["cc_status"] / "cc_status.jsonl"
    srcs = [(runs["cc_status"], {"cc_status.jsonl": sha256_file(cc_file)})]
    flags: dict[str, dict] = {}
    try:
        en = out_root / "runs" / overrides["01_enumerate"] if "01_enumerate" in overrides else newest_run(out_root, "01_enumerate")
    except ExportError:
        en = None
    if en is not None and (en / "units.jsonl").is_file():
        flags = st.flags_of_units({k: u[k] for k in ("uid", "in_force", "effective", "flag_basis") if k in u}
                                  for u in st.read_jsonl(en / "units.jsonl"))
        runs["01_enumerate"] = en
        srcs.append((en, {"units.jsonl": sha256_file(en / "units.jsonl")}))
    per_law = st.per_law_lines(st.read_jsonl(cc_file), flags)
    files = pack_shards(root, "status", per_law, "re_status")
    log(f"re/status: {len(per_law)} laws, {sum(len(v) for v in per_law.values())} rows")
    return files, [source_ref(r, s) for r, s in srcs], runs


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
                                "group_labels": spec.get("group_labels", {}),
                                "precision": prec, "precision_label": precision_label(prec, spec), "files": sorted(c for c in cols), "columns": cols}
            if spec["judge"]:
                rnd, _, nm = spec["judge"].partition("/")
                jp = JUDGE_DIRS[rnd] / f"{nm}.json"
                judge_inputs[f"{rnd}/{jp.name}"] = sha256_file(jp)
    if "re" in only:
        nodes = map_nodes(root) if "map" in only else []
        f, ri, runs = export_re(root, out_root, overrides, workers or (os.cpu_count() or 2), log, progress, nodes)
        files += f
        if nodes:
            files += export_delegation_levels(root, runs["reader_impact"], nodes, log)
        inputs += ri
        pins |= {corpus_pin(r) for r in runs.values()}
    if "tax" in only:
        from .taxview import export_tax
        f, ref, run = export_tax(root, out_root, overrides.get("tax_chain"), log)
        files += f
        inputs.append(ref)
        pins.add(corpus_pin(run))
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
        "superseded_inputs": {
            "note": "these inputs read a graph run that has since been superseded; they are not rerun yet",
            "runs": [{"run_id": r["run_id"], "graph_run": r["graph_run"], "superseded_by": r["graph_superseded_by"]}
                     for r in sorted(inputs, key=lambda r: (r["stage"], r["run_id"])) if r.get("graph_superseded_by")]},
        "budgets": RULES["budgets"],
        "holds": held,
        "codes": {"why": {v: k for k, v in WHY_CODES.items()}, "ids": "'~' = the record's own uid, '^' = its law uid"},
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
