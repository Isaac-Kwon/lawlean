# SPDX-License-Identifier: Apache-2.0
"""One verify run: load the graph and the API network, check in worker processes, write the run directory."""
from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

from lawlean.graph import lawgo_links
from lawlean.platform import runfiles
from lawlean.llmops import lawgo, lawgo_net, runs
from lawlean.llmops.lawgo_net import write_json, write_jsonl
from lawlean.verify import broken, core, crosslaw, delegation, samelaw

STAGE = "verify-refs"
LABELS = Path(__file__).resolve().parent / "labels"
_EXISTS: dict = {}
_TITLES: dict = {}
_INFO: dict = {}
PER_CLASS, PER_FLAG, PER_KIND, N_EDGES, N_UNITS = 8, 5, 5, 100, 40
N_DELEG = {"confirmed": 40, "unconfirmed": 40, "no_target": 40, "not_covered": 10, "target_from_api": 40}
N_NOTICE = 40      # delegation edges of the "○○장관이 정하여 고시" form, a stratum of their own
N_DELEG_API, N_DELEG_MISSED, N_FILLS = 30, 20, 30


def _init(exists: dict, titles: dict, info: dict) -> None:
    _EXISTS.update(exists)
    _TITLES.update(titles)
    _INFO.update(info)


def check_laws(jobs: list) -> tuple[list, list, list]:
    """One worker task: [(payload, items, api_by_src, mst_bad, delegations)] ->
    (cross-law rows, same-law results, delegation results)."""
    cross, same, deleg = [], [], []
    for payload, items, api_by_src, mst_bad, api_deleg in jobs:
        if items:
            cross += crosslaw.classify(payload, _TITLES, items, _EXISTS, mst_bad, api_by_src)
        same.append(samelaw.check(payload, _EXISTS))
        deleg.append(delegation.check(payload, api_deleg, _INFO))
    return cross, same, deleg


def chunks(payloads: list, size: int) -> list[list]:
    """Jobs packed to about `size` units each."""
    out, cur, n = [], [], 0
    for job in payloads:
        cur.append(job)
        n += len(job[0]["units"])
        if n >= size:
            out.append(cur)
            cur, n = [], 0
    return out + ([cur] if cur else [])


def read_labels(folder: Path = LABELS) -> dict[tuple, dict]:
    out = {}
    for f in sorted(folder.glob("*.jsonl")):
        for line in f.read_text(encoding="utf-8").splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["set"], r["key"]] = r
    return out


def cross_key(r: dict) -> str:
    return "|".join([r["status"], *r["key"]])


def edge_key(r: dict) -> str:
    return f"{r['src']}|{r['start']}|{r['dst']}"


def deleg_key(r: dict) -> str:
    return f"{r['src']}|{r['start']}|{r['to']}|{','.join(r['targets'])}"


def api_only_key(r: dict) -> str:
    return f"{r['src']}|{r['article']}|{r['dst']}"


def missed_key(r: dict) -> str:
    return f"{r['src']}|{r['start']}"


def pick(rng: random.Random, pool: list, n: int) -> list:
    return rng.sample(pool, min(n, len(pool)))


def samples(cross: list, flagged: list, missed: list, graph: core.Graph, seed: int) -> dict[str, list]:
    """Seeded samples; rows are in a stable order before sampling, so a rerun on the same inputs repeats them."""
    out: dict[str, list] = {"cross": [], "flags": [], "missed": [], "edges": [], "units": []}
    pools = defaultdict(list)
    for r in cross:
        pools[r["status"], r["cls"]].append(r)
    for k in sorted(pools):
        out["cross"] += pick(random.Random(f"{seed}|{k}"), pools[k], PER_CLASS)
    for name, rows, field, n in (("flags", flagged, "flag", PER_FLAG), ("missed", missed, "kind", PER_KIND)):
        pools = defaultdict(list)
        for r in rows:
            pools[r[field]].append(r)
        for k in sorted(pools):
            out[name] += pick(random.Random(f"{seed}|{k}"), pools[k], n)
    intra, units = [], []
    for law in sorted(graph.units):
        refs = graph.refs.get(law, {})
        for uid, text, deleted in graph.units[law]:
            here = [e for e in refs.get(uid, []) if e.get("dst") and core.law_of(e["dst"]) == law]
            intra += [(uid, e["start"], e["dst"], e["surface"], e["via"]) for e in here]
            if not deleted and core.article_of(uid) and samelaw.RE_CANDIDATE.search(text):
                units.append((law, uid, text))
    for uid, start, dst, surface, via in pick(random.Random(f"{seed}|edges"), intra, N_EDGES):
        text = next(t for u, t, _ in graph.units[core.law_of(uid)] if u == uid)
        out["edges"].append({"src": uid, "start": start, "dst": dst, "surface": surface, "via": via,
                             "text": core.snippet(text, start, start + len(surface), 120)})
    for law, uid, text in pick(random.Random(f"{seed}|units"), units, N_UNITS):
        out["units"].append({"src": uid, "text": text, "edges": [
            [e["surface"], e.get("dst")] for e in graph.refs.get(law, {}).get(uid, [])]})
    return out


def precision(rows: list, labels: dict, name: str, key, group) -> dict[str, list]:
    """{group: [labelled, correct]} over the labelled rows; rows sharing a key were read once and count once."""
    out: dict[str, list] = defaultdict(lambda: [0, 0])
    for r in {key(r): r for r in rows}.values():
        lab = labels.get((name, key(r)))
        if lab:
            out[group(r)][0] += 1
            out[group(r)][1] += lab["verdict"] == "ok"
    return dict(out)


def frac(v: list | None) -> str:
    return f"{v[1]}/{v[0]} ({v[1] / v[0]:.0%})" if v and v[0] else "-"


def delegation_section(drows: list, dapi: list, dmissed: list, phrases: Counter, picked: dict,
                       labels: dict, dfills: list | None = None) -> tuple[list[str], dict]:
    """Precision counts every row that carries a hand label, whichever run's sample it was read in: a label read
    for an earlier graph still holds for the same edge (same unit, offset, instrument and targets)."""
    status = Counter(r["status"] for r in drows)
    subs = Counter((r["status"], r["sub"]) for r in drows)
    api_subs = Counter(r["sub"] for r in dapi)
    edge = precision(drows, labels, "deleg", deleg_key, lambda r: r["status"])
    notice_rows = [r for r in drows if r.get("via") == "delegation_notice"]
    notice = precision(notice_rows, labels, "deleg", deleg_key, lambda r: "all")
    notice_status = Counter(r["status"] for r in notice_rows)
    causes = Counter()
    for r in {deleg_key(r): r for r in drows}.values():
        lab = labels.get(("deleg", deleg_key(r)))
        if lab and lab.get("cause"):
            causes[r["status"], lab["verdict"], lab["cause"]] += 1
    api_real = precision(dapi, labels, "deleg_api", api_only_key, lambda r: "all")
    miss_real = precision(dmissed, labels, "deleg_missed", missed_key, lambda r: "all")
    fills_ok = precision(dfills if dfills is not None else picked["deleg_fills"], labels, "deleg_fills", missed_key,
                         lambda r: "all")

    out = ["", "## Delegation edges", "",
           "Delegation edges are not guaranteed correct: they are rule-based, and the figures below are estimates.",
           f"Edges: {len(drows)}. Confirmed = law.go.kr delegates from the same unit or article to the edge's",
           "target (ordinances and notices: to an instrument of that class; no particular target is named).",
           "Precision = seeded sample read against the article text: the phrase delegates, and the target law",
           "(where the edge should have one) is right.", "",
           "| stratum | edges | precision (hand-checked) |", "|---|---|---|"]
    for k, n in status.most_common():
        out.append(f"| {k} | {n} | {frac(edge.get(k))} |")
    out += ["", "| stratum | detail | edges |", "|---|---|---|"]
    out += [f"| {a} | {b} | {n} |" for (a, b), n in sorted(subs.items(), key=lambda kv: (kv[0][0], -kv[1]))]
    if notice_rows:
        out += ["", f"Of these, {len(notice_rows)} edges are of the '○○장관이 정하여 고시' form (no instrument word; "
                "target class: notice): " + ", ".join(f"{k} {n}" for k, n in notice_status.most_common())
                + f". Hand-checked sample of that form: {frac(notice.get('all'))}."]
    if causes:
        out += ["", "Notes from the hand check:", ""]
        out += [f"- {a}, {v}: {c} ({n})" for (a, v, c), n in sorted(causes.items())]
    total = phrases["instrument"] + phrases["notice"]
    out += ["", f"Quoted wording of a parent's delegation, which 02 keeps out of the edges: {phrases['quoted']} "
            f"phrases. Hand-checked sample, rightly left out: {frac(fills_ok.get('all'))}."]
    out += ["", "### Recall", "",
            f"API delegations (source article, target) with no matching edge: {len(dapi)}. "
            f"Hand-checked sample, a delegation the text makes and the graph should carry: "
            f"{frac(api_real.get('all'))}.", "", "| cause | rows |", "|---|---|"]
    out += [f"| {k} | {n} |" for k, n in api_subs.most_common()]
    out += ["", f"Delegation wording in live articles: {total}. With an edge: {phrases['instrument_covered']} of "
            f"{phrases['instrument']} naming an instrument, {phrases['notice_covered']} of {phrases['notice']} "
            "of the '장관이 정하여 고시' form.",
            f"Without an edge: {len(dmissed)}. Hand-checked sample, really a delegation: "
            f"{frac(miss_real.get('all'))}.", ""]
    counts = {"edges": len(drows), "status": status, "sub": {f"{a}/{b}": n for (a, b), n in sorted(subs.items())},
              "api_only": api_subs, "phrases": phrases, "precision": edge,
              "api_only_real": api_real.get("all"), "missed_real": miss_real.get("all"),
              "notice_edges": len(notice_rows), "notice_status": notice_status, "notice_precision": notice.get("all"),
              "quoted_left_out": fills_ok.get("all")}
    return out, counts


def run(graph_dir: Path, cache: Path, out_root: Path, view, network: Path | None = None, to: Path | None = None,
        seed: int = 0, broken_csv: Path | None = None, snapshot: Path | None = None) -> Path:
    if snapshot is None and (Path(graph_dir) / lawgo_links.SNAPSHOT_FILE).exists():
        snapshot = Path(graph_dir) / lawgo_links.SNAPSHOT_FILE      # the cached answers the graph itself read
    lawgo_net.ONLY = lawgo_links.read_snapshot(snapshot) if snapshot else None
    lawgo_net.PREFER = {u: int(r["mst"]) for u, r in lawgo.laws_of(graph_dir).items() if str(r.get("mst", "")).isdigit()}
    view.phase("building the API network from the response cache")
    edges, covered, mst = crosslaw.api_network(cache, network)
    view.phase("comparing article pairs")
    pairs = crosslaw.pair_rows(edges, graph_dir, covered)
    evidence = crosslaw.api_evidence(edges)
    api_by_src: dict = defaultdict(lambda: defaultdict(set))
    for src, sa, dst, ta in evidence:
        api_by_src[src, sa][ta].add(dst)
    deleg_api = delegation.api_evidence(edges)
    view.phase("loading the graph")
    graph = core.Graph(graph_dir, view.log)
    titles = {u: r["title"] for u, r in graph.laws.items()}
    mst_bad = {u for u, m in mst.items() if u in graph.laws and m != graph.laws[u]["mst"]}
    status = Counter(s for s, _ in pairs)
    items: dict[str, list] = defaultdict(list)
    for s, key in pairs:
        if s != "both":
            items[key[0]].append((s, key, evidence.get(key, [])))
    by_law: dict = defaultdict(dict)
    for (src, sa), v in api_by_src.items():
        by_law[src][src, sa] = dict(v)
    jobs = []
    for law in sorted(set(graph.units) | set(items)):
        mine = items.get(law, [])
        jobs.append((graph.law_payload(law), mine, by_law.get(law, {}),
                     {u for u in (law, *(k[2] for _, k, _ in mine)) if u in mst_bad}, deleg_api.get(law, [])))
    packed = chunks(jobs, max(1, sum(len(j[0]["units"]) for j in jobs) // 200))
    all_titles = {lawgo.norm_title(t) for t in titles.values()}
    info = {"laws": {u: {"title": t} for u, t in titles.items()}, "titles": all_titles,
            "short_titles": {t.split("의")[0]: True for t in all_titles if t.endswith(("시행령", "시행규칙"))},
            "covered": set(covered.get("lsDelegated", ())) | set(covered.get("thdCmpDeleg", ()))}
    view.phase("checking laws")
    tasks = [(f"{c[0][0]['law']}..{c[-1][0]['law']}", (c,)) for c in packed]
    results = view.map(check_laws, tasks, initializer=_init, initargs=(graph.exists, titles, info))

    view.phase("writing the report")
    cross = sorted((r for c, _, _ in results for r in c), key=lambda r: (r["status"], r["key"]))
    same = [s for _, ss, _ in results for s in ss]
    total = Counter()
    for s in same:
        for k in ("edges", "cross_edges", "ok", "range_interior", "range_edges", "mentions", "covered", "not_unit"):
            total[k] += s[k]
    flags = sum((s["flags"] for s in same), Counter())
    cands = sum((s["candidates"] for s in same), Counter())
    by_via = sum((s["by_via"] for s in same), Counter())
    flagged = sorted((r for s in same for r in s["flagged"]), key=lambda r: (r["flag"], r["src"], r["start"]))
    missed = sorted((r for s in same for r in s["missed"]), key=lambda r: (r["kind"], r["src"], r["start"]))
    deleg = [d for _, _, ds in results for d in ds]
    drows = sorted((r for d in deleg for r in d["rows"]), key=lambda r: (r["src"], r["start"], r["to"]))
    dapi = sorted((r for d in deleg for r in d["api_only"]), key=lambda r: (r["src"], r["article"], r["dst"]))
    dmissed = sorted((r for d in deleg for r in d["missed"]), key=lambda r: (r["src"], r["start"]))
    phrases = sum((d["phrases"] for d in deleg), Counter())
    dfills = sorted((r for d in deleg for r in d["fills"]), key=lambda r: (r["src"], r["start"]))

    picked = samples(cross, flagged, missed, graph, seed)
    picked["deleg"] = [r for s, n in N_DELEG.items()
                       for r in pick(random.Random(f"{seed}|deleg|{s}"), [x for x in drows if x["status"] == s], n)]
    picked["deleg_notice"] = pick(random.Random(f"{seed}|deleg_notice"),
                                  [x for x in drows if x.get("via") == "delegation_notice"], N_NOTICE)
    picked["deleg_api"] = pick(random.Random(f"{seed}|deleg_api"), dapi, N_DELEG_API)
    picked["deleg_missed"] = pick(random.Random(f"{seed}|deleg_missed"), dmissed, N_DELEG_MISSED)
    picked["deleg_fills"] = pick(random.Random(f"{seed}|deleg_fills"), dfills, N_FILLS)
    labels = read_labels()

    classes = Counter((r["status"], r["cls"]) for r in cross)
    subs = Counter((r["status"], r["cls"], r["sub"]) for r in cross)
    prec = precision(cross, labels, "cross", cross_key, lambda r: f"{r['status']} / {r['cls']}")
    flag_prec = precision(flagged, labels, "flag", edge_key, lambda r: r["flag"])
    edge_prec = precision(picked["edges"], labels, "edge", edge_key, lambda r: "all")
    recall = [0, 0]                                   # written references, of them with the right edge
    n_units = 0
    for r in picked["units"]:
        lab = labels.get(("recall", r["src"]))
        if lab:
            n_units += 1
            recall[0] += lab["refs"]
            recall[1] += lab["found"]
    deleg_out, deleg_counts = delegation_section(drows, dapi, dmissed, phrases, picked, labels, dfills)
    counts = {"pairs": status, "cross_classes": {f"{s}/{c}": n for (s, c), n in sorted(classes.items())},
              "cross_sub": {"/".join(k): n for k, n in sorted(subs.items())}, "same_law": total,
              "same_law_via": by_via, "flags": flags, "candidates": cands,
              "precision_cross": prec, "precision_flags": flag_prec, "precision_edges": edge_prec,
              "recall": {"units": n_units, "refs": recall[0], "found": recall[1]},
              "delegation": deleg_counts, "api_laws": {t: len(v) for t, v in covered.items()}}

    out = ["# Article references: verification", "",
           "Every row and flag is a review candidate, not an error.", "",
           f"Graph: {Path(graph_dir).name}. API answers cached: "
           + ", ".join(f"{t} {len(v)}" for t, v in covered.items()) + f". MST mismatches: {len(mst_bad)}.",
           (f"Cached answers read: the {len(lawgo_net.ONLY)} files of the snapshot {Path(snapshot).name} "
            f"(sha256 {runs.sha256(Path(snapshot))[:12]}…)." if snapshot else
            "Answers collected later are picked up by a rerun."),
           f"Units of amending acts quoting another law's wording, not checked: {graph.amendment_units}.", "",
           "## Cross-law article citations (against law.go.kr)", "",
           f"Article pairs: both {status['both']}, API only {status['api_only']}, graph only {status['graph_only']}.",
           "Graph-only pairs are counted only between laws for which the API gives some target article.",
           "Precision: share of hand-checked rows whose class is the right explanation.", "",
           "| status | class | rows | hand-checked precision |", "|---|---|---|---|"]
    for (s, c), n in sorted(classes.items(), key=lambda kv: (kv[0][0], -kv[1])):
        out.append(f"| {s} | {c} | {n} | {frac(prec.get(f'{s} / {c}'))} |")
    out += ["", "| status | class | detail | rows |", "|---|---|---|---|"]
    out += [f"| {s} | {c} | {d} | {n} |" for (s, c, d), n in sorted(subs.items()) if d]
    out += ["", "## References inside one law", "",
            f"Edges: {total['edges']} (other laws: {total['cross_edges']}). Passing every rule: {total['ok']}.",
            f"Ranges: {total['range_edges']} recorded by their two ends, {total['range_interior']} articles "
            "between the ends have no edge of their own.", "",
            "| flag | edges | hand-checked: defect confirmed |", "|---|---|---|"]
    for f, n in flags.most_common():
        v = flag_prec.get(f)
        out.append(f"| {f} | {n} | {frac([v[0], v[0] - v[1]]) if v else '-'} |")
    out += ["", f"Edge precision, seeded random sample: {frac(edge_prec.get('all'))}.", "",
            "### Reference-like text with no edge", "",
            f"Mentions in live articles: {total['mentions']}, overlapping an edge: {total['covered']}, read by 02 as no unit "
            f"citation (annex row, treaty article, replacement wording …): {total['not_unit']}.", "",
            "| kind | mentions |", "|---|---|"]
    out += [f"| {k} | {n} |" for k, n in cands.most_common()]
    out += ["", f"Recall, seeded sample of {n_units} units read by hand: {frac(recall)} written references have "
            "the right edge (a range counts its two written ends)."]
    out += deleg_out
    flagged_rows = broken.flagged_from_csv(broken_csv) if broken_csv else broken.flagged_from_graph(graph)
    broken_res = broken.check(broken.read_labels(), flagged_rows, bool(broken_csv))
    out += broken.section(broken_res, bool(broken_csv))
    counts["broken_labels"] = {"outcome": {"/".join(k): v for k, v in broken_res["outcome"].items()},
                               "by_grade": broken_res["by_grade"], "lost": broken_res["lost"],
                               "residue": broken_res["residue"]}

    rd = Path(to) if to else runs.new_run_dir(out_root, STAGE)
    (rd / "samples").mkdir(parents=True, exist_ok=True)
    (rd / "report.md").write_text("\n".join(out), encoding="utf-8", newline="\n")
    outputs = [rd / "report.md", write_json(rd / "counts.json", counts),
               write_jsonl(rd / "cross_pairs.jsonl", cross), write_jsonl(rd / "same_flagged.jsonl", flagged),
               write_jsonl(rd / "same_missed.jsonl", missed), write_jsonl(rd / "delegation_edges.jsonl", drows),
               write_jsonl(rd / "delegation_api_only.jsonl", dapi),
               write_jsonl(rd / "delegation_missed.jsonl", dmissed)]
    outputs += [write_jsonl(rd / "samples" / f"{k}.jsonl", v) for k, v in picked.items()]
    inputs = [Path(graph_dir) / n for n in ("edges.jsonl", "units.jsonl", "laws.jsonl", "law_edges.csv")]
    inputs += [Path(broken_csv)] if broken_csv else []
    manifest = Path(cache) / "manifest.json"
    inputs += [manifest] if manifest.exists() else []
    inputs += [Path(snapshot)] if snapshot else []
    runs.write_manifest(rd, STAGE, params={"graph": str(runfiles.real(graph_dir)), "cache": str(cache), "network": str(network or ""),
                                           "seed": seed, "broken_csv": str(broken_csv or ""), "snapshot": str(snapshot or "")},
                        outputs=outputs, inputs=[{"file": p.as_posix(), "sha256": runs.sha256(p)} for p in map(runfiles.real, inputs)])
    view.log(f"wrote {rd.name}: " + json.dumps(dict(status)))
    return rd
