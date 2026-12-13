# SPDX-License-Identifier: Apache-2.0
"""Stage 3f: cycles at article / unit level / 조문·항 단위 순환 참조

The law-level graph has one giant strongly connected component (~2,290 laws), because *some* article of A
cites *some* article of B and vice versa. That says little about whether individual provisions are circular.
법령 단위 큰 순환은 "어느 조문이든 서로 인용"만 해도 생긴다. 실제 조문끼리 도는지 따로 본다.

Three graphs, each reduced to strongly connected components (SCC):
  unit     every ref edge as extracted (항·호·목 level)       src unit → dst unit
  article  the same edges collapsed to articles (조)          A15.P1 → B3.P2  ⇒  A15 → B3
  term     definitional dependency: an article uses a term defined in another article
           (this is what Lean must order: a definition must exist before it is used)
Self-loops (an article citing itself, e.g. 제1항 → 제2항 같은 조) are not cycles.

What it means for Lean / Lean 순서에 주는 의미
  - Norms only mention other provisions as `Uid` strings (excRefs, overrides), so ref cycles don't block compilation.
  - Term-graph cycles do: mutually defined vocabulary must go into one `mutual` block / one file.
  - So: if the term graph has only small SCCs, the vocabulary layer can be ordered per article and the
    law-level giant SCC workaround (vocab/norm split) is only needed for those few groups.

Output: OUT/analysis/unit_cycles.json, unit_cycles.md, article_cycles.csv
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from lawlean.platform import log  # noqa: E402
from lawlean.graph.order import scc  # noqa: E402


def art_of(uid: str) -> str:
    p = uid.split(".")
    return ".".join(p[:2]) if len(p) >= 2 else uid


def summarize(name: str, edges: dict[str, set], titles: dict[str, str]) -> tuple[dict, list[list[str]]]:
    nodes = set(edges) | {d for ds in edges.values() for d in ds}
    comps = [c for c in scc(sorted(nodes), edges) if len(c) > 1]
    comps.sort(key=len, reverse=True)
    sizes = [len(c) for c in comps]
    laws_in = [len({x.split(".")[0] for x in c}) for c in comps]
    hist = Counter("2" if s == 2 else "3-5" if s <= 5 else "6-20" if s <= 20 else "21-100" if s <= 100 else ">100" for s in sizes)
    st = {"graph": name, "nodes": len(nodes), "edges": sum(len(v) for v in edges.values()),
          "cyclic_components": len(comps), "nodes_in_cycles": sum(sizes),
          "share_of_nodes_in_cycles": round(sum(sizes) / max(1, len(nodes)), 4),
          "largest": sizes[0] if sizes else 0, "largest_spans_laws": laws_in[0] if laws_in else 0,
          "cross_law_components": sum(1 for n in laws_in if n > 1), "size_histogram": dict(hist),
          "top": [{"size": len(c), "laws": sorted({titles.get(x.split('.')[0], x.split('.')[0]) for x in c})[:6],
                   "members": sorted(c)[:12]} for c in comps[:15]]}
    return st, comps


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out", required=True, type=Path)
    log.add_args(ap)
    args = ap.parse_args()
    log.setup(args)
    out = args.out
    titles = {l["uid"]: l["title"] for l in map(json.loads, (out / "laws.jsonl").open(encoding="utf-8"))}

    unit: dict[str, set] = defaultdict(set)
    art: dict[str, set] = defaultdict(set)
    for line in log.lines(out / "edges.jsonl", "참조"):
        e = json.loads(line)
        d = e.get("dst")
        if e["kind"] != "ref" or not d or "@" in d:
            continue
        s = e["src"]
        if s != d:
            unit[s].add(d)
        a, b = art_of(s), art_of(d)
        if a != b and "." in b:
            art[a].add(b)

    defined_at: dict[str, str] = {}
    for line in log.lines(out / "terms.jsonl", "정의어"):
        t = json.loads(line)
        defined_at[t["id"]] = art_of(t.get("defined_in") or t.get("article") or "")
    term: dict[str, set] = defaultdict(set)
    for line in log.lines(out / "term_uses.jsonl", "정의어 사용"):
        u = json.loads(line)
        a, b = art_of(u["src"]), defined_at.get(u["term_id"])
        if b and a != b:
            term[a].add(b)

    res = {}
    rows = []
    for name, g in (("unit", unit), ("article", art), ("term", term)):
        log.say(1, f"SCC: {name}")
        st, comps = summarize(name, g, titles)
        res[name] = st
        if name in ("article", "term"):
            for i, c in enumerate(comps):
                rows.append({"graph": name, "component": i, "size": len(c),
                             "laws": len({x.split('.')[0] for x in c}), "members": " ".join(sorted(c)[:200])})
    lo = json.loads((out / "law_order.json").read_text(encoding="utf-8"))
    law_cycles = [c for c in lo.get("cycles", []) if len(c) > 1]
    res["law"] = {"cyclic_components": len(law_cycles), "largest": max(map(len, law_cycles), default=0)}

    od = out / "analysis"
    od.mkdir(exist_ok=True)
    (od / "unit_cycles.json").write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
    with (od / "article_cycles.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=["graph", "component", "size", "laws", "members"])
        w.writeheader(); w.writerows(rows)
    md = ["# Cycles by granularity / 단위별 순환 참조", "",
          "| graph | nodes | cyclic SCCs | nodes in cycles | largest | largest spans laws | cross-law SCCs |", "|---|---|---|---|---|---|---|",
          f"| law (법령) | - | {res['law']['cyclic_components']} | - | {res['law']['largest']} | - | - |"]
    for k in ("article", "unit", "term"):
        s = res[k]
        md.append(f"| {k} | {s['nodes']:,} | {s['cyclic_components']:,} | {s['nodes_in_cycles']:,} ({s['share_of_nodes_in_cycles']:.1%}) | "
                  f"{s['largest']:,} | {s['largest_spans_laws']} | {s['cross_law_components']:,} |")
    for k in ("article", "term"):
        md += ["", f"## {k}: size histogram / 크기 분포", "", json.dumps(res[k]["size_histogram"], ensure_ascii=False), "",
               f"## {k}: largest components / 가장 큰 순환", ""]
        md += [f"- {t['size']} nodes — {', '.join(t['laws'])}: {' '.join(t['members'][:8])}" for t in res[k]["top"][:10]]
    (od / "unit_cycles.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(json.dumps({k: {x: v[x] for x in ("cyclic_components", "largest")} for k, v in res.items()}, ensure_ascii=False), file=sys.stderr)


if __name__ == "__main__":
    main()
