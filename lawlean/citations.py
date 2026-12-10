"""Law citation ranking (in-citations) and the giant strongly connected component of the law graph.

Input: out/law_edges.csv, out/law_nodes.csv (from 02_build_graph.py). Only `ref` edges count as citations;
self-references are dropped. `subordinate_of` (시행령 → 법률) is added to the SCC only with --with-subordinate.
No external dependencies; charts are standalone SVG (not loaded into the interactive viewer).

  Called by `scripts/07_visualize.py laws` (writes next to the HTML, or out/citations/):
  ranking.csv          every law: rank, id, title, kind, citing_laws (distinct laws citing it), ref_weight
                       (sum of reference counts), cites (out-degree), in_scc
  top2000.md           top 2000 by citing_laws, as a table
  rank.svg             all laws sorted high → low by citing_laws (rank plot, log y)
  hist.svg             how many laws have 0, 1, 2–3, 4–7 … citing laws (log2 bins)
  scc.md               size of each non-trivial SCC; for the largest: members by kind, top hubs inside it,
                       and a greedy "what holds it together" run (remove the strongest hub, re-measure, 30 steps)
  scc_members.csv      members of the largest SCC with in/out degree inside it
  scc_edges.csv        edges inside the largest SCC
피인용 순위(히스토그램·전체 순위·상위 2000)와 거대 순환(SCC) 요약.
"""
from __future__ import annotations

import csv
import math
from collections import Counter, defaultdict
from pathlib import Path

from lawlean import log
from lawlean.graph import scc



def svg_bars(vals: list[float], path: Path, title: str, xlab: str, ylab: str, logy: bool, labels: list[str] | None = None):
    W, H, L, R, T, B = 1100, 420, 70, 20, 40, 60
    pw, ph = W - L - R, H - T - B
    n = len(vals)
    vmax = max(vals) if vals else 1
    f = (lambda v: math.log10(v + 1) / math.log10(vmax + 1)) if logy else (lambda v: v / vmax if vmax else 0)
    bw = pw / max(1, n)
    gap = 2 if bw > 6 else 0
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" font-family="sans-serif" font-size="12">',
           f'<rect width="{W}" height="{H}" fill="#fff"/>',
           f'<text x="{L}" y="24" font-size="15" fill="#222">{title}</text>']
    ticks = [0] + [10 ** k for k in range(0, int(math.log10(vmax)) + 1)] if logy else \
        [round(vmax * k / 4) for k in range(5)]
    for t in sorted(set(ticks)):
        y = T + ph - f(t) * ph
        out.append(f'<line x1="{L}" x2="{W - R}" y1="{y:.1f}" y2="{y:.1f}" stroke="#e5e5e5"/>'
                   f'<text x="{L - 6}" y="{y + 4:.1f}" text-anchor="end" fill="#555">{t}</text>')
    for i, v in enumerate(vals):
        h = f(v) * ph
        if h <= 0:
            continue
        x = L + i * bw
        out.append(f'<rect x="{x + gap / 2:.2f}" y="{T + ph - h:.2f}" width="{max(bw - gap, 0.6):.2f}" height="{h:.2f}" '
                   f'fill="#3b6fb6"><title>{labels[i] + ": " if labels else ""}{v:g}</title></rect>')
    if labels and n <= 40:
        for i, lab in enumerate(labels):
            out.append(f'<text x="{L + (i + .5) * bw:.1f}" y="{T + ph + 16}" text-anchor="middle" fill="#555">{lab}</text>')
    out.append(f'<line x1="{L}" x2="{W - R}" y1="{T + ph}" y2="{T + ph}" stroke="#888"/>')
    out.append(f'<text x="{L + pw / 2}" y="{H - 12}" text-anchor="middle" fill="#333">{xlab}</text>')
    out.append(f'<text x="16" y="{T + ph / 2}" transform="rotate(-90 16 {T + ph / 2})" text-anchor="middle" fill="#333">{ylab}</text>')
    out.append("</svg>")
    path.write_text("\n".join(out), encoding="utf-8")


def report(out: Path, od: Path, top: int = 2000, with_subordinate: bool = False, peel: int = 30) -> dict:
    od.mkdir(parents=True, exist_ok=True)
    od.mkdir(parents=True, exist_ok=True)

    nodes = {}
    with (out / "law_nodes.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            nodes[r["id"]] = r
    citing: dict[str, set] = defaultdict(set)
    weight: Counter = Counter()
    outdeg: dict[str, set] = defaultdict(set)
    g: dict[str, set] = defaultdict(set)
    with (out / "law_edges.csv").open(encoding="utf-8") as fh:
        for r in csv.DictReader(fh):
            s, t = r["source"], r["target"]
            if s == t:
                continue
            if r["type"] == "ref":
                citing[t].add(s)
                weight[t] += int(r.get("weight") or 1)
                outdeg[s].add(t)
                g[s].add(t)
            elif with_subordinate and r["type"] == "subordinate_of":
                g[s].add(t)
            nodes.setdefault(s, {"id": s, "label": s, "kind": ""})
            nodes.setdefault(t, {"id": t, "label": t, "kind": ""})

    comps = [c for c in scc(sorted(nodes), g) if len(c) > 1]
    comps.sort(key=len, reverse=True)
    giant = set(comps[0]) if comps else set()

    ranked = sorted(nodes, key=lambda x: (-len(citing[x]), -weight[x], x))
    with (od / "ranking.csv").open("w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["rank", "id", "title", "kind", "citing_laws", "ref_weight", "cites", "in_scc"])
        for i, x in enumerate(ranked, 1):
            n = nodes[x]
            w.writerow([i, x, n.get("label", ""), n.get("kind", ""), len(citing[x]), weight[x], len(outdeg[x]),
                        int(x in giant)])
    md = [f"# 피인용 상위 {top} (인용한 법령 수 기준, 전체 {len(ranked)}개는 ranking.csv)", "",
          "| 순위 | 법령 | 종류 | 인용한 법령 수 | 인용 횟수 | 거대 SCC |", "|---|---|---|---|---|---|"]
    for i, x in enumerate(ranked[: top], 1):
        n = nodes[x]
        md.append(f"| {i} | {n.get('label', x)} | {n.get('kind', '')} | {len(citing[x])} | {weight[x]} | "
                  f"{'●' if x in giant else ''} |")
    (od / "top2000.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    vals = [len(citing[x]) for x in ranked]
    svg_bars(vals, od / "rank.svg", f"법령별 피인용 수 (많은 순, {len(vals)}개 법령)", "순위", "인용한 법령 수 (log)", True)
    bins = Counter(0 if v == 0 else int(math.log2(v)) + 1 for v in vals)
    keys = list(range(0, max(bins) + 1))
    labs = ["0" if k == 0 else (f"{2 ** (k - 1)}" if k == 1 else f"{2 ** (k - 1)}–{2 ** k - 1}") for k in keys]
    svg_bars([bins[k] for k in keys], od / "hist.svg", "피인용 수 분포", "인용한 법령 수 (구간)", "법령 수 (log)", True, labs)

    # ---- giant SCC ----
    sm = [f"# 법령 인용 그래프의 강연결요소 (간선: ref{' + subordinate_of' if with_subordinate else ''})", "",
          f"- 법령 {len(nodes)}개, 2개 이상 SCC {len(comps)}개, 크기: " + ", ".join(str(len(c)) for c in comps[:20])
          + (" …" if len(comps) > 20 else "")]
    if giant:
        ein = Counter()
        eout = Counter()
        intra = []
        for s in giant:
            for t in g[s]:
                if t in giant:
                    ein[t] += 1
                    eout[s] += 1
                    intra.append((s, t))
        kinds = Counter(nodes[x].get("kind", "") for x in giant)
        sm += [f"- **가장 큰 SCC: {len(giant)}개 법령** ({len(giant) / len(nodes):.1%}), 내부 간선 {len(intra)}개",
               "- 종류: " + ", ".join(f"{k or '?'} {v}" for k, v in kinds.most_common()), "",
               "## SCC 안의 허브 (내부 피인용 × 내부 인용이 큰 순)", "",
               "| 법령 | 종류 | SCC 안에서 인용받음 | SCC 안을 인용 | 전체 피인용 |", "|---|---|---|---|---|"]
        for x in sorted(giant, key=lambda x: -(ein[x] * eout[x]))[:40]:
            sm.append(f"| {nodes[x].get('label', x)} | {nodes[x].get('kind', '')} | {ein[x]} | {eout[x]} | {len(citing[x])} |")
        # greedy peel: which hubs hold the cycle together
        sm += ["", f"## 무엇이 순환을 만드는가: 허브를 하나씩 빼며 최대 SCC 크기 재기 ({peel}회)", "",
               "| 단계 | 뺀 법령 | 남은 최대 SCC |", "|---|---|---|"]
        sub = {s: {t for t in g[s] if t in giant} for s in giant}
        alive = set(giant)
        for step in range(1, peel + 1):
            ci, co = Counter(), Counter()
            for s in alive:
                for t in sub[s]:
                    if t in alive:
                        ci[t] += 1
                        co[s] += 1
            hub = max(alive, key=lambda x: ci[x] * co[x])
            alive.discard(hub)
            cs = scc(sorted(alive), {s: sub[s] & alive for s in alive})
            big = max((len(c) for c in cs), default=0)
            sm.append(f"| {step} | {nodes[hub].get('label', hub)} | {big} |")
            alive = set(max(cs, key=len)) if cs else set()
            if big <= 1:
                break
        with (od / "scc_members.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["id", "title", "kind", "in_scc_in", "in_scc_out", "citing_laws"])
            for x in sorted(giant, key=lambda x: (-ein[x], x)):
                w.writerow([x, nodes[x].get("label", ""), nodes[x].get("kind", ""), ein[x], eout[x], len(citing[x])])
        with (od / "scc_edges.csv").open("w", encoding="utf-8", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["source", "source_title", "target", "target_title"])
            for s, t in sorted(intra):
                w.writerow([s, nodes[s].get("label", ""), t, nodes[t].get("label", "")])
    (od / "scc.md").write_text("\n".join(sm) + "\n", encoding="utf-8")
    log.say(1, f"→ {od}/ (ranking.csv, top2000.md, rank.svg, hist.svg, scc.md); 최대 SCC {len(giant)}")
    return {"n_laws": len(nodes), "giant": len(giant), "comps": [len(c) for c in comps[:20]],
            "top": [(nodes[x].get("label", x), len(citing[x])) for x in ranked[:20]], "dir": od}

