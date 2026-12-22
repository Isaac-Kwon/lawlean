# SPDX-License-Identifier: Apache-2.0
"""TX4: the reader and drafter view of a tax-chain run ("how is this computed").

`build` turns the nodes, edges and rate tables of a run (TX1, TX2) into one compact JSON document, `tax/chain.json`
of the analyses tree, that the web viewer and the desktop app read:

  spine     the quantities of the pilot chain in stage order (총수입금액 ... 납부할 세액), each with the operations
            that compute it (operands, the sentence, the article), the amounts delegated to a lower rule, the rate
            tables found at its defining articles and the companion-law overlays that act on it
  tables    the rate tables with exact rows (amounts and rates as extracted from the statute text, never typed here)
  impact    drafter view: for every article that holds a chain item, the quantities that change when it changes,
            directly and downstream along the operation edges; when a reader-impact adjacency (RE3) is given, the
            dependents RE3 counts for that article are added

No calculator and no advice: the view only shows what the statute text says and where. Every row is a review
candidate; legal discretion and interpretation may make an apparent gap valid.
"""
from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

SCHEMA = "lawlean.tax-view/v1"
RULE = "tax_view/1"
NOTICE = ("Review aid, not tax advice. Rule-based reading of the statute text; every item is a candidate to check "
          "against the article it points to.")
STAGES = ["income", "aggregate", "base", "rate", "tax", "adjust", "prepaid", "final", "local"]
TEXT_CAP = 400
LISTED = 12                      # defining articles listed per quantity


def art_uid(unit: str) -> str:
    """Article uid of a unit uid (``L001565.A55.P1.I2`` -> ``L001565.A55``)."""
    parts = unit.split(".")
    return ".".join(parts[:2]) if len(parts) > 1 else unit


def read_jsonl(path: Path) -> list[dict]:
    out = []
    with path.open(encoding="utf-8") as f:
        for line in f:
            if line.strip():
                out.append(json.loads(line))
    return out


def _cut(s: str, n: int = TEXT_CAP) -> str:
    s = " ".join((s or "").split())
    return s if len(s) <= n else s[: n - 1] + "…"


def _table_row(r: dict) -> dict:
    return {"lower": r.get("lower"), "upper": r.get("upper"), "bracket": (r.get("text") or {}).get("bracket", ""),
            "tax": (r.get("text") or {}).get("tax", ""), "base": r.get("base"), "threshold": r.get("threshold"),
            "rate_num": r.get("rate_num"), "rate_den": r.get("rate_den")}


def build(nodes: list[dict], edges: list[dict], tables: list[dict], *, meta: dict | None = None, radj: dict | None = None,
          max_depth: int = 2) -> dict:
    """The view document. ``radj`` is the RE3 adjacency (``lawlean.reader.impact.adjacency``) when the graph is at hand."""
    by_id = {n["id"]: n for n in nodes}
    ops = [e for e in edges if e["kind"] == "operation"]
    deleg = [e for e in edges if e["kind"] == "delegation"]
    overlays = [e for e in edges if e["kind"] == "overlay"]
    label_of = {}
    for n in nodes:
        for h in n.get("defined_at", []):
            label_of[h["uid"]] = h.get("label") or h["uid"]
    for e in ops + overlays:
        label_of.setdefault(e["unit"], e.get("label") or e["unit"])

    def op_row(e: dict) -> dict:
        return {"id": e["id"], "unit": e["unit"], "article": art_uid(e["unit"]), "label": e.get("label", ""), "file": e.get("file", ""),
                "operations": e.get("operations", []), "operands": [o["node"] for o in e.get("operands", []) if o["node"] in by_id],
                "result": e.get("result"), "guard": e.get("guard"), "text": _cut(e.get("text", "")), "status": e.get("status"),
                "confidence": e.get("confidence"), "cross_status": bool(e.get("cross_status"))}

    parsed = [t for t in tables if t.get("parse") == "parsed"]
    tab_rows = [{"id": t["id"], "unit": t["unit"], "article": art_uid(t["unit"]), "label": t.get("label", ""),
                 "heading": t.get("heading", ""), "status": t.get("status"), "quantity": t.get("quantity"),
                 "rows": [_table_row(r) for r in t.get("rows", [])]} for t in parsed]
    tab_by_article: dict[str, list[str]] = defaultdict(list)
    for t in tab_rows:
        tab_by_article[t["article"]].append(t["id"])

    results: dict[str, list[dict]] = defaultdict(list)
    for e in ops:
        r = op_row(e)
        if r["result"] in by_id:
            results[r["result"]].append(r)
    # operations that name quantities without a stated result are kept as "uses" of each operand
    uses: dict[str, int] = defaultdict(int)
    for e in ops:
        for o in e.get("operands", []):
            uses[o["node"]] += 1

    deleg_of: dict[str, list[dict]] = defaultdict(list)
    for e in deleg:
        for n in e.get("nodes_near", []):
            if n in by_id:
                deleg_of[n].append({"id": e["id"], "unit": e["unit"], "article": art_uid(e["unit"]), "phrase": e.get("phrase"),
                                    "delegate": e.get("delegate"), "context": _cut(e.get("context", ""), 240),
                                    "to_units": e.get("to_units", []), "to_count": e.get("to_count", 0), "match": e.get("match"),
                                    "status": e.get("status")})
    over_of: dict[str, list[dict]] = defaultdict(list)
    for e in overlays:
        if e.get("to_node") in by_id:
            over_of[e["to_node"]].append({"id": e["id"], "overlay": e.get("overlay"), "unit": e["unit"], "article": art_uid(e["unit"]),
                                          "label": e.get("label", ""), "file": e.get("file", ""), "heading": e.get("heading", ""),
                                          "status": e.get("status")})

    spine = []
    ordered = sorted(nodes, key=lambda n: (STAGES.index(n["stage"]) if n.get("stage") in STAGES else len(STAGES), n["id"]))
    for n in ordered:
        if n.get("found_by") != "pilot_quantities":
            continue
        defs = n.get("defined_at", [])
        arts = list(dict.fromkeys(art_uid(h["uid"]) for h in defs))
        spine.append({"id": n["id"], "korean": n["korean"], "kind": n.get("kind"), "stage": n.get("stage"), "law": n.get("law"),
                      "status": n.get("status"),
                      "defined_at": [{"uid": h["uid"], "label": h.get("label"), "kind": h.get("kind"), "status": h.get("status")}
                                     for h in defs[:LISTED]], "defined_total": len(defs),
                      "computed_by": results.get(n["id"], []), "used_in_operations": uses.get(n["id"], 0),
                      "delegated": deleg_of.get(n["id"], []),
                      "tables": list(dict.fromkeys([tid for a in arts for tid in tab_by_article.get(a, [])]
                                                   + [t["id"] for t in tab_rows if t["quantity"] == n["id"]])),
                      "overlays": over_of.get(n["id"], [])})

    # drafter impact: article -> quantities that change, directly and along operation edges
    downstream: dict[str, set[str]] = defaultdict(set)
    for e in ops:
        res = e.get("result")
        if res in by_id:
            for o in e.get("operands", []):
                if o["node"] != res:
                    downstream[o["node"]].add(res)

    def reach(start: set[str]) -> dict[str, int]:
        depth = {s: 0 for s in start}
        frontier = list(start)
        d = 0
        while frontier:
            d += 1
            nxt = []
            for q in frontier:
                for r in sorted(downstream.get(q, ())):
                    if r not in depth:
                        depth[r] = d
                        nxt.append(r)
            frontier = nxt
        return depth

    direct: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))   # article -> quantity -> roles
    for n in nodes:
        if n.get("found_by") != "pilot_quantities":
            continue
        for h in n.get("defined_at", []):
            direct[art_uid(h["uid"])][n["id"]].add("defines")
    for e in ops:
        a = art_uid(e["unit"])
        if e.get("result") in by_id:
            direct[a][e["result"]].add("computes")
        for o in e.get("operands", []):
            if o["node"] in by_id:
                direct[a][o["node"]].add("uses")
    for n, rows in deleg_of.items():
        for r in rows:
            direct[r["article"]][n].add("delegates")
    for n, rows in over_of.items():
        for r in rows:
            direct[r["article"]][n].add("overlay")
    for t in tab_rows:
        for sp in spine:
            if t["id"] in sp["tables"]:   # via the table's own article; a quantity-linked table also counts
                direct[t["article"]][sp["id"]].add("table")
    spine_ids = {s["id"] for s in spine}
    impact = {}
    for a in sorted(direct):
        quantities = {q: roles for q, roles in direct[a].items() if q in spine_ids}
        if not quantities:
            continue
        depth = reach(set(quantities))
        item = {"article": a, "direct": [{"node": q, "roles": sorted(r)} for q, r in sorted(quantities.items())],
                "downstream": [{"node": q, "depth": d} for q, d in sorted(depth.items(), key=lambda kv: (kv[1], kv[0])) if d > 0 and q in spine_ids]}
        if radj is not None:
            from lawlean.reader import impact as re3
            levels = re3.bfs(radj, a, max_depth)
            item["dependents"] = [{"depth": d, "n": len(rows), "in_chain": sum(1 for r in rows if r[0] in direct)} for d, rows in levels]
        impact[a] = item

    return {"schema": SCHEMA, "rule": RULE, "notice": NOTICE, "meta": meta or {}, "stages": STAGES, "spine": spine,
            "tables": tab_rows, "impact": impact,
            "counts": {"quantities": len(spine), "operations": len(ops), "delegations": len(deleg), "overlays": len(overlays),
                       "tables_parsed": len(tab_rows), "tables_unparsed": len(tables) - len(parsed), "articles_in_impact": len(impact)}}


def from_run(run: Path, *, radj: dict | None = None) -> dict:
    """The view document of a finished tax_chain run directory."""
    summary = json.loads((run / "summary.json").read_text(encoding="utf-8"))
    meta = {"run": run.name, "rule_table_sha256": summary["counts"].get("rule_table_sha256"), "status_filter": summary["counts"].get("status_filter"),
            "files": [{k: f[k] for k in ("law", "kind", "effective", "status")} for f in summary.get("files", [])]}
    return build(read_jsonl(run / "nodes.jsonl"), read_jsonl(run / "edges.jsonl"), read_jsonl(run / "rate_tables.jsonl"), meta=meta, radj=radj)


def write(view: dict, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(view, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
