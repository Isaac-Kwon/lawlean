# SPDX-License-Identifier: Apache-2.0
"""XK11+XK13 stage body: ranges on delegation edges (decree value against the statutory range) and per-concept distributions.

Pass 1 reads `edges.jsonl` (delegation edges and the references of subordinate laws to the delegating units); pass 2 reads
`units.jsonl` once: it parses the texts of the units that matter for the ranges and feeds every unit to the distribution.
The per-unit in-force flag comes from `unit_dates.jsonl` (XK1, optional): an article that takes effect after the pin is
`not_yet_in_force`; without a row the law-level date decides (basis `law`). Results are review candidates.
"""
from __future__ import annotations

from collections import Counter, defaultdict

from lawlean.corpus import unitdates
from lawlean.corpus.slots import sentences
from lawlean.lean import quantity as QT
from lawlean.survey import common
from lawlean.survey.common import IN_FORCE, LATER, Ctx, article_of, law_of

from . import annex, concept as C, delegation as D, distribution, sampling
from . import values as V

GRAPH_FILES = ("units.jsonl", "edges.jsonl")
RULE_FILES: tuple = ()
LEGAL_FILES: tuple = ()
UNIT_KINDS = ("article", "paragraph", "item", "subitem")
RANGE_COLS = ["src", "article", "law_uid", "law", "force", "effective", "instrument", "dst_law", "concept", "concept_how",
              "needle", "value_type", "range", "result", "reason", "n_pairs", "n_in_range", "n_out_of_range",
              "n_partial_overlap", "n_not_comparable", "surface", "sentence"]
PAIR_COLS = ["src", "article", "law_uid", "law", "src_force", "dst", "dst_law", "dst_force", "dst_effective", "link", "concept",
             "range", "value", "result", "reason", "surface", "dst_surface", "dst_sentence", "key"]
DIST_COLS = ["concept", "vtype", "cmp", "base", "anchor", "force", "n", "laws", "distinct", "min", "median", "max", "mode",
             "mode_share", "top_values"]
OUT_COLS = ["concept", "vtype", "cmp", "base", "anchor", "force", "value", "n_value", "n_group", "laws_group", "side",
            "fence_low", "fence_high", "examples"]
STAGED_COLS = ["concept", "vtype", "cmp", "value", "uid", "article", "law_uid", "effective", "basis", "surface"]


def force_fn(laws: dict, article_rows: list[dict], at: str):
    by_art = {r["uid"]: r for r in article_rows if r.get("uid")}

    def force(uid: str):
        r = by_art.get(article_of(uid))
        st = unitdates.flag_status(r.get("effective", ""), at) if r else None
        if st is not None:
            return (IN_FORCE if st else LATER), {"effective": unitdates.iso(r["effective"]), "basis": "article"}
        lw = laws.get(law_of(uid))
        if lw is None:
            return None, {}
        return lw["force"], {"effective": lw.get("effective") or "", "basis": "law"}
    return force


def read_edges(ctx: Ctx, laws: dict) -> tuple[list[dict], dict]:
    """(delegation edges with a target law, {article of the referred unit: [(referring unit, referred unit)]})."""
    delegs, refs = [], defaultdict(list)
    n = 0
    for e in common.jsonl(ctx.graph / "edges.jsonl"):
        n += 1
        if n % common.PROGRESS_EVERY == 0:
            ctx.progress("edges", n, 0)
        k = e.get("kind")
        if k == "delegation":
            if e.get("dst_law") and e.get("src") and law_of(e["src"]) in laws and e["dst_law"] in laws:
                delegs.append({"src": e["src"], "dst_law": e["dst_law"], "to": e.get("to") or "", "what": e.get("what") or ""})
        elif k == "ref" and e.get("dst") and e.get("src"):
            ls = laws.get(law_of(e["src"]))
            if ls and ls.get("parent_uid") and law_of(e["dst"]) != law_of(e["src"]):
                refs[article_of(e["dst"])].append((e["src"], e["dst"]))
    delegs.sort(key=lambda d: (d["src"], d["dst_law"]))
    return delegs, refs


def candidates_of(d: dict, refs: dict) -> dict[str, dict]:
    """{referring unit: link level} of the units of the target law that refer to the delegating unit."""
    out = {}
    for rs, rd in refs.get(article_of(d["src"]), ()):
        if law_of(rs) == d["dst_law"] and (rd == d["src"] or d["src"].startswith(rd + ".") or rd.startswith(d["src"] + ".")):
            out.setdefault(rs, D.link_level(rd, d["src"]))
    return out


def ancestors(uid: str):
    parts = uid.split(".")
    for i in range(len(parts) - 1, 1, -1):
        yield ".".join(parts[:i])


def run(ctx: Ctx, life, opts: dict | None = None) -> dict:
    opts = opts or {}
    laws = common.load_laws(ctx.graph)
    at = ctx.pinned_at
    rows = list(common.jsonl(opts["unit_dates"])) if opts.get("unit_dates") else []
    force = force_fn(laws, rows, at)
    ctx.progress("edges")
    delegs, refs = read_edges(ctx, laws)
    cand_of = {id(d): candidates_of(d, refs) for d in delegs}
    ref_units = {u for c in cand_of.values() for u in c}
    src_units = {d["src"] for d in delegs}
    want = ref_units | src_units
    text, kids = {}, defaultdict(list)
    dist = distribution.Dist() if opts.get("distributions", True) else None
    n = unnamed_units = 0
    ctx.progress("units")
    for u in common.jsonl(ctx.graph / "units.jsonl"):
        n += 1
        if n % common.PROGRESS_EVERY == 0:
            ctx.progress("units", n, 1187468, item=u["uid"])
        uid, t = u["uid"], u.get("text") or ""
        if u.get("kind") not in UNIT_KINDS or u.get("deleted") or not t:
            continue
        top = next((a for a in ancestors(uid) if a in ref_units), None)
        if uid in want or top:
            text[uid] = t
            if top:
                kids[top].append(uid)
        if dist is not None and law_of(uid) in laws:
            f, flag = force(uid)
            if f:
                for s in sentences(t):
                    for o in V.occurrences(s):
                        concept, _ = C.concept_of(s, o["start"], o["end"])
                        dist.add(concept, o, f, uid, law_of(uid), flag)
    ctx.progress("ranges", 0, len(delegs))
    range_rows, pair_rows = [], []
    n_range_srcs = 0
    for i, d in enumerate(delegs, 1):
        if i % 2000 == 0:
            ctx.progress("ranges", i, len(delegs), item=d["src"])
        t = text.get(d["src"])
        if not t:
            continue
        allr = D.ranges_of(d["src"], t)
        ranges = [r for r in allr if not d["to"] or r["instrument"] == d["to"]] or allr
        if not ranges:
            continue
        n_range_srcs += 1
        lw = laws[law_of(d["src"])]
        sf, sflag = force(d["src"])
        cands = []
        for ru, link in sorted(cand_of[id(d)].items()):
            for uid in [ru, *sorted(kids.get(ru, ()))]:
                if uid not in text:
                    continue
                f, flag = force(uid)
                cands.append({"uid": uid, "text": text[uid], "scope": text[ru] if uid != ru else "", "force": f or "", "flag": flag,
                              "link": link})
        for r in ranges:
            pairs = D.evaluate(r, cands)
            res = D.overall(pairs)
            c = Counter(p["result"] for p in pairs)
            reason = Counter(p["reason"] for p in pairs if p["result"] == res).most_common(1)[0][0]
            base = {"src": d["src"], "article": article_of(d["src"]), "law_uid": lw["uid"], "law": lw["title"]}
            range_rows.append({**base, "force": sf or "", "effective": sflag.get("effective", ""), "instrument": r["instrument"],
                               "dst_law": d["dst_law"], "concept": r["concept"], "concept_how": r["how"], "needle": r["needle"],
                               "value_type": r["vtype"], "range": r["show"], "result": res, "reason": reason,
                               "n_pairs": len(pairs) if pairs[0]["dst"] else 0, "n_in_range": c["in_range"],
                               "n_out_of_range": c["out_of_range"], "n_partial_overlap": c["partial_overlap"],
                               "n_not_comparable": c["not_comparable"], "surface": r["surface"], "sentence": r["sentence"][:400]})
            for p in pairs:
                pair_rows.append({**base, "src_force": sf or "", "dst": p["dst"], "dst_law": d["dst_law"], "dst_force": p["dst_force"],
                                  "dst_effective": p["dst_effective"], "link": p["link"], "concept": r["concept"], "range": r["show"],
                                  "value": p["value"], "result": p["result"], "reason": p["reason"], "surface": r["surface"],
                                  "dst_surface": p["surface"], "dst_sentence": p["dst_sentence"],
                                  "key": f"{d['src']}|{p['dst']}|{r['surface']}|{p['surface']}"})
    ctx.progress("write")
    common.write_tsv(life.out("ranges.tsv"), RANGE_COLS, range_rows)
    common.write_tsv(life.out("range_values.tsv"), PAIR_COLS, pair_rows)
    stats = {"seed": ctx.seed, "pinned_at": at, "delegation_edges": len(delegs), "delegating_units_with_range": n_range_srcs,
             "ranges": len(range_rows), "pairs": sum(1 for p in pair_rows if p["dst"]),
             "ranges_by_result": dict(Counter(r["result"] for r in range_rows)),
             "pairs_by_result": dict(Counter(p["result"] for p in pair_rows if p["dst"])),
             "not_comparable_reasons": dict(Counter(r["reason"].split(":")[0] for r in range_rows if r["result"] == "not_comparable")),
             "annex_values": len(annex.read(None)), "annex_status": annex.STATUS}
    samples = []
    pool = {"in_range": [], "out_of_range": [], "partial_overlap": [], "not_comparable": []}
    for p in pair_rows:
        pool[p["result"]].append({**p, "why": p["reason"]})
    for g, rs in pool.items():
        samples += common.merge_judgements(common.sample_rows(rs, "key", ctx.seed), ctx.judged, g)
    out_rows = []
    if dist is not None:
        drows, out_rows = dist.rows(), dist.outliers()
        common.write_tsv(life.out("distribution.tsv"), DIST_COLS, drows)
        common.write_tsv(life.out("outliers.tsv"), OUT_COLS, out_rows)
        common.write_tsv(life.out("staged_values.tsv"), STAGED_COLS, sorted(dist.staged, key=lambda r: (r["uid"], r["surface"])))
        for r in out_rows:
            r["key"] = f"{r['concept']}|{r['vtype']}|{r['cmp']}|{r['base']}|{r['anchor']}|{r['force']}|{r['value']}"
        samples += common.merge_judgements(common.sample_rows(out_rows, "key", ctx.seed), ctx.judged, "outlier")
        stats.update({"concept_groups": len(dist.g), "distribution_rows": len(drows), "outliers": len(out_rows),
                      "staged_values": len(dist.staged), "values_without_concept": dict(dist.unnamed)})
    common.write_tsv(life.out("samples.tsv"), sampling.SAMPLE_COLS, [sampling.flat(s) for s in samples])
    stats["judged"] = common.judged_counts(samples)
    common.write_json(life.out("stats.json"), stats)
    life.counts = {"delegation_edges": len(delegs), "ranges": len(range_rows), "pairs": stats["pairs"],
                   "out_of_range": stats["pairs_by_result"].get("out_of_range", 0), "outliers": len(out_rows),
                   "staged_values": len(dist.staged) if dist is not None else 0, "annex_values": 0}
    life.descriptions = {
        "delegation_edges": "delegation edges of edges.jsonl with a target law",
        "ranges": "rows of ranges.tsv: statutory ranges before a delegation wording (one per range sentence and edge)",
        "pairs": "rows of range_values.tsv with a decree value (one per value compared)",
        "out_of_range": "pairs whose decree value interval is disjoint from the statutory range (review candidates)",
        "outliers": "rows of outliers.tsv: values outside the log IQR fence of their concept group",
        "staged_values": "rows of staged_values.tsv: values of units not yet in force at the pin (kept apart from every in-force table)",
        "annex_values": "annex (별표) values read; 0 until the annex run exists (TODO)"}
    return stats
