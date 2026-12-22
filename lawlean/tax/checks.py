# SPDX-License-Identifier: Apache-2.0
"""TX2: structural checks over a tax-chain build. Every row is a review candidate (or a note), never a verdict:
legal discretion, interpretation or a later amendment may make an apparent gap valid.

Each row: check, result (pass | candidate | note | info), subject, a one-line message, evidence, lineage.
Bracket checks are exact (integers and fractions); they need no sample.
"""
from __future__ import annotations

from collections import defaultdict
from fractions import Fraction

from . import chain, ops, ratetable

RULE = "tax_check/1"
DEPTH_NOTE = 6          # a chain this deep (operations from the deepest input) is noted as a reading burden
FANIN_NOTE = 10         # an amount with this many direct inputs is noted


def _row(check: str, result: str, subject: str, message: str, c, uids: list[str], thash: str, **evidence) -> dict:
    return {"check": check, "result": result, "subject": subject, "message": message, "evidence": evidence,
            "lineage": chain.lineage(RULE + "/" + check, c, uids, thash, {"steps": [check], "checks": [check]})}


def bracket_checks(tables: list[dict], c, thash: str) -> list[dict]:
    out = []
    for t in tables:
        if t["parse"] != "parsed":
            out.append(_row("bracket_continuity", "note", t["unit"], f"table not parsed ({t['reason'][:90]}); no check made", c, [t["unit"]], thash,
                            parse=t["parse"]))
            continue
        rows = t["rows"]
        bad, mono, gaps = [], [], []
        for i, r in enumerate(rows):
            if r["rate_num"] < 0:
                mono.append({"row": i, "why": "negative rate"})
            if i == 0:
                if r["lower"] is not None:
                    gaps.append({"row": 0, "why": "first bracket has a lower bound", "lower": r["lower"]})
                continue
            prev = rows[i - 1]
            if prev["upper"] != r["lower"]:
                gaps.append({"row": i, "why": "brackets are not contiguous", "upper_below": prev["upper"], "lower": r["lower"]})
            if r["threshold"] != r["lower"] and r["threshold"] != 0:
                gaps.append({"row": i, "why": "threshold in the formula differs from the lower bound", "threshold": r["threshold"], "lower": r["lower"]})
            if r["lower"] is None or prev["upper"] is None:
                continue
            left = ratetable.tax_at(rows[:i], r["lower"])
            if left != r["base"]:
                bad.append({"row": i, "bracket": r["text"]["bracket"], "base_written": r["base"], "tax_at_lower_bound_from_below": str(left)})
            if r["base"] < left:
                mono.append({"row": i, "why": "tax falls across the bound", "left": str(left), "right": r["base"]})
        if rows and rows[-1]["upper"] is not None:
            gaps.append({"row": len(rows) - 1, "why": "last bracket has an upper bound", "upper": rows[-1]["upper"]})
        ev = {"brackets": len(rows), "heading": t["heading"]}
        out.append(_row("bracket_continuity", "candidate" if bad or gaps else "pass", t["unit"],
                        (f"{len(bad)} bracket(s) whose base differs from the tax at the lower bound" if bad else
                         ("bracket structure irregular" if gaps else "every base equals the tax at the lower bound of the bracket below")),
                        c, [t["unit"]], thash, mismatches=bad, structure=gaps, **ev))
        out.append(_row("monotonicity", "candidate" if mono else "pass", t["unit"],
                        "tax can fall when the amount rises" if mono else "tax does not fall as the taxable amount rises (exact, piecewise)",
                        c, [t["unit"]], thash, problems=mono, **ev))
    return out


def graph_of(edges: list[dict]):
    adj = defaultdict(set)          # operand -> results
    radj = defaultdict(set)         # result -> operands
    for e in edges:
        if e["kind"] != "operation" or not e["result"]:
            continue
        for o in e["operands"]:
            if o["node"] != e["result"]:
                adj[o["node"]].add(e["result"])
                radj[e["result"]].add(o["node"])
    return adj, radj


def sccs(nodes, adj) -> list[list[str]]:
    index, low, on, stack, out, n = {}, {}, set(), [], [], [0]

    def strong(v):
        index[v] = low[v] = n[0]
        n[0] += 1
        stack.append(v)
        on.add(v)
        for w in adj.get(v, ()):
            if w not in index:
                strong(w)
                low[v] = min(low[v], low[w])
            elif w in on:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            comp = []
            while True:
                w = stack.pop()
                on.discard(w)
                comp.append(w)
                if w == v:
                    break
            out.append(comp)
    import sys
    sys.setrecursionlimit(10000)
    for v in sorted(nodes):
        if v not in index:
            strong(v)
    return out


def run_all(r: dict, cfg: dict) -> list[dict]:
    c, nodes, edges, tables, defs, thash = r["c"], r["nodes"], r["edges"], r["tables"], r["defs"], r["thash"]
    out = bracket_checks(tables, c, thash)
    op_edges = [e for e in edges if e["kind"] == "operation"]
    adj, radj = graph_of(op_edges)
    used = {o["node"] for e in op_edges for o in e["operands"]} | {e["result"] for e in op_edges if e["result"]}
    # dangling quantities
    for nid in sorted(used):
        n = nodes.get(nid)
        if n and not n["defined_at"]:
            out.append(_row("dangling_quantity", "candidate", nid,
                            f"{n['korean']} is used in an operation but no unit of {n['law']} defines it (no definition, statement or heading found)",
                            c, n["first_mentions"][:3], thash, first_mentions=n["first_mentions"][:5],
                            operations=sum(1 for e in op_edges if nid in [o["node"] for o in e["operands"]] or e["result"] == nid)))
    # delegated but missing
    for e in edges:
        if e["kind"] != "delegation":
            continue
        if e["match"] == "none":
            out.append(_row("delegated_but_missing", "candidate", e["unit"],
                            f"\"{e['phrase']}\" has no 시행령 or 시행규칙 unit that cites this article or paragraph (the delegation may rest on another form of citation; see also the delegation-scope survey)",
                            c, [e["unit"]], thash, nodes_near=e["nodes_near"], context=e["context"]))
        elif e["match"] == "article":
            out.append(_row("delegated_but_missing", "note", e["unit"],
                            f"\"{e['phrase']}\": lower rules cite the article ({e['to_count']}) but not this paragraph",
                            c, [e["unit"]] + e["to_units"][:2], thash, to_units=e["to_units"]))
    # cycles
    comps = [cp for cp in sccs(used, adj) if len(cp) > 1 or cp[0] in adj.get(cp[0], ())]
    for cp in comps:
        ids = sorted(cp)
        us = sorted({e["unit"] for e in op_edges if e["result"] in cp and any(o["node"] in cp for o in e["operands"])})
        out.append(_row("cycle", "candidate", "+".join(ids[:4]), f"{len(ids)} quantities depend on each other: " + ", ".join(nodes[i]["korean"] for i in ids if i in nodes),
                        c, us[:4], thash, nodes=ids, units=us[:8]))
    if not comps:
        out.append(_row("cycle", "pass", "operation graph", "no cycle among the quantities of the operation edges", c, [], thash, nodes=len(used)))
    # conflicting definitions: an amount term defined in several units of one law file
    seen = defaultdict(list)
    for (law, term), dl in defs.items():
        if law != chain.PILOT_LAW or not chain.AMOUNT_TERM.search(term):
            continue
        by_file = defaultdict(list)
        for d in dl:
            u = c.by_uid.get(d["uid"])
            if u:
                by_file[u.kind].append(d)
        for kind, ds in by_file.items():
            if len({d["uid"] for d in ds}) > 1:
                seen[(law, kind, term)] = ds
    for (law, kind, term), ds in sorted(seen.items()):
        out.append(_row("conflicting_definitions", "candidate", f"{law}/{kind}:{term}",
                        f"\"{term}\" is defined in {len({d['uid'] for d in ds})} units of {law} {kind}; a definition scoped to one article may be intended",
                        c, [d["uid"] for d in ds][:4], thash, definitions=[{"uid": d["uid"], "before": d["head"]} for d in ds][:6]))
    # chain depth and fan-in
    memo: dict[str, int] = {}
    scc_of = {v: i for i, cp in enumerate(comps) for v in cp}

    def depth(v, path=()):
        if v in memo:
            return memo[v]
        if v in path:
            return 0
        ds = [depth(w, path + (v,)) + 1 for w in radj.get(v, ()) if w != v and not (v in scc_of and scc_of.get(w) == scc_of[v])]
        memo[v] = max(ds, default=0)
        return memo[v]
    for nid in sorted(radj, key=lambda k: -len(radj[k])):
        d, f = depth(nid), len(radj[nid])
        flag = d >= DEPTH_NOTE or f >= FANIN_NOTE
        out.append(_row("chain_complexity", "note" if flag else "info", nid,
                        f"{nodes[nid]['korean'] if nid in nodes else nid}: depth {d}, direct inputs {f}",
                        c, [h["uid"] for h in nodes[nid]["defined_at"][:1]] if nid in nodes else [], thash, depth=d, fan_in=f,
                        inputs=sorted(radj[nid])[:12]))
    # floors and rounding: noted, not judged
    forms = ops.load(cfg.get("table", ops.TABLE))
    by = {f.id: f for f in forms}
    floors = defaultdict(list)
    rx_all = chain._alias_regex([(a, nid, False) for nid, n in nodes.items() for a in [n["korean"]]])
    for u in c.by_uid.values():
        if u.law != chain.PILOT_LAW or u.level == "article" and not u.text:
            continue
        for fid in ("floor_zero", "round_cut"):
            if by[fid].rx.search(u.text):
                for m in rx_all.finditer(u.text):
                    nid = next(i for i, n in nodes.items() if n["korean"] == m.group(0))
                    floors[(nid, fid)].append(u.uid)
    for (nid, fid), us in sorted(floors.items()):
        out.append(_row("floor_rounding", "note", nid, f"{nodes[nid]['korean']}: {by[fid].form} appears in {len(set(us))} unit(s) that name it",
                        c, sorted(set(us))[:3], thash, kind=fid, units=sorted(set(us))[:8]))
    minus_results = sorted({e["result"] for e in op_edges if e["result"] and "minus" in e["operations"]})
    for nid in minus_results:
        if (nid, "floor_zero") not in floors:
            out.append(_row("floor_rounding", "note", nid,
                            f"{nodes[nid]['korean']} is the result of a subtraction and no floor-at-zero wording was found in a unit that names it (noted, not judged)",
                            c, [e["unit"] for e in op_edges if e["result"] == nid][:2], thash, kind="missing_floor_note"))
    # effective-date split
    status_counts = defaultdict(int)
    for e in edges:
        status_counts[(e["kind"], e.get("status"), "cross" if e.get("cross_status") else "same")] += 1
    files = {f"{k[0]}/{k[1]}": lf.status for k, lf in c.files.items()}
    later = [k for k, s in files.items() if s != "in_force"]
    held = [f"{f['law']}/{f['kind']}" for f in c.future if not f["overlay"]]
    swapped = [f"{f['law']}/{f['kind']}" for f in c.future if f["overlay"]]
    out.append(_row("effective_date_split", "candidate" if later and len(set(files.values())) > 1 else "info", "files",
                    f"reference date {c.today}: {len(held)} file(s) hold only a later version and are held back as future_only ({', '.join(held) or 'none'}); "
                    f"{len(swapped)} read from the in-force overlay ({', '.join(swapped) or 'none'}); the chain reads no later version",
                    c, [], thash, files=files, edge_counts={f"{k[0]}/{k[1]}/{k[2]}": v for k, v in sorted(status_counts.items(), key=str)}))
    for n in nodes.values():
        sts = {h["status"] for h in n["defined_at"]}
        if len(sts) > 1:
            out.append(_row("effective_date_split", "candidate", n["id"], f"{n['korean']} is defined in units of both statuses ({', '.join(sorted(sts))})",
                            c, [h["uid"] for h in n["defined_at"][:3]], thash, definitions=[(h["uid"], h["status"]) for h in n["defined_at"][:6]]))
    cross_ops = [e for e in op_edges if any((nodes[o["node"]].get("status") or e["status"]) != e["status"] for o in e["operands"] if o["node"] in nodes)]
    if cross_ops:
        out.append(_row("effective_date_split", "candidate", "operation edges",
                        f"{len(cross_ops)} operation edges name a quantity whose primary definition has the other status", c,
                        [e["unit"] for e in cross_ops[:3]], thash, units=[e["unit"] for e in cross_ops[:12]]))
    return out
