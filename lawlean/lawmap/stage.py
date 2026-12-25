# SPDX-License-Identifier: Apache-2.0
"""The lawmap stage: one lawmap.json (lawlean.lawmap/v1) from a graph run, with analyses and finding runs."""
from __future__ import annotations

import json
from collections import Counter
from pathlib import Path
from typing import Callable

from . import build, domains as dm, inputs
from lawlean.corpus.parents import load_laws

Progress = Callable[[dict], None]


def _p(progress: Progress, phase: str, done: int = 0, total: int = 0) -> None:
    progress({"phase": phase, "done": done, "total": total})


def run(cfg: dict, ctx: dict, progress: Progress) -> dict:
    """cfg: graph (dir), analyses/checks/rules/verify (dir or None), lawgo_cache (dir or None), today, table (dict).
    ctx: pin, corpus_commit, code_commit, input_runs. Returns {"doc": lawmap, "counts": {...}, "used": [...]}."""
    g: Path = cfg["graph"]
    _p(progress, "laws")
    laws = load_laws(g / "laws.jsonl")
    by_uid = {x["uid"]: x for x in laws}
    table = cfg["table"]

    # parents: graph first, lsStmd only for parentless subordinate laws
    parentless = [x for x in laws if not x.get("parent_uid") and build.is_subordinate(x["kind"])]
    fallback, used = ({}, [])
    if cfg.get("lawgo_cache") and parentless:
        fallback, used = build.lsstmd_fallback(Path(cfg["lawgo_cache"]), parentless)
    parent = build.resolve_parents(laws, fallback)
    plain_parent = {u: p for u, (p, _) in parent.items()}
    kids, top = build.fold(plain_parent)
    dom = build.assign_domains(laws, plain_parent, table)

    # edges
    seen = 0

    def stream():
        nonlocal seen
        for e in build.iter_jsonl(g / "edges.jsonl"):
            seen += 1
            if seen % 50000 == 0:
                _p(progress, "edges", seen, 0)
            yield e

    agg, skipped = build.aggregate_edges(stream())
    _p(progress, "edges", seen, seen)
    agg.update(build.basis_edges(parent))
    indeg_n, indeg_w = build.in_degrees(agg, "ref")
    bounds = build.bin_edges([indeg_n.get(x["uid"], 0) for x in laws])

    # findings
    _p(progress, "findings")
    sources: dict[str, dict] = {}
    per_law: dict[str, dict] = {}
    for name, key, loader, what in (
            ("broken_refs", "analyses", inputs.broken_refs, "broken reference candidates by grade (stage 03)"),
            ("check_17", "checks", inputs.check_defects, "defect candidates by code (17_check)"),
            ("q7_rule_checks", "rules", inputs.rule_checks, "rule-check candidates by check (q7)"),
            ("verify_refs", "verify", inputs.verify_refs, "disagreements with law.go.kr by status (verify_refs)")):
        run_dir = cfg.get(key)
        if not run_dir:
            sources[name] = {"run": None, "what": what, "note": "not given"}
            continue
        counts, files = loader(run_dir)
        files = files if isinstance(files, list) else [files]
        sources[name] = {"run": inputs.run_id_of(run_dir), "what": what,
                         "files": [{"file": f.name, "sha256": inputs.sha256_file(f)} for f in files],
                         "laws_with_findings": len(counts), "total": sum(c["total"] for c in counts.values())}
        for law, c in counts.items():
            if law in by_uid:
                per_law.setdefault(law, {})[name] = c

    # nodes
    _p(progress, "nodes")
    today = cfg["today"]
    nodes = []
    for x in sorted(laws, key=lambda x: x["uid"]):
        u = x["uid"]
        d = dom[u]
        pending = bool(x.get("effective")) and x["effective"] > today
        node = {
            "uid": u, "title": x["title"], "kind": x["kind"], "domain": d["domain"], "group": d["group"],
            "parent": plain_parent[u], "children": kids.get(u, []), "top": top[u],
            "n_articles": x["n_articles"], "n_deleted_articles": x.get("n_deleted_articles", 0),
            "effective": x.get("effective"), "in_force": not pending, "pending": pending,
            "in_degree": indeg_n.get(u, 0), "in_weight": indeg_w.get(u, 0),
            "in_bin": build.bin_of(indeg_n.get(u, 0), bounds),
            "findings": per_law.get(u, {}),
            "lineage": {"source": {"law_id": x["law_id"], "mst": x["mst"], "file": x["file"].replace("\\", "/"),
                                   "corpus": "legalize-kr", "corpus_pin": ctx["corpus_commit"]},
                        "domain": {"by": d["source"], "rule": d["rule"]},
                        "parent": {"by": parent[u][1]}},
        }
        nodes.append(node)

    # edges, domains, groups
    edges = [[s, d, k, a["weight"], a["samples"]] for (s, d, k), a in sorted(agg.items())]
    dcount = Counter(n["domain"] for n in nodes)
    dart = Counter()
    for n in nodes:
        dart[n["domain"]] += n["n_articles"]
    doms = [{"id": i, "ko": dm.DOMAINS[i][0], "en": dm.DOMAINS[i][1], "n_laws": dcount.get(i, 0),
             "n_articles": dart.get(i, 0)} for i in dm.DOMAINS if dcount.get(i, 0)]
    gcount = Counter((n["domain"], n["group"]) for n in nodes)
    groups = [{"domain": a, "name": b, "n_laws": c} for (a, b), c in sorted(gcount.items())]
    pl = sorted(n["uid"] for n in nodes if build.is_subordinate(n["kind"]) and not n["parent"])
    kinds = Counter(by_uid[u]["kind"] for u in pl)

    # reconciliation against the graph's own law_edges.csv (an independent aggregation of the same records)
    import csv
    with (g / "law_edges.csv").open(encoding="utf-8", newline="") as fh:
        rows = list(csv.DictReader(fh))
    csv_ref = sum(int(r["weight"]) for r in rows if r["type"] == "ref")
    my_ref = sum(a["weight"] for (s, d, k), a in agg.items() if k == "ref")
    csv_ref_pairs = sum(1 for r in rows if r["type"] == "ref")
    my_ref_pairs = sum(1 for (s, d, k) in agg if k == "ref")
    csv_sub = sum(1 for r in rows if r["type"] == "subordinate_of")
    my_basis = sum(1 for (s, d, k) in agg if k == "basis")
    reconcile = {
        "cross_law_ref_records": {"lawmap": my_ref, "graph_law_edges_csv": csv_ref, "equal": my_ref == csv_ref},
        "cross_law_ref_pairs": {"lawmap": my_ref_pairs, "graph_law_edges_csv": csv_ref_pairs,
                                "equal": my_ref_pairs == csv_ref_pairs},
        "basis_edges": {"lawmap": my_basis, "graph_law_edges_csv_subordinate_of": csv_sub,
                        "note": "csv counts the graph parent links only; lawmap adds the lsStmd fallback"},
        "audited_cross_law_refs": cfg.get("audited_cross_law_refs"),
        "records_seen": seen, "left_out": dict(sorted(skipped.items())),
    }
    doc = {
        "schema": build.SCHEMA,
        "run": {"graph_run": ctx["input_runs"].get("graph"), "input_runs": ctx["input_runs"], "today": today,
                "corpus": "legalize-kr", "corpus_pin": ctx["corpus_commit"], "code_commit": ctx["code_commit"]},
        "domains": doms, "groups": groups, "nodes": nodes,
        "edge_columns": ["src", "dst", "kind", "weight", "samples"],
        "edge_kinds": {"ref": "citation to another law (src cites dst)", "basis": "subordinate law (src) rests on its parent (dst)",
                       "deleg": "delegation from src to the subordinate law dst"},
        "edges": edges,
        "indegree_bins": {"basis": "distinct citing laws over ref edges; bin 0 is in-degree 0", "lower_bounds": bounds,
                          "counts": [sum(1 for n in nodes if n["in_bin"] == i) for i in range(len(bounds))]},
        "parentless_subordinate": {"count": len(pl), "by_kind": dict(sorted(kinds.items())), "uids": pl,
                                   "lsstmd_fallback_used": len(fallback)},
        "finding_sources": sources,
        "reconcile": reconcile,
        "lineage": {
            "note": "Findings are review candidates, not errors. Edges are aggregated from the graph's edges.jsonl "
                    "records (ref: kind=ref with a destination in another law; deleg: delegation records with dst_law); "
                    "up to 3 unit pairs per edge are kept as samples. Each node's lineage names its source file, "
                    "pinned corpus commit, domain rule and parent method.",
            "rules": {"domain": "vocab/ministry_domain.tsv (lawlean/lawmap/domains.py)", "fold": "parent/children by graph "
                      "parent_uid, then lsStmd for parentless subordinate laws", "bins": "equal-count over positive in-degrees"},
            "model": None, "prompt": None,
        },
    }
    counts = {"domains": len(doms), "laws": len(nodes), "edges": len(edges),
              "edges_ref": sum(1 for e in edges if e[2] == "ref"), "edges_basis": my_basis,
              "edges_deleg": sum(1 for e in edges if e[2] == "deleg"), "parentless_subordinate": len(pl),
              "unassigned_domain": dcount.get("unassigned", 0)}
    return {"doc": doc, "counts": counts, "used": used}
