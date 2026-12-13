# SPDX-License-Identifier: Apache-2.0
"""RE4: similar-provision finder over the PA6 boilerplate clusters.

The index is rebuilt from the graph run with the code of ``lawlean.survey.boilerplate`` (normalisation, shingles, seeded
MinHash, banding, union-find, majority form, fill-in slots); nothing of it is copied. With the seed and the graph run of
the adopted PA6 run the clusters are the same ones (ids ``C00001`` ...); ``reproduces_pa6`` in the counts says so when
the PA6 run is given.

A query is an article id (``L001234.A5``, or one unit of it) or pasted text. Each leaf text of the query is normalised like
a PA6 unit, its MinHash signature is compared with every form, and the nearest forms are returned with example units and
the cluster they belong to. A cluster is reported when the nearest form agrees with the query in at least ``JOIN`` of the
signature rows (the PA6 join threshold); below that the nearest forms are shown without a cluster. The cluster's majority
form is the form used by the most laws; the query's differences from it outside the fill-in slots are listed. Review
candidates, not corrections: a different wording may be right for its statute.
"""
from __future__ import annotations

import json
import re
from collections import defaultdict
from pathlib import Path

import numpy as np

from lawlean.corpus.ids import label_ko
from lawlean.survey import boilerplate as bp
from lawlean.survey import common as scommon

from . import graphio

RULE = "reader_similar/1"
DEFAULT_SEED = 20261213             # seed of the adopted PA6 run
RE_UID = re.compile(r"^L\d+(?:@\d+)?\.A\d+(?:_\d+)?(?:\.[PIS]\d+(?:_\d+)?)*$")
RE_SEG = re.compile(r"^([AIPS])(\d+)(?:_(\d+))?$")
KIND_OF = {"A": "article", "P": "paragraph", "I": "item", "S": "subitem"}
TOP = 5
EXAMPLES = 4


class Index:
    def __init__(self) -> None:
        self.forms: list[str] = []
        self.raw: list[str] = []
        self.members: list[list[str]] = []
        self.sigs = np.zeros((0, bp.PERMS), dtype=np.uint32)
        self.cluster_of: dict[int, str] = {}            # form -> cluster id (only for boilerplate clusters)
        self.clusters: dict[str, dict] = {}              # cluster id -> {forms, major, laws, majority_laws}
        self.form_ix: dict[str, int] = {}
        self.laws: dict[str, dict] = {}
        self.a, self.b = bp.hashes(DEFAULT_SEED)
        self._slots: dict[str, set] = {}

    def slots(self, cid: str) -> set:
        s = self._slots.get(cid)
        if s is None:
            c = self.clusters[cid]
            mt = self.forms[c["major"]].split(" ")
            s = self._slots[cid] = bp.slot_spans(mt, [self.forms[f].split(" ") for f in c["forms"] if f != c["major"]])
        return s


def build(graph: Path, seed: int, progress) -> Index:
    """The PA6 form table and clusters of a graph run (the loop of ``boilerplate.run`` without its outputs)."""
    ix = Index()
    ix.laws = scommon.load_laws(graph)
    ix.a, ix.b = bp.hashes(seed)
    n = 0
    for u in scommon.jsonl(graph / "units.jsonl"):
        n += 1
        if n % 50000 == 0:
            progress({"phase": "units", "done": n, "total": 1187468})
        t = u.get("text") or ""
        if u.get("deleted") or not t or scommon.law_of(u["uid"]) not in ix.laws or u.get("n_children"):
            continue
        norm = bp.normalize(t, numbers=False)
        if len(norm) < bp.MIN_CHARS:
            continue
        i = ix.form_ix.get(norm)
        if i is None:
            i = ix.form_ix[norm] = len(ix.forms)
            ix.forms.append(norm)
            ix.raw.append(t)
            ix.members.append([])
        ix.members[i].append(u["uid"])
    progress({"phase": "signatures", "done": 0, "total": len(ix.forms)})
    ix.sigs = np.zeros((len(ix.forms), bp.PERMS), dtype=np.uint32)
    for i, f in enumerate(ix.forms):
        ix.sigs[i] = bp.signature(bp.shingles(bp.RE_DIGIT.sub("0", f)), ix.a, ix.b)
        if i % 50000 == 0:
            progress({"phase": "signatures", "done": i, "total": len(ix.forms)})
    progress({"phase": "clustering", "done": 0, "total": len(ix.forms)})
    uf, _, _ = bp.cluster_forms(ix.sigs)
    groups: dict[int, list[int]] = defaultdict(list)
    for i in range(len(ix.forms)):
        groups[uf.find(i)].append(i)
    cid = 0
    for root in sorted(groups):
        fs = groups[root]
        by_law = {f: {scommon.law_of(u) for u in ix.members[f]} for f in fs}
        laws_all = set().union(*by_law.values())
        if len(laws_all) < bp.MIN_LAWS or len(fs) < 2:
            continue
        cid += 1
        major = max(fs, key=lambda f: (len(by_law[f]), len(ix.members[f]), -f))
        name = f"C{cid:05d}"
        ix.clusters[name] = {"forms": fs, "major": major, "n_laws": len(laws_all), "majority_laws": len(by_law[major]),
                             "n_units": sum(len(ix.members[f]) for f in fs)}
        for f in fs:
            ix.cluster_of[f] = name
    return ix


# ── cache ────────────────────────────────────────────────────────────────────────────────────────────────
def save_cache(ix: Index, d: Path, key: dict) -> None:
    d.mkdir(parents=True, exist_ok=True)
    np.save(d / "sigs.npy", ix.sigs)
    doc = {"key": key, "forms": ix.forms, "raw": ix.raw, "members": ix.members,
           "clusters": {k: v for k, v in ix.clusters.items()}}
    (d / "index.json").write_text(json.dumps(doc, ensure_ascii=False, separators=(",", ":")), encoding="utf-8", newline="\n")


def load_cache(d: Path, key: dict, graph: Path) -> Index | None:
    f = d / "index.json"
    if not f.exists() or not (d / "sigs.npy").exists():
        return None
    doc = json.loads(f.read_text(encoding="utf-8"))
    if doc["key"] != key:
        return None
    ix = Index()
    ix.laws = scommon.load_laws(graph)
    ix.a, ix.b = bp.hashes(key["seed"])
    ix.forms, ix.raw, ix.members = doc["forms"], doc["raw"], doc["members"]
    ix.sigs = np.load(d / "sigs.npy")
    ix.form_ix = {f: i for i, f in enumerate(ix.forms)}
    ix.clusters = doc["clusters"]
    for name, c in ix.clusters.items():
        for fm in c["forms"]:
            ix.cluster_of[fm] = name
    return ix


# ── queries ──────────────────────────────────────────────────────────────────────────────────────────────
def label_of(uid: str, laws: dict) -> str:
    """"개인정보 보호법 제2조제1항" from a unit uid."""
    head, *segs = uid.split(".")
    out = []
    for s in segs:
        m = RE_SEG.match(s)
        if m:
            out.append(label_ko(KIND_OF[m.group(1)], int(m.group(2)), int(m.group(3) or 0)))
    return " ".join([(laws.get(head) or {}).get("title", head)] + ["".join(out)])


def parsed_units(graph: Path, uid: str) -> list[dict]:
    """The leaf units (uid, text) of the article or unit ``uid``, from the parsed law of the graph run."""
    from lawlean.corpus.ids import make_uid
    law = uid.split(".")[0]
    f = graph / "parsed" / f"{law}.json"
    if not f.exists():
        raise SystemExit(f"unknown law in {uid}: {f.name} is not in the graph run")
    doc = json.loads(f.read_text(encoding="utf-8"))
    law_id = law[1:]
    out: list[dict] = []

    def walk(node: dict, parts: list) -> None:
        parts = parts + [(node["kind"], node["num"], node["branch"])]
        u = make_uid(law_id, parts)
        if node.get("children"):
            for c in node["children"]:
                walk(c, parts)
        elif not node.get("deleted") and (node.get("text") or "").strip() and (u == uid or u.startswith(uid + ".")):
            out.append({"uid": u, "text": node["text"]})
        return None

    for art in doc["articles"]:
        a_uid = make_uid(law_id, [("article", art["num"], art["branch"])])
        if uid == a_uid or uid.startswith(a_uid + "."):
            # a unit with children is skipped as a query itself: its leaves speak for it
            walk(art, [])
            if art.get("text") and not art.get("children") and not art.get("deleted") and not out:
                out.append({"uid": a_uid, "text": art["text"]})
            # a non-leaf unit's own text is not a PA6 form either
    if not out:
        raise SystemExit(f"{uid}: no live leaf text found (unknown or deleted)")
    return out


def reading(ix: Index, text: str) -> tuple[str, np.ndarray]:
    norm = bp.normalize(text, numbers=False)
    return norm, bp.signature(bp.shingles(bp.RE_DIGIT.sub("0", norm)), ix.a, ix.b)


def nearest(ix: Index, sig: np.ndarray, k: int = TOP) -> list[tuple[int, float]]:
    agree = (ix.sigs == sig[None, :]).mean(axis=1)
    order = np.lexsort((np.arange(len(agree)), -agree))[:k]           # similarity down, then form id up: deterministic
    return [(int(i), round(float(agree[i]), 3)) for i in order]


def unit_row(ix: Index, uid: str, text: str, exclude: set) -> dict:
    norm, sig = reading(ix, text)
    exact = ix.form_ix.get(norm)
    near = nearest(ix, sig)
    rows = []
    for f, sim in near:
        mem = [m for m in ix.members[f] if m not in exclude]
        rows.append({"similarity": sim, "exact": f == exact, "cluster": ix.cluster_of.get(f), "n_units": len(ix.members[f]),
                     "n_laws": len({scommon.law_of(m) for m in ix.members[f]}), "text": ix.raw[f][:400],
                     "examples": [{"uid": m, "label": label_of(m, ix.laws)} for m in mem[:EXAMPLES]]})
    top_f, top_sim = near[0]
    cid = ix.cluster_of.get(top_f) if top_sim >= bp.JOIN else None
    res = {"uid": uid, "text": text[:400], "normalised": norm[:300], "nearest": rows, "cluster": None}
    if cid:
        c = ix.clusters[cid]
        mt = ix.forms[c["major"]].split(" ")
        diff = bp.real_diff(mt, norm.split(" "), ix.slots(cid)) if c["major"] != exact else []
        res["cluster"] = {"id": cid, "n_forms": len(c["forms"]), "n_laws": c["n_laws"], "majority_laws": c["majority_laws"],
                          "majority_form": ix.raw[c["major"]][:400], "slots": len(ix.slots(cid)),
                          "is_majority_form": c["major"] == exact, "differs_from_majority": diff[:6],
                          "majority_examples": [{"uid": m, "label": label_of(m, ix.laws)} for m in ix.members[c["major"]][:EXAMPLES]]}
    res["status"] = ("cluster_member" if cid else "near_form_no_cluster" if top_sim >= bp.JOIN else "no_close_form")
    return res


def answer(ix: Index, q: dict, graph: Path) -> dict:
    """q: {"id": ..., "article": uid} or {"id": ..., "text": ...}."""
    if q.get("article"):
        units = parsed_units(graph, q["article"])
        excl = {u["uid"] for u in units}
        rows = [unit_row(ix, u["uid"], u["text"], excl) for u in units if len(bp.normalize(u["text"], numbers=False)) >= bp.MIN_CHARS]
        short = len(units) - len(rows)
        return {"id": q["id"], "query": q["article"], "kind": "article", "units": rows, "short_units_skipped": short,
                "label": label_of(q["article"], ix.laws)}
    return {"id": q["id"], "query": q["text"][:200], "kind": "text", "units": [unit_row(ix, "", q["text"], set())],
            "short_units_skipped": 0, "label": "pasted text"}


def report_md(results: list[dict]) -> str:
    out = ["# Similar provisions (review candidates)", "",
           "Nearest PA6 boilerplate forms of each query and the majority form of the cluster. A difference from the majority form "
           "is a review candidate: a statute may word a provision differently for good reason. Nothing here is legal advice.", ""]
    for r in results:
        out += [f"## {r['id']}: {r['label']}", ""]
        if not r["units"]:
            out += ["No unit of at least %d normalised characters; PA6 does not cover short units." % bp.MIN_CHARS, ""]
        for u in r["units"]:
            out += [f"- `{u['uid'] or 'text'}`: {u['text'][:160]}", f"  - status: {u['status']}"]
            c = u["cluster"]
            if c:
                out += [f"  - cluster {c['id']}: {c['n_laws']} laws, {c['n_forms']} forms, majority form used by {c['majority_laws']} laws "
                        f"({'this is the majority form' if c['is_majority_form'] else 'differs from it'})",
                        f"  - majority form: {c['majority_form'][:200]}"]
                for d in c["differs_from_majority"]:
                    out.append(f"  - difference outside the fill-in slots: {d}")
            for n in u["nearest"][:3]:
                ex = ", ".join(e["label"] for e in n["examples"][:3])
                out.append(f"  - near ({n['similarity']}): {ex or '(only the query itself)'}")
        out.append("")
    return "\n".join(out) + "\n"


def run(cfg: dict, path_of, params: dict, progress) -> dict:
    graph = cfg["graph"]
    key = {"graph": graphio.run_id_of(graph), "seed": cfg["seed"], "rule": RULE,
           "params": [bp.MIN_CHARS, bp.SHINGLE, bp.PERMS, bp.BANDS, bp.ROWS, bp.JOIN, bp.MIN_LAWS, bp.BUCKET_CAP]}
    ix = load_cache(cfg["cache"], key, graph) if cfg.get("cache") else None
    cached = ix is not None
    if ix is None:
        ix = build(graph, cfg["seed"], progress)
        if cfg.get("cache"):
            save_cache(ix, cfg["cache"], key)
    results = []
    for i, q in enumerate(cfg["queries"]):
        progress({"phase": "queries", "done": i, "total": len(cfg["queries"])})
        results.append(answer(ix, q, graph))
    judged = cfg.get("judgements")
    status: dict = defaultdict(int)
    for r in results:
        for u in r["units"]:
            status[u["status"]] += 1
    reproduces = None
    if cfg.get("pa6"):
        want = scommon.read_tsv(cfg["pa6"] / "clusters.tsv")
        reproduces = len(want) == len(ix.clusters) and all(
            w["cluster"] in ix.clusters and ix.raw[ix.clusters[w["cluster"]]["major"]][:0] == "" and
            bp.normalize(ix.raw[ix.clusters[w["cluster"]]["major"]], numbers=False)[:200] == w["majority_form"] for w in want[:200])
    path_of("similar.json").write_text(json.dumps({"rule": RULE, "seed": cfg["seed"], "results": results}, ensure_ascii=False, indent=1) + "\n",
                                       encoding="utf-8", newline="\n")
    path_of("similar.md").write_text(report_md(results), encoding="utf-8", newline="\n")
    outputs = ["similar.json", "similar.md"]
    counts = {"queries": len(results), "units_answered": sum(len(r["units"]) for r in results), "forms": len(ix.forms),
              "clusters": len(ix.clusters), "index_from_cache": cached, "reproduces_pa6": reproduces, **dict(status)}
    full = dict(counts)
    if judged:
        path_of("judgements.json").write_text(json.dumps(judged, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
        outputs.append("judgements.json")
        by: dict = defaultdict(lambda: defaultdict(int))
        for q in judged.get("queries", []):
            by[q.get("group", "query")][q["verdict"]] += 1
        full["precision"] = scommon.precision({g: dict(v) for g, v in by.items()}, judged)
    path_of("counts.json").write_text(json.dumps(full, ensure_ascii=False, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    outputs.append("counts.json")
    progress({"phase": "done", "done": 1, "total": 1})
    return {"counts": full, "run_counts": {"unit": "query", "total": len(results)}, "outputs": outputs}
