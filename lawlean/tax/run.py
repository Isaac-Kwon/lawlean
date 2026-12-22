# SPDX-License-Identifier: Apache-2.0
"""Writes the outputs of a tax-chain run: nodes, edges, rate tables, checks, summary, gold template."""
from __future__ import annotations

import json
from collections import Counter

from . import chain, ops, readerview


def _jsonl(path, rows) -> int:
    n = 0
    with path.open("w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
            n += 1
    return n


GOLD_N = 30


def gold_template(path, nodes: dict, ops_edges: list[dict]) -> int:
    """The quantities an independent judge labels (about 30): the pilot spine first, then the defined terms the
    chain uses most. The judge fills the empty columns; the lane does not."""
    used = Counter()
    for e in ops_edges:
        for o in e["operands"]:
            used[o["node"]] += 1
        if e["result"]:
            used[e["result"]] += 1
    spine = [n for n in nodes.values() if n["found_by"] == "pilot_quantities"]
    rest = sorted((n for n in nodes.values() if n["found_by"] != "pilot_quantities"), key=lambda n: (-used[n["id"]], n["id"]))
    pick = (spine + rest)[:GOLD_N]
    with path.open("w", encoding="utf-8", newline="\n") as f:
        f.write("node\tkorean\tfound_by\tdefined_at\tgold_defined_at\tgold_inputs\tgold_operation\tgold_delegated_to\tgold_overlays\tjudge_note\n")
        for n in pick:
            f.write("\t".join([n["id"], n["korean"], n["found_by"], ",".join(h["uid"] for h in n["defined_at"][:2]), "", "", "", "", "", ""]) + "\n")
    return len(pick)


def run(cfg: dict, path_of, params: dict, progress) -> dict:
    r = chain.build(cfg, path_of, params, progress)
    nodes, edges, tables, c = r["nodes"], r["edges"], r["tables"], r["c"]
    progress({"phase": "checks", "done": 0, "total": 1})
    checks: list[dict] = []
    try:
        from . import checks as checks_mod
    except ImportError:
        checks_mod = None
    if checks_mod:
        checks = checks_mod.run_all(r, cfg)
    progress({"phase": "writing", "done": 0, "total": 1})
    nn = _jsonl(path_of("nodes.jsonl"), nodes.values())
    ne = _jsonl(path_of("edges.jsonl"), edges)
    nt = _jsonl(path_of("rate_tables.jsonl"), tables)
    nc = _jsonl(path_of("checks.jsonl"), checks)
    ops_edges = [e for e in edges if e["kind"] == "operation"]
    ng = gold_template(path_of("gold_template.tsv"), nodes, ops_edges)
    by_status = Counter()
    for e in edges:
        by_status[(e["kind"], e.get("status"))] += 1
    files = [{"law": k[0], "kind": k[1], "law_id": lf.law_id, "mst": lf.mst, "effective": lf.effective, "status": lf.status,
              "units": len(lf.units), "basis": lf.basis, "sha256": c.sha[k]} for k, lf in c.files.items()]
    future = c.future
    tbasis = [{"unit": t["unit"], "file": t["file"], "basis": t["basis"], "effective": t["effective"], "parse": t["parse"]} for t in tables]
    counts = {"nodes": nn, "edges": ne, "edges_by_kind": dict(Counter(e["kind"] for e in edges)),
              "edges_by_kind_status": {f"{k}/{s}": v for (k, s), v in sorted(by_status.items(), key=str)},
              "rate_tables": {"total": nt, "by_parse": dict(Counter(t["parse"] for t in tables))},
              "checks": nc, "checks_by_kind": dict(Counter(x["check"] for x in checks)),
              "nodes_defined": sum(1 for n in nodes.values() if n["defined_at"]),
              "nodes_undefined": sum(1 for n in nodes.values() if not n["defined_at"]),
              "gold_template": ng, "status_filter": cfg.get("status", "in_force"), "today": c.today,
              "future_versions": {"files": len(future), "units": sum(f["units"] for f in future),
                                  "future_only": sum(1 for f in future if not f["overlay"]),
                                  "from_overlay": sum(1 for f in future if f["overlay"]),
                                  "rate_table_units_held": sum(f.get("rate_table_units", 0) for f in future)},
              "rate_table_basis": dict(Counter(t["basis"] for t in tables)), "rule_table_sha256": r["thash"]}
    (path_of("summary.json")).write_text(json.dumps({"counts": counts, "files": files, "future_versions": future, "rate_table_basis": tbasis, "rule": chain.RULE,
                                                      "note": "review candidates; not tax advice"}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    lines = ["# Tax computation chain, pilot: 소득세법 resident 종합소득", "",
             "Review candidates for readers and drafters. Not tax advice; legal discretion and interpretation may make any finding valid.", "",
             f"Rule table sha256 `{r['thash'][:12]}`; reference date {c.today}; status filter: {counts['status_filter']}.", "", "## Files read", "",
             "| law | kind | effective | status | text basis | units |", "|---|---|---|---|---|---:|"]
    lines += [f"| {f['law']} | {f['kind']} | {f['effective']} | {f['status']} | {f['basis']} | {f['units']} |" for f in files]
    lines += ["", "## Later versions, listed apart (not read into the chain)", "",
              "| law | kind | later 시행일 | units in that version | rate-table units | in-force text |", "|---|---|---|---:|---:|---|"]
    lines += [f"| {f['law']} | {f['kind']} | {f['effective']} | {f['units']} | {f.get('rate_table_units', 0)} | "
              f"{'overlay ' + f['overlay']['effective'] if f['overlay'] else 'none available: future_only'} |" for f in future]
    lines += ["", "## Rate tables by text basis", "",
              "| unit | file | basis | effective | parse |", "|---|---|---|---|---|"]
    lines += [f"| {t['unit']} | {t['file']} | {t['basis']} | {t['effective']} | {t['parse']} |" for t in tbasis] or ["| (none read) | | | | |"]
    lines += ["", "Versions are never mixed: every node and edge carries the status of its source file, and an edge between a "
              "unit in force and one not yet in force is marked `cross_status`.", "", "## Counts", "",
              f"- nodes {nn} ({counts['nodes_defined']} placed at a defining unit, {counts['nodes_undefined']} without one)",
              f"- edges {ne}: " + ", ".join(f"{k} {v}" for k, v in counts["edges_by_kind"].items()),
              f"- rate tables {nt}: " + ", ".join(f"{k} {v}" for k, v in counts["rate_tables"]["by_parse"].items()),
              f"- checks {nc}: " + (", ".join(f"{k} {v}" for k, v in counts["checks_by_kind"].items()) or "none"),
              f"- gold template: {ng} quantities for an independent judge (`gold_template.tsv`)", ""]
    path_of("summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    view = readerview.build(list(nodes.values()), edges, tables, meta={"rule_table_sha256": r["thash"], "status_filter": cfg.get("status", "in_force"), "today": c.today, "future_versions": future,
                            "files": [{k: f[k] for k in ("law", "kind", "effective", "status", "basis")} for f in files]})
    readerview.write(view, path_of("tax_view.json"))
    return {"counts": counts, "run_counts": {"unit": "row", "total": ne},
            "outputs": ["nodes.jsonl", "edges.jsonl", "rate_tables.jsonl", "checks.jsonl", "gold_template.tsv", "summary.json", "summary.md", "tax_view.json"],
            "artifacts": {}}
