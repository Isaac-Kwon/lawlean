#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Concept closure: every concept linked to one item (term, article, actor, act), transitively.

Builds a typed graph from the reference graph (--out: 02 output), the base vocabulary (vocab/) and a sym run
(--run: 13 output) and walks it breadth-first. Relations and node kinds: lawlean/graph/closure.py.

  python3 scripts/18_closure.py 개인정보처리자 --run out/sym_run/haiku_laws --out out
  python3 scripts/18_closure.py L011357.A15 --out out --depth 2
  python3 scripts/18_closure.py term:L011357#개인정보 --out out --run out/sym_run/haiku_laws --rels defines,uses_term,subject,cond,act,punishes
  python3 scripts/18_closure.py 공무원 --run … --format dot > closure.dot      # Graphviz
  python3 scripts/18_closure.py 공무원 --run … --format lean > Closure.lean    # Lean cross-check (Lawlean.Check.closure)
  python3 scripts/18_closure.py --interactive --out out --run …                # build once, ask many

The start may be a node id (L011357.A15.P1, term:…, sym:GROUP:NAME, base:NAME, norm:…, sanction:…) or a bare
name, which matches every term, sym symbol and base concept of that name (--group L011357 narrows it).

[한국어]
개념 연쇄: 한 항목(용어·조문·행위자·행위)에서 정의·참조·위임·상위어·규범·벌칙 관계를 따라 이어지는 개념을 모두 모은다.
  --depth N      몇 단계까지 (기본 3)        --rels a,b    이 관계만 따라감
  --forward      정방향만 (기본: 양방향)       --format md|json|dot|lean
  법령 전체(L011357)는 허브라서 펼치지 않는다 (--through-laws 로 펼침).
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from lawlean.graph import closure  # noqa: E402
from lawlean.lean.checklean import s as lean_str  # noqa: E402


def say(*a):
    print(*a, file=sys.stderr, flush=True)


def kind(x: str) -> str:
    if ":" in x and not x.startswith("L"):
        return x.split(":", 1)[0]
    return "law" if closure.is_law(x) else "unit"


def render(g, order, fmt: str, query: str) -> str:
    if fmt == "json":
        return json.dumps([{"node": n, "kind": kind(n), "depth": d, "via": v and {"from": v[0], "rel": v[1], "dir": v[2]},
                            "label": g.label(n)} for n, d, v in order], ensure_ascii=False, indent=1)
    if fmt == "dot":
        L = ["digraph closure {", "  rankdir=LR; node [shape=box, fontname=\"Pretendard\"];"]
        for n, d, v in order:
            L.append(f'  "{n}" [label="{n}\\n{g.label(n)[:40]}"];')
            if v:
                a, b = (v[0], n) if v[2] == "→" else (n, v[0])
                L.append(f'  "{a}" -> "{b}" [label="{v[1]}"];')
        return "\n".join(L + ["}"])
    if fmt == "lean":
        edges = []
        for n, d, v in order:
            if v:
                a, b = (v[0], n) if v[2] == "→" else (n, v[0])
                edges.append(f"({lean_str(a)}, {lean_str(v[1])}, {lean_str(b)})")
        start = order[0][0] if order else ""
        return "\n".join(["import Lawlean.Check", "open Lawlean.Check", "",
                          f"/-! scripts/18_closure.py {query} — the BFS tree as edges; Lean recomputes the closure -/",
                          "def edges : List Edge := [\n  " + ",\n  ".join(edges) + "]", "",
                          f"#eval (closure edges {lean_str(start)}).length  -- {len(order)} in Python", ""])
    by_kind = Counter(kind(n) for n, _, _ in order)
    L = [f"# Closure of `{query}`", "", f"{len(order)} nodes: " + ", ".join(f"{k} {v}" for k, v in by_kind.most_common()), ""]
    kids = defaultdict(list)
    for n, d, v in order:
        kids[v[0] if v else None].append((n, v))

    def walk(x, v, ind):
        lab = g.label(x)
        rel = f"{v[2]} {v[1]} " if v else ""
        L.append(f"{'  ' * ind}- {rel}`{x}`" + (f" — {lab}" if lab else ""))
        for y, w in kids.get(x, []):
            walk(y, w, ind + 1)
    for n, v in kids[None]:
        walk(n, v, 0)
    return "\n".join(L) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query", nargs="*", help="node id or name (several = one closure from all of them)")
    ap.add_argument("--out", type=Path, help="pipeline output (02 graph)")
    ap.add_argument("--run", type=Path, help="sym run (out/sym_run/<name>, answers.jsonl or a sym doc)")
    ap.add_argument("--group", help="only names in this law group")
    ap.add_argument("--depth", type=int, default=3)
    ap.add_argument("--rels", help="comma-separated relations to follow (default: all)")
    ap.add_argument("--forward", action="store_true", help="follow edges forward only")
    ap.add_argument("--through-laws", action="store_true", help="expand whole-law nodes too")
    ap.add_argument("--limit", type=int, default=5000)
    ap.add_argument("--format", choices=["md", "json", "dot", "lean"], default="md")
    ap.add_argument("--interactive", action="store_true", help="read queries from stdin")
    a = ap.parse_args()
    if not (a.out or a.run):
        ap.error("--out and/or --run")
    g = closure.build(a.out, a.run, say=say)
    say(f"  graph: {len(set(g.fwd) | set(g.back)):,} nodes")
    rels = set(a.rels.split(",")) if a.rels else None

    def one(qs):
        starts = []
        for q in qs:
            hit = closure.resolve(g, q, a.group)
            if not hit:
                say(f"  not found: {q}")
            starts += hit
        if not starts:
            return
        order = closure.bfs(g, starts, a.depth, rels, not a.forward, a.limit, a.through_laws)
        print(render(g, order, a.format, " ".join(qs)))
    if a.interactive:
        say("query (empty line ends):")
        for ln in sys.stdin:
            if not ln.strip():
                break
            one(ln.split())
    else:
        if not a.query:
            ap.error("query")
        one(a.query)


if __name__ == "__main__":
    main()
