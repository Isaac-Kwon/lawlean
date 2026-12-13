# SPDX-License-Identifier: Apache-2.0
"""RE3: the amendment impact index.

For every article of the pinned corpus: which articles depend on it, to what depth and through which kind of
edge. The kinds are

  ref         another article cites it (reverse reference)
  mutatis     another article applies it with 준용
  basis       an article of a lower statute (시행령, 시행규칙) cites it as its basis (the "법 제N조" form)
  delegation  it delegates to a lower rule; the lower rule is a statute, a 행정규칙 or a 조례

Depth 1 is a direct dependent; depth 2 depends on a depth-1 article, and so on up to ``max_depth``. Every row
names the source units, so a dependency can be found again in the graph. Counts are exact; the listed entries are
capped per article (``entries_truncated``). ``bodies`` is a hook: the text-body index of PA9 fills it later.
Dependents in laws whose text is not yet in force at the pin date (``later``) are counted apart.
"""
from __future__ import annotations

import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path

from . import graphio
from .graphio import Graph, Progress, art_of

RULE = "reader_impact/1"
KIND_RANK = {"mutatis": 0, "basis": 1, "ref": 2}


def _later(g: Graph, art_uid: str, today: str) -> bool:
    a = g.arts.get(art_uid)
    return bool(a) and not g.in_force(a.law, today)


def adjacency(g: Graph) -> dict[str, list[tuple[str, str, str]]]:
    """target article -> sorted [(dependent article, kind, via)], the strongest kind per dependent article."""
    radj: dict[str, list[tuple[str, str, str]]] = {}
    for tgt, edges in g.rev.items():
        best: dict[str, tuple[str, str]] = {}
        for e in edges:
            sa = art_of(e.src)
            cur = best.get(sa)
            if cur is None or KIND_RANK[e.kind] < KIND_RANK[cur[0]]:
                best[sa] = (e.kind, e.via)
        radj[tgt] = [(sa, k, v) for sa, (k, v) in sorted(best.items())]
    return radj


def direct_entries(g: Graph, tgt: str) -> list[dict]:
    """Depth-1 entries: one per (dependent article, kind), with the units on both ends."""
    groups: dict[tuple[str, str], dict] = {}
    for e in g.rev.get(tgt, ()):
        sa = art_of(e.src)
        k = (sa, e.kind)
        gr = groups.get(k)
        if gr is None:
            gr = groups[k] = {"src_units": set(), "targets": set(), "vias": set(), "n": 0, "certain": False,
                              "surfaces": []}
        gr["src_units"].add(e.src)
        gr["targets"].add(e.dst)
        gr["vias"].add(e.via)
        gr["n"] += 1
        gr["certain"] = gr["certain"] or not e.uncertain
        if e.surface and len(gr["surfaces"]) < 2 and e.surface not in gr["surfaces"]:
            gr["surfaces"].append(e.surface)
    out = []
    for (sa, kind), gr in sorted(groups.items(), key=lambda kv: (KIND_RANK[kv[0][1]], kv[0][0])):
        row = {"depth": 1, "article": sa, "kind": kind, "via": sorted(gr["vias"]),
               "src_units": sorted(gr["src_units"])[:8], "target_units": sorted(gr["targets"])[:8],
               "n_edges": gr["n"], "surface": gr["surfaces"]}
        if not gr["certain"]:
            row["uncertain"] = True
        out.append(row)
    return out


def lower_rules(g: Graph, art: str, rule_titles: dict[str, str], sample: int = 20) -> tuple[list[dict], dict]:
    """Lower rules that the article delegates to: statute (law level), 행정규칙 and 조례 (law.go.kr links)."""
    out: list[dict] = []
    counts = Counter()
    for e in g.deleg.get(art, ()):
        rec = e.get("record") or {}
        undecided = rec.get("status") == "undecided"
        if e.get("dst_rules"):
            for r in e["dst_rules"]:
                out.append({"kind": "delegation", "level": "admrule", "unit": e["src"], "instrument": e.get("to"),
                            "dst": r, "title": rule_titles.get(r), "via": e.get("via"), "issuer": e.get("issuer"),
                            "surface": e.get("surface")})
                counts["admrule_notice"] += 1
        elif e.get("dst_law"):
            row = {"kind": "delegation", "level": "law", "unit": e["src"], "instrument": e.get("to"),
                   "dst": e["dst_law"], "via": e.get("via"), "what": e.get("what"), "surface": e.get("surface")}
            if undecided or e.get("candidates"):
                row["uncertain"] = True
            if e.get("candidates"):
                row["candidates"] = e["candidates"]
            out.append(row)
            counts["delegation_law"] += 1
        else:
            out.append({"kind": "delegation", "level": "unresolved", "unit": e["src"], "instrument": e.get("to"),
                        "via": e.get("via"), "what": e.get("what"), "surface": e.get("surface"), "uncertain": True})
            counts["delegation_unresolved"] += 1
    ord_rows = []
    for e in g.lawgo.get(art, ()):
        undecided = e.get("status") != "decided"
        if e["type"] == "admrule_delegation":
            row = {"kind": "delegation", "level": "admrule", "unit": e["src"], "dst": e["dst_law"], "title": e.get("title"),
                   "target_kind": e.get("target_kind"), "link": e.get("link"), "via": "lawgo"}
            if undecided:
                row["uncertain"] = True
            out.append(row)
            counts["admrule"] += 1
        else:
            counts["ordinance"] += 1
            if len(ord_rows) < sample:
                row = {"kind": "delegation", "level": "ordinance", "unit": e["src"], "dst": e["dst"],
                       "title": e.get("title"), "link": e.get("link"), "via": "lawgo"}
                if undecided:
                    row["uncertain"] = True
                ord_rows.append(row)
    return out + ord_rows, dict(counts)


def bfs(radj, tgt: str, max_depth: int):
    """Depth sets of the dependents of ``tgt``: [(depth, [(article, kind, via, from_article)])]."""
    seen = {tgt}
    frontier = [(tgt, None, None, None)]
    levels = []
    for d in range(1, max_depth + 1):
        nxt = []
        for node, *_ in frontier:
            for sa, k, v in radj.get(node, ()):
                if sa in seen:
                    continue
                seen.add(sa)
                nxt.append((sa, k, v, node))
        if not nxt:
            break
        levels.append((d, nxt))
        frontier = nxt
    return levels


def build(g: Graph, today: str, max_depth: int, cap: int, progress: Progress | None = None):
    """Yield (article_row) for every article that has dependents or lower rules; the last item is the stats dict."""
    radj = adjacency(g)
    rule_titles = {e["dst_law"]: e.get("title") for rows in g.lawgo.values() for e in rows
                   if e["type"] == "admrule_delegation" and e.get("dst_law")}
    stats = {"articles": len(g.art_order), "rows": 0, "no_dependents": 0, "by_status": {}}
    sizes = {"in_force": defaultdict(list), "later_text": defaultdict(list)}
    top = []
    law_in: dict[str, set] = defaultdict(set)            # target law -> distinct dependent articles of other laws
    n = 0
    for uid in g.art_order:
        n += 1
        if progress and n % 2000 == 0:
            progress({"phase": "impact", "done": n, "total": len(g.art_order)})
        a = g.arts[uid]
        later = not g.in_force(a.law, today)
        grp = "later_text" if later else "in_force"
        lower, lcounts = lower_rules(g, uid, rule_titles)
        entries = direct_entries(g, uid) if uid in g.rev else []
        levels = bfs(radj, uid, max_depth) if entries else []
        if not entries and not lower:
            stats["no_dependents"] += 1
            for k in ("d1", "d2", "d3"):
                sizes[grp][k].append(0)
            continue
        counts = {}
        by_kind = Counter()
        laws_d1 = set()
        listed = list(entries)
        for d, items in levels:
            counts[str(d)] = {"all": len(items), "later": sum(_later(g, x[0], today) for x in items)}
            if d == 1:
                by_kind.update(k for _, k, _, _ in items)
                laws_d1 = {g.arts[x[0]].law for x in items if x[0] in g.arts}
            elif len(listed) < cap:
                for sa, k, v, frm in items:
                    if len(listed) >= cap:
                        break
                    listed.append({"depth": d, "article": sa, "kind": k, "via": [v], "from": frm})
        truncated = len(entries) > cap or sum(len(i) for _, i in levels) > len(listed)
        listed = listed[:cap]
        for sa, k, v in radj.get(uid, ()):
            if sa in g.arts and g.arts[sa].law != a.law:
                law_in[a.law].add(sa)
        row = {"uid": uid, "law": a.law, "law_title": g.laws.get(a.law, {}).get("title"), "label": a.label, "title": a.title,
               "deleted": a.deleted, "later_text": later, "counts": counts, "laws_d1": len(laws_d1),
               "by_kind_d1": dict(sorted(by_kind.items())), "entries": listed, "entries_truncated": truncated,
               "lower": lower, "lower_counts": lcounts, "bodies": None,
               "lineage": {"graph_run": g.run_id, "rule": RULE, "edge_kinds": sorted(by_kind) + (["delegation"] if lower else [])}}
        d1 = counts.get("1", {"all": 0})["all"]
        sizes[grp]["d1"].append(d1)
        sizes[grp]["d2"].append(counts.get("2", {"all": 0})["all"])
        sizes[grp]["d3"].append(counts.get("3", {"all": 0})["all"])
        if not later and not a.deleted:
            d1_in = d1 - counts.get("1", {"later": 0})["later"]
            cross = sum(1 for e in entries if g.arts[e["article"]].law != a.law)
            top.append((d1_in, cross, uid))
        stats["rows"] += 1
        stats.setdefault("brief", {})[uid] = [d1, counts.get("1", {"later": 0})["later"], counts.get("2", {"all": 0})["all"],
                                              counts.get("3", {"all": 0})["all"], len(laws_d1)]
        yield row
    stats["sizes"] = {grp: {k: dist(v) for k, v in d.items()} for grp, d in sizes.items()}
    top.sort(key=lambda t: (-t[0], -t[1], t[2]))
    stats["top_in_force"] = top[:200]
    stats["law_in"] = {k: len(v) for k, v in law_in.items()}
    yield stats


def dist(xs: list[int]) -> dict:
    """Distribution of a list of counts (zero-dependent articles included in ``n``)."""
    if not xs:
        return {"n": 0}
    s = sorted(xs)
    n = len(s)

    def q(p):
        return s[min(n - 1, int(p * n))]
    return {"n": n, "zero": sum(1 for x in s if x == 0), "mean": round(statistics.fmean(s), 3), "p50": q(0.5), "p90": q(0.9),
            "p99": q(0.99), "max": s[-1],
            "hist": {b: sum(1 for x in s if lo <= x <= hi) for b, (lo, hi) in HIST.items()}}


HIST = {"0": (0, 0), "1": (1, 1), "2-5": (2, 5), "6-20": (6, 20), "21-100": (21, 100), "101-1000": (101, 1000),
        "1001+": (1001, 10**9)}


def unit_rows(g: Graph, cap: int = 100):
    """Sub-units (항, 호, 목) that are cited directly: their direct dependents."""
    by_unit: dict[str, list[Edge]] = defaultdict(list)
    for tgt, edges in g.rev.items():
        for e in edges:
            if e.dst != tgt:
                by_unit[e.dst].append(e)
    for uid in sorted(by_unit):
        es = by_unit[uid]
        yield {"uid": uid, "article": art_of(uid), "n_edges": len(es),
               "entries": [{"src": e.src, "kind": e.kind, "via": e.via, **({"uncertain": True} if e.uncertain else {})}
                           for e in es[:cap]], "entries_truncated": len(es) > cap,
               "lineage": {"graph_run": g.run_id, "rule": RULE}}


def naive_dependents(run: Path, uid: str) -> dict[str, set]:
    """The direct dependents of ``uid`` read straight from edges.jsonl by string search, independent of the index.
    Used for the hand checks: returns {kind: {source unit}} for edges whose target is the article or one of its units."""
    out: dict[str, set] = defaultdict(set)
    with (run / "edges.jsonl").open("r", encoding="utf-8") as fh:
        for line in fh:
            if uid not in line:
                continue
            e = json.loads(line)
            src = e["src"]
            if art_of(src) == uid:
                continue
            if e["kind"] == "ref":
                d = e.get("dst") or ""
                if d == uid or d.startswith(uid + "."):
                    out["basis" if e.get("via", "").startswith("parent") else "ref"].add(src)
            elif e["kind"] == "mutatis":
                if any(t == uid or t.startswith(uid + ".") for t in e.get("targets") or []):
                    out["mutatis"].add(src)
    return out


HAND_PICKED = [
    ("L001692.A127", "형법 제127조 (공무상 비밀의 누설): cited from many other laws by name (ext edges)"),
    ("L010719.A7", "10ㆍ27법난 피해자의 명예회복 등에 관한 법률 제7조: small law; basis edges from its 시행령"),
    ("L000004.A13", "공증담당영사 법 제13조: 준용 dependents (제17조, 제22조, 제27조, 제32조) beside plain references"),
    ("L001706.A32", "민법 제32조 (비영리법인의 설립과 허가): many dependents in other laws, long chains"),
    ("L001719.A33", "국가공무원법 제33조 (결격사유): cited by other personnel laws; depth 2 and 3"),
]


def index_dependents(g: Graph, uid: str) -> dict[str, set]:
    """The same thing as naive_dependents, read from the loaded indexes (before capping and grouping)."""
    out: dict[str, set] = defaultdict(set)
    for e in g.rev.get(uid, ()):
        out[e.kind].add(e.src)
    return out


def hand_check(g: Graph, uid: str, why: str = "") -> dict:
    naive = naive_dependents(g.run, uid)
    idx = index_dependents(g, uid)
    kinds = sorted(set(naive) | set(idx))
    # a mutatis edge is also a ref edge for the same surface: the index keeps one kind per edge, the naive scan both
    diff = {k: {"only_naive": sorted(naive.get(k, set()) - idx.get(k, set()))[:5],
                "only_index": sorted(idx.get(k, set()) - naive.get(k, set()))[:5]} for k in kinds}
    return {"uid": uid, "why": why, "naive": {k: len(v) for k, v in sorted(naive.items())},
            "index": {k: len(v) for k, v in sorted(idx.items())},
            "match": all(not d["only_naive"] and not d["only_index"] for d in diff.values()), "diff": diff}


def run(cfg: dict, path_of, ctx: dict, progress) -> dict:
    """The reader impact stage. cfg: graph (Path), analyses (Path|None), max_depth, cap, today, checks [(uid, why)]."""
    g = graphio.load_graph(cfg["graph"], progress)
    today = cfg["today"]
    n_rows = 0
    stats = None
    with path_of("impact_articles.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for r in build(g, today, cfg["max_depth"], cfg["cap"], progress):
            if "uid" not in r:
                stats = r
                break
            fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
            n_rows += 1
    n_units = 0
    with path_of("impact_units.jsonl").open("w", encoding="utf-8", newline="\n") as fh:
        for r in unit_rows(g):
            fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
            n_units += 1
    progress({"phase": "checks", "done": 0, "total": len(cfg["checks"])})
    checks = [hand_check(g, u, w) for u, w in cfg["checks"] if u in g.arts]
    top = []
    brief = stats["brief"]
    for d1_in, cross, uid in stats["top_in_force"][:30]:
        a = g.arts[uid]
        b = brief[uid]
        top.append({"rank": len(top) + 1, "uid": uid, "law": g.laws[a.law]["title"], "label": a.label, "title": a.title,
                    "dependents_d1_in_force": d1_in, "dependents_d1_other_law": cross, "dependents_d2": b[2],
                    "dependents_d3": b[3], "laws_d1": b[4]})
    hub = graphio.hub_laws(cfg["analyses"]) if cfg.get("analyses") else []
    law_in = stats["law_in"]
    mine = sorted(law_in.items(), key=lambda kv: (-kv[1], kv[0]))[:30]
    theirs = [h["law"] for h in hub[:30]]
    cross = {"hub_laws_top30": theirs, "reader_top30_laws": [k for k, _ in mine],
             "overlap_top30": len(set(theirs) & {k for k, _ in mine}) if hub else None,
             "note": "hub_laws counts reference edges from other laws; this index counts distinct dependent articles of other laws"}
    laws_later = sum(1 for l in g.laws.values() if l["effective"] > today)
    out_stats = {"sizes": stats["sizes"], "articles": stats["articles"], "rows": stats["rows"], "no_dependents": stats["no_dependents"],
                 "laws": len(g.laws), "laws_later_text": laws_later, "edge_counts": g.counts, "unit_rows": n_units,
                 "top30": top, "hub_cross_check": cross, "hand_checks": checks}
    path_of("impact_stats.json").write_text(json.dumps(out_stats, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    path_of("impact_report.md").write_text(report_md(out_stats, cfg), encoding="utf-8", newline="\n")
    progress({"phase": "done", "done": 1, "total": 1})
    counts = {"articles": stats["articles"], "rows": n_rows, "unit_rows": n_units, "no_dependents": stats["no_dependents"],
              "laws_later_text": laws_later}
    return {"counts": counts, "stats": out_stats,
            "outputs": ["impact_articles.jsonl", "impact_units.jsonl", "impact_stats.json", "impact_report.md"]}


def report_md(st: dict, cfg: dict) -> str:
    L = ["# Amendment impact index (RE3)", "",
         "Review aid, not legal advice: each line points to the citing unit. Counts come from the reference graph; "
         "unresolved references (not in the graph) are not counted. `later` = the law text is not yet in force at "
         f"{cfg['today']}.", "",
         f"Articles: {st['articles']:,}; with dependents or lower rules: {st['rows']:,}; without: {st['no_dependents']:,}; "
         f"laws with later text: {st['laws_later_text']:,}.", "", "## Size distribution (dependent articles per article)", "",
         "| status | depth | n | zero | mean | p50 | p90 | p99 | max |", "|---|---|---|---|---|---|---|---|---|"]
    for grp, d in st["sizes"].items():
        for k, v in d.items():
            L.append(f"| {grp} | {k[1:]} | {v['n']:,} | {v.get('zero', 0):,} | {v.get('mean')} | {v.get('p50')} | {v.get('p90')} | "
                     f"{v.get('p99')} | {v.get('max')} |")
    L += ["", "## Top 30 most depended-on articles (in force, direct dependents)", "",
          "| # | article | direct | other law | depth 2 | depth 3 | laws |", "|---|---|---|---|---|---|---|"]
    for t in st["top30"]:
        L.append(f"| {t['rank']} | {t['law']} {t['label']} {t['title']} (`{t['uid']}`) | {t['dependents_d1_in_force']} | "
                 f"{t['dependents_d1_other_law']} | {t['dependents_d2']} | {t['dependents_d3']} | {t['laws_d1']} |")
    c = st["hub_cross_check"]
    L += ["", "## Cross-check with hub_laws (analyses run)", "", f"Overlap of the two top-30 law lists: {c['overlap_top30']}. {c['note']}.",
          "", "## Hand checks (independent scan of edges.jsonl)", ""]
    for h in st["hand_checks"]:
        L.append(f"- `{h['uid']}`: naive {h['naive']} / index {h['index']} -> {'match' if h['match'] else 'DIFFERENT'}. {h['why']}")
    return "\n".join(L) + "\n"
