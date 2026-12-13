# SPDX-License-Identifier: Apache-2.0
"""PA1: network structure of the law graph and the article graph (plain Python, seeded, deterministic).

Law graph: node = law (laws.jsonl uid); edge A -> B means "A depends on B" and is one of
  ref        a reference from a unit of A to a unit of B (graph edges, kind ref)
  mutatis    a 준용 whose target unit lies in B
  delegation a delegation clause of A that names B (dst_law)
  basis      A is the lower rule (시행령/시행규칙) of B (laws.jsonl parent_uid)
Self loops are dropped. Weight = number of distinct (source unit, target unit) pairs, at least 1.

Measures per law: in/out degree, PageRank (cited laws rank high), k-core (undirected), betweenness (Brandes on
`pivots` seeded sources, scaled), Louvain community (seeded), and the reading burden: the laws, the articles and the
depth (longest shortest path) of everything reachable by following the edges.
Article graph: node = article (a branch article 제N조의M is its own node); edge = a ref or 준용 from a unit of the
source article to a unit of another article. Most-cited = number of distinct citing articles.
"""
from __future__ import annotations

import random
from collections import Counter, defaultdict, deque
from pathlib import Path

from lawlean.lawmap import domains as lawmap_domains

from . import common
from .common import IN_FORCE, LATER, Ctx, article_of, law_of

TOP_N = 30
GRAPH_FILES = ("edges.jsonl", "units.jsonl")
RULE_FILES: tuple = ()
METRICS = ("in_degree", "pagerank", "kcore", "betweenness", "burden_laws", "burden_articles", "burden_depth",
           "burden_weighted", "burden_d2")
EXTRA_INPUTS = ("vocab/ministry_domain.tsv",)   # repo-relative; listed in the manifest with its sha256


# ---------- graph construction ----------

def build(ctx: Ctx, laws: dict[str, dict]):
    """-> (law edges {(a, b): {kind: count}}, article edges {(sa, da): [n, same_law]}, article in-citers)."""
    ledges: dict[tuple[str, str], Counter] = defaultdict(Counter)
    pairs: set[tuple[str, str]] = set()
    n = 0
    for e in common.jsonl(ctx.graph / "edges.jsonl"):
        n += 1
        if n % common.PROGRESS_EVERY == 0:
            ctx.progress("edges", n, 983279, item=e["src"])
        k = e["kind"]
        if k == "ref":
            dsts = [e.get("dst")]
        elif k == "mutatis":
            dsts = e.get("targets") or []
        elif k == "delegation":
            dl = e.get("dst_law")
            if dl:
                a, b = law_of(e["src"]), dl
                if a != b and a in laws and b in laws:
                    ledges[(a, b)]["delegation"] += 1
            continue
        else:
            continue
        for d in dsts:
            if not d:
                continue
            a, b = law_of(e["src"]), law_of(d)
            if a not in laws or b not in laws:
                continue
            ledges[(a, b)][k] += 1 if a != b else 0
            sa, da = article_of(e["src"]), article_of(d)
            if ".A" in d and ".A" in e["src"] and sa != da and (sa, da) not in pairs:
                pairs.add((sa, da))
    for uid, l in laws.items():
        p = l.get("parent_uid")
        if p and p in laws and p != uid:
            ledges[(uid, p)]["basis"] += 1
    ledges = {k: v for k, v in ledges.items() if k[0] != k[1] and sum(v.values()) > 0}
    return ledges, pairs


# ---------- algorithms ----------

def pagerank(nodes: list[str], out: dict[str, list[str]], alpha: float = 0.85, iters: int = 200, tol: float = 1e-12):
    n = len(nodes)
    pr = {v: 1.0 / n for v in nodes}
    for _ in range(iters):
        dang = sum(pr[v] for v in nodes if not out.get(v))
        base = (1 - alpha) / n + alpha * dang / n
        nxt = dict.fromkeys(nodes, base)
        for v in nodes:
            o = out.get(v)
            if o:
                share = alpha * pr[v] / len(o)
                for w in o:
                    nxt[w] += share
        diff = sum(abs(nxt[v] - pr[v]) for v in nodes)
        pr = nxt
        if diff < tol:
            break
    return pr


def kcore(nodes: list[str], und: dict[str, set[str]]) -> dict[str, int]:
    deg = {v: len(und.get(v, ())) for v in nodes}
    core: dict[str, int] = {}
    remaining = set(nodes)
    k = 0
    buckets = defaultdict(set)
    for v, d in deg.items():
        buckets[d].add(v)
    while remaining:
        while not buckets[k]:
            k += 1
        v = min(buckets[k])
        buckets[k].discard(v)
        core[v] = k
        remaining.discard(v)
        for w in und.get(v, ()):
            if w in remaining:
                buckets[deg[w]].discard(w)
                deg[w] -= 1
                buckets[max(deg[w], k)].add(w)
                deg[w] = max(deg[w], k)
    return core


def betweenness(nodes: list[str], out: dict[str, list[str]], pivots: int, seed: int) -> dict[str, float]:
    rng = random.Random(seed)
    srcs = sorted(nodes)
    srcs = srcs if len(srcs) <= pivots else rng.sample(srcs, pivots)
    bc = dict.fromkeys(nodes, 0.0)
    for s in sorted(srcs):
        stack, pred = [], defaultdict(list)
        sigma = defaultdict(float)
        sigma[s] = 1.0
        dist = {s: 0}
        q = deque([s])
        while q:
            v = q.popleft()
            stack.append(v)
            for w in out.get(v, ()):
                if w not in dist:
                    dist[w] = dist[v] + 1
                    q.append(w)
                if dist[w] == dist[v] + 1:
                    sigma[w] += sigma[v]
                    pred[w].append(v)
        delta = defaultdict(float)
        while stack:
            w = stack.pop()
            for v in pred[w]:
                delta[v] += sigma[v] / sigma[w] * (1 + delta[w])
            if w != s:
                bc[w] += delta[w]
    scale = len(nodes) / len(srcs)
    return {v: x * scale for v, x in bc.items()}


def louvain(nodes: list[str], w: dict[tuple[str, str], float], seed: int) -> dict[str, int]:
    """Louvain on an undirected weighted graph. `w` has each pair once, in either order. Seeded node order."""
    rng = random.Random(seed)
    adj: dict[str, dict[str, float]] = {v: {} for v in nodes}
    for (a, b), x in w.items():
        adj[a][b] = adj[a].get(b, 0) + x
        adj[b][a] = adj[b].get(a, 0) + x
    member = {v: [v] for v in nodes}          # current super-node -> original nodes
    m2 = sum(sum(d.values()) for d in adj.values())
    if m2 == 0:
        return {v: i for i, v in enumerate(sorted(nodes))}
    return _louvain_inc(nodes, adj, member, m2, rng)


def _louvain_inc(nodes, adj0, member0, m2, rng) -> dict[str, int]:
    adj, member = adj0, member0
    while True:
        order = sorted(adj)
        rng.shuffle(order)
        comm = {v: v for v in adj}
        deg = {v: sum(adj[v].values()) for v in adj}
        ctot = dict(deg)
        improved = False
        moved = True
        passes = 0
        while moved and passes < 50:
            moved = False
            passes += 1
            for v in order:
                cv, kv = comm[v], deg[v]
                links = defaultdict(float)
                for u, x in adj[v].items():
                    if u != v:
                        links[comm[u]] += x
                ctot[cv] -= kv
                best, bgain = cv, links.get(cv, 0.0) - ctot[cv] * kv / m2
                for c in sorted(links):
                    gain = links[c] - ctot[c] * kv / m2
                    if gain > bgain + 1e-12:
                        best, bgain = c, gain
                ctot[best] += kv
                if best != cv:
                    comm[v] = best
                    moved = improved = True
        if not improved:
            break
        groups = defaultdict(list)
        for v, c in comm.items():
            groups[c].append(v)
        nmember, nadj = {}, {}
        for c, vs in groups.items():
            nmember[c] = [x for v in vs for x in member[v]]
            nadj[c] = {}
        for v, d in adj.items():
            cv = comm[v]
            for u, x in d.items():
                cu = comm[u]
                nadj[cv][cu] = nadj[cv].get(cu, 0.0) + x
        adj, member = nadj, nmember
        if len(adj) == 1:
            break
    res = {}
    for i, c in enumerate(sorted(member, key=lambda c: (-len(member[c]), min(member[c])))):
        for v in member[c]:
            res[v] = i
    return res


def scc(nodes: list[str], out: dict[str, list[str]]) -> list[list[str]]:
    """Iterative Tarjan. Components come out in reverse topological order (sinks first)."""
    index, low, on, stack, comps, idx = {}, {}, set(), [], [], [0]
    for root in sorted(nodes):
        if root in index:
            continue
        work = [(root, iter(sorted(out.get(root, ()))))]
        index[root] = low[root] = idx[0]
        idx[0] += 1
        stack.append(root)
        on.add(root)
        while work:
            v, it = work[-1]
            adv = False
            for w in it:
                if w not in index:
                    index[w] = low[w] = idx[0]
                    idx[0] += 1
                    stack.append(w)
                    on.add(w)
                    work.append((w, iter(sorted(out.get(w, ())))))
                    adv = True
                    break
                if w in on:
                    low[v] = min(low[v], index[w])
            if adv:
                continue
            work.pop()
            if work:
                p = work[-1][0]
                low[p] = min(low[p], low[v])
            if low[v] == index[v]:
                comp = []
                while True:
                    w = stack.pop()
                    on.discard(w)
                    comp.append(w)
                    if w == v:
                        break
                comps.append(comp)
    return comps


def burden(nodes: list[str], out: dict[str, list[str]], n_articles: dict[str, int]):
    """Per law: (laws reachable, articles in them, depth, laws at distance 1, 2, 3, depth-weighted count). Reachability by bitsets over the SCC condensation,
    depth = longest shortest path from the law (BFS)."""
    pos = {v: i for i, v in enumerate(sorted(nodes))}
    comps = scc(nodes, out)
    cid = {v: i for i, c in enumerate(comps) for v in c}
    reach: list[int] = [0] * len(comps)
    for i, c in enumerate(comps):                  # sinks first, so children are done
        bits = 0
        for v in c:
            bits |= 1 << pos[v]
            for w in out.get(v, ()):
                if cid[w] != i:
                    bits |= reach[cid[w]]
        reach[i] = bits
    order = sorted(nodes)
    art = [n_articles.get(v, 0) for v in order]
    res = {}
    for v in nodes:
        bits = reach[cid[v]] & ~(1 << pos[v])
        cnt, a = 0, 0
        while bits:
            low = bits & -bits
            i = low.bit_length() - 1
            cnt += 1
            a += art[i]
            bits ^= low
        # depth
        dist = {v: 0}
        q = deque([v])
        d = 0
        while q:
            x = q.popleft()
            for y in out.get(x, ()):
                if y not in dist:
                    dist[y] = dist[x] + 1
                    d = max(d, dist[y])
                    q.append(y)
        at = Counter(dist.values())
        weighted = sum(n * 0.5 ** (k - 1) for k, n in at.items() if k >= 1)   # a law k steps away counts 2^-(k-1)
        res[v] = (cnt, a, d, at.get(1, 0), at.get(2, 0), at.get(3, 0), round(weighted, 4))
    return res


# ---------- the analysis ----------

def run(ctx: Ctx, life) -> dict:
    laws = common.load_laws(ctx.graph)
    ctx.progress("graph", 0, 0)
    ledges, apairs = build(ctx, laws)
    nodes = sorted(laws)
    out: dict[str, list[str]] = defaultdict(list)
    inn: dict[str, list[str]] = defaultdict(list)
    und: dict[str, set[str]] = defaultdict(set)
    uw: dict[tuple[str, str], float] = defaultdict(float)
    for (a, b), kinds in sorted(ledges.items()):
        out[a].append(b)
        inn[b].append(a)
        und[a].add(b)
        und[b].add(a)
        uw[tuple(sorted((a, b)))] += sum(kinds.values())
    ctx.progress("pagerank")
    pr = pagerank(nodes, out)
    ctx.progress("kcore")
    core = kcore(nodes, und)
    ctx.progress("betweenness")
    bc = betweenness(nodes, out, 300, ctx.seed)
    ctx.progress("communities")
    comm = louvain(nodes, uw, ctx.seed)
    ctx.progress("burden")
    bur = burden(nodes, out, {u: l["n_articles"] - l["n_deleted_articles"] for u, l in laws.items()})

    # domain comparison: the MP1 ministry -> domain table, applied to the law's first ministry
    table = lawmap_domains.load_table()
    for l in laws.values():
        row = table.get(l["ministry"]) if l["ministry"] else None
        l["domain"] = row.domain if row else ""
    csize, cmin = Counter(comm.values()), defaultdict(Counter)   # cmin: community -> domain -> laws
    for v in nodes:
        if laws[v]["domain"]:
            cmin[comm[v]][laws[v]["domain"]] += 1
    cmajor = {c: (m.most_common(1)[0] if m else ("", 0)) for c, m in cmin.items()}

    rows = []
    for v in nodes:
        l = laws[v]
        c = comm[v]
        maj, mc = cmajor.get(c, ("", 0))
        tot = sum(cmin[c].values()) if c in cmin else 0
        rows.append({
            "uid": v, "title": l["title"], "kind": l["kind"], "ministry": l["ministry"], "domain": l["domain"], "force": l["force"],
            "effective": l["effective"], "in_degree": len(inn.get(v, ())), "out_degree": len(out.get(v, ())),
            "pagerank": pr[v], "kcore": core[v], "betweenness": bc[v], "community": comm[v],
            "community_size": csize[c], "community_domain": maj, "community_share": round(mc / tot, 4) if tot else None,
            "burden_laws": bur[v][0], "burden_articles": bur[v][1], "burden_depth": bur[v][2],
            "burden_d1": bur[v][3], "burden_d2": bur[v][4], "burden_d3": bur[v][5], "burden_weighted": bur[v][6],
            "own_domain_in_community": cmin[c][l["domain"]] if l["domain"] else 0,
            "mismatch": int(bool(l["domain"]) and bool(maj) and l["domain"] != maj and csize[c] >= 10)})
    metric_cols = ["uid", "title", "kind", "ministry", "domain", "force", "in_degree", "out_degree", "pagerank", "kcore",
                   "betweenness", "community", "community_size", "community_domain", "community_share",
                   "burden_laws", "burden_articles", "burden_depth", "burden_d1", "burden_d2", "burden_d3",
                   "burden_weighted", "own_domain_in_community", "mismatch"]
    common.write_tsv(life.out("law_metrics.network.tsv"), metric_cols, rows)

    top = []
    for m in METRICS:
        rk = sorted(rows, key=lambda r: (-r[m], r["uid"]))[:TOP_N]
        for i, r in enumerate(rk, 1):
            top.append({"metric": m, "rank": i, "uid": r["uid"], "article": "", "title": r["title"], "value": r[m],
                        "ministry": r["ministry"], "domain": r["domain"], "force": r["force"]})
    common.write_tsv(life.out("top_laws.tsv"), ["metric", "rank", "uid", "article", "title", "value", "ministry", "domain", "force"], top)

    mism = [r for r in rows if r["mismatch"]]
    mism.sort(key=lambda r: (r["own_domain_in_community"], -(r["community_share"] or 0), r["uid"]))   # rarest own domain first
    common.write_tsv(life.out("community_mismatch.tsv"),
                     ["uid", "article", "title", "ministry", "domain", "force", "community", "community_size", "community_domain",
                      "community_share", "own_domain_in_community"], ({**r, "article": ""} for r in mism))
    crows = []
    for c, sz in sorted(csize.items(), key=lambda x: (-x[1], x[0])):
        members = sorted((r for r in rows if r["community"] == c), key=lambda r: (-r["pagerank"], r["uid"]))
        maj, mc = cmajor.get(c, ("", 0))
        crows.append({"community": c, "size": sz, "domain": maj, "domain_laws": mc,
                      "in_force": sum(r["force"] == IN_FORCE for r in members),
                      "not_yet": sum(r["force"] == LATER for r in members),
                      "top_laws": " | ".join(r["title"] for r in members[:3])})
    common.write_tsv(life.out("communities.tsv"), ["community", "size", "domain", "domain_laws", "in_force", "not_yet", "top_laws"], crows)

    # article graph
    ctx.progress("articles")
    cit_all, cit_x = defaultdict(set), defaultdict(set)
    aout = defaultdict(list)
    for sa, da in sorted(apairs):
        cit_all[da].add(sa)
        if law_of(sa) != law_of(da):
            cit_x[da].add(sa)
        aout[sa].append(da)
    anodes = sorted(set(cit_all) | set(aout))
    apr = pagerank(anodes, aout, iters=100, tol=1e-10)
    want = set()
    ranked_in = sorted(cit_all, key=lambda a: (-len(cit_all[a]), a))[:TOP_N]
    ranked_x = sorted(cit_x, key=lambda a: (-len(cit_x[a]), a))[:TOP_N]
    ranked_pr = sorted(anodes, key=lambda a: (-apr[a], a))[:TOP_N]
    want.update(ranked_in, ranked_x, ranked_pr)
    titles = {}
    for d in common.jsonl(ctx.graph / "units.jsonl"):
        if d["kind"] == "article" and d["uid"] in want:
            titles[d["uid"]] = (d.get("title") or "", d.get("deleted", False))
    arows = []
    for metric, ranked in (("citing_articles", ranked_in), ("citing_articles_other_laws", ranked_x), ("article_pagerank", ranked_pr)):
        for i, a in enumerate(ranked, 1):
            lw = laws[law_of(a)]
            val = {"citing_articles": len(cit_all[a]), "citing_articles_other_laws": len(cit_x[a]),
                   "article_pagerank": apr[a]}[metric]
            arows.append({"metric": metric, "rank": i, "uid": a, "article": a, "title": titles.get(a, ("",))[0],
                          "law": lw["title"], "law_uid": lw["uid"], "force": lw["force"], "value": val,
                          "citing_laws": len({law_of(s) for s in cit_all[a]}), "deleted": int(titles.get(a, ("", False))[1]),
                          "example_citers": " ".join(sorted(cit_all[a])[:3])})
    common.write_tsv(life.out("top_articles.tsv"),
                     ["metric", "rank", "uid", "article", "title", "law", "law_uid", "force", "value", "citing_laws",
                      "deleted", "example_citers"], arows)

    # cross-check with the analyses run's hub_laws (law in-degree from other laws via refs only)
    check = None
    if ctx.analyses and (ctx.analyses / "analysis" / "hub_laws.csv").is_file():
        import csv
        hub = {r["law"]: int(r["in_refs_from_other_laws"]) for r in csv.DictReader(
            (ctx.analyses / "analysis" / "hub_laws.csv").open(encoding="utf-8"))}
        ours = Counter()
        for (a, b), kinds in ledges.items():
            ours[b] += kinds.get("ref", 0)
        top_h = [k for k, _ in sorted(hub.items(), key=lambda x: (-x[1], x[0]))[:TOP_N]]
        top_o = [k for k, _ in sorted(ours.items(), key=lambda x: (-x[1], x[0]))[:TOP_N]]
        check = {"hub_laws_rows": len(hub), "same_count": sum(1 for k, v in hub.items() if ours.get(k, 0) == v),
                 "top30_overlap": len(set(top_h) & set(top_o)),
                 "note": "ours = reference records from other laws per cited law, to compare with hub_laws.csv"}

    stats = {
        "seed": ctx.seed, "pinned_at": ctx.pinned_at, "pivots": 300, "laws": len(nodes), "law_edges": len(ledges),
        "article_nodes": len(anodes), "article_edges": len(apairs), "communities": len(csize),
        "communities_ge10": sum(1 for x in csize.values() if x >= 10),
        "largest_community": max(csize.values()), "mismatch_laws": len(mism),
        "laws_with_domain_in_big_communities": sum(1 for r in rows if r["domain"] and r["community_size"] >= 10),
        "domain_reference": "vocab/ministry_domain.tsv (MP1) applied to the first ministry of the law; mismatch = own domain differs from the community's majority domain, community size >= 10",
        "burden_note": "burden_laws is the transitive total and saturates (most laws reach most of the graph through hub laws); burden_d1/d2/d3 count laws at exactly that distance and burden_weighted counts a law k steps away as 0.5^(k-1), so near dependencies dominate the ranking",
        "edge_kinds": dict(Counter(k for v in ledges.values() for k in v)),
        "split": {m: common.split_stats(rows, "force", lambda r, m=m: r[m]) for m in METRICS},
        "mismatch_by_force": dict(Counter(r["force"] for r in mism)),
        "mismatch_only_law_of_its_domain_in_community": sum(1 for r in mism if r["own_domain_in_community"] == 1),
        "top30_by_force": {m: dict(Counter(t["force"] for t in top if t["metric"] == m)) for m in METRICS},
        "hub_laws_check": check,
    }
    common.write_json(life.out("stats.json"), stats)
    life.counts = {k: stats[k] for k in ("laws", "law_edges", "article_nodes", "article_edges", "communities", "mismatch_laws")}
    return stats
