# SPDX-License-Identifier: Apache-2.0
"""Q2.3: does the concept closure connect what the text connects, and keep apart what it does not?"""
from __future__ import annotations

import random
from collections import defaultdict
from pathlib import Path

from lawlean.graph import closure

from .q2data import art, jsonl
from .stagerun import write_jsonl, write_text

SYM_RELS = {"at", "subject", "cond", "act", "exempt", "alt", "declared_at", "def_uses", "isa", "same_as",
            "punishes", "trigger", "deems", "who"}   # nothing taken from the citations themselves
DEPTH, LIMIT, N, SEED = 4, 4000, 500, 20261212


def node_article(n: str) -> str:
    core = n.split(":", 1)[1] if n.startswith(("norm:", "sanction:", "deem:")) else n
    return art(core) if core.startswith("L") else ""


def reach(g, units: dict[str, list[str]], a: str) -> set[str]:
    """Articles met within DEPTH steps of the article's units, through symbols and norms only."""
    order = closure.bfs(g, units.get(a, [a]), DEPTH, SYM_RELS, True, LIMIT)
    return {node_article(n) for n, _, _ in order} - {""}


def pairs(out: Path, formalized: set[str]) -> dict[str, list[tuple[str, str]]]:
    """related: A cites B. unrelated: two articles of one law, different 편/장, no citation either way and no
    shared defined term."""
    cites: set[tuple[str, str]] = set()
    for e in jsonl(out / "edges.jsonl"):
        if e["kind"] == "ref" and e.get("dst") and not e.get("dst_missing"):
            a, b = art(e["src"]), art(e["dst"])
            if a and b and a != b:
                cites.add((a, b))
    path, law_arts = {}, defaultdict(list)
    for u in jsonl(out / "units.jsonl"):
        if u.get("kind") == "article" and u["uid"] in formalized:
            path[u["uid"]] = str(sorted((u.get("path") or {}).items())[:2])
            law_arts[u["law_uid"]].append(u["uid"])
    terms = defaultdict(set)
    for r in jsonl(out / "term_uses.jsonl"):
        terms[art(r["src"])].add(r["term_id"])
    rng = random.Random(SEED)
    pool = sorted((a, b) for a, b in cites if a in formalized and b in formalized)
    related = rng.sample(pool, min(N, len(pool)))
    laws = sorted(x for x, v in law_arts.items() if len({path[a] for a in v}) > 1)
    unrelated: set[tuple[str, str]] = set()
    for _ in range(N * 100):
        if len(unrelated) >= N or not laws:
            break
        a, b = rng.sample(law_arts[rng.choice(laws)], 2)
        if path[a] != path[b] and (a, b) not in cites and (b, a) not in cites and not terms[a] & terms[b]:
            unrelated.add((a, b))
    return {"related": related, "unrelated": sorted(unrelated)}


def run(sr, out: Path, run_dir: Path, formalized: set[str]) -> dict:
    sample = pairs(out, formalized)
    g = closure.build(out, run_dir, say=lambda *_: None)
    units: dict[str, list[str]] = defaultdict(list)
    for n in set(g.fwd) | set(g.back):
        if n[:1] == "L" and art(n) and ":" not in n:
            units[art(n)].append(n)
    for v in units.values():
        v.sort()
    hubs = {"isa", "same_as"}
    rows, counts = [], {}
    for variant, rels in (("with_hierarchy", SYM_RELS), ("strict", SYM_RELS - hubs)):
        for label, ps in sample.items():
            ok = 0
            for a, b in ps:
                order = closure.bfs(g, units.get(a, [a]), DEPTH, rels, True, LIMIT)
                connected = any(node_article(n) == b for n, _, _ in order)
                ok += connected == (label == "related")
                rows.append({"variant": variant, "label": label, "a": a, "b": b, "connected": connected})
            counts[f"{variant}_{label}_pairs"] = len(ps)
            counts[f"{variant}_{label}_agree"] = ok
    write_jsonl(sr.output("pairs.jsonl", "analysis"), rows)

    rng = random.Random(SEED + 1)
    strict = [r for r in rows if r["variant"] == "strict"]
    picked = []
    for label in ("related", "unrelated"):
        for conn in (True, False):
            cell = [r for r in strict if r["label"] == label and r["connected"] == conn]
            picked += rng.sample(cell, min(13 if label == "related" else 12, len(cell)))
    if len(picked) < 50:
        rest = [r for r in strict if r not in picked]
        picked += rng.sample(rest, min(50 - len(picked), len(rest)))
    rng.shuffle(picked)
    head: dict[str, str] = {}
    want = {r[k] for r in picked for k in ("a", "b")}
    for u in jsonl(out / "units.jsonl"):
        a = art(u["uid"])
        if a in want:
            head.setdefault(a, "")
            if u["uid"] == a:
                head[a] = u.get("label_ko", "") + f" ({u.get('title', '')}) "
            if len(head[a]) < 220:
                head[a] += (u.get("text") or "") + " "
    clean = lambda s: " ".join(s.split())[:220]  # noqa: E731
    write_text(sr.output("human_pairs_template.tsv", "analysis"),
               ["n\ta\tb\ta_text\tb_text\thuman_related(y/n)\tcomment"] +
               [f"{i}\t{r['a']}\t{r['b']}\t{clean(head.get(r['a'], ''))}\t{clean(head.get(r['b'], ''))}\t\t"
                for i, r in enumerate(picked, 1)])
    write_text(sr.output("template_key.tsv", "analysis"),
               ["n\theuristic\tclosure_connected"] +
               [f"{i}\t{r['label']}\t{int(r['connected'])}" for i, r in enumerate(picked, 1)])
    md = ["# Closure plausibility", "",
          f"Breadth-first closure, depth {DEPTH}, at most {LIMIT} nodes, only sym relations (no citation, term or "
          "containment edges). related = A cites B; unrelated = same law, different 편/장, no citation, no shared term. "
          "'strict' also drops isa/same_as.", "", "| variant | sample | pairs | agree |", "|---|---|---|---|"]
    md += [f"| {v} | {x} | {counts[f'{v}_{x}_pairs']} | {counts[f'{v}_{x}_agree']} |"
           for v in ("with_hierarchy", "strict") for x in ("related", "unrelated")]
    md += ["", "human_pairs_template.tsv: 50 pairs to label (the key with the heuristic label is a separate file)."]
    write_text(sr.output("closure_report.md", "analysis"), md)
    return {"counts": counts}
