#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Stage 7: visualization as standalone HTML files.
  ego        network around one article or law (refs, delegation, lower rules, ordinances, precedents)
  laws       law-level citation network (top N most cited)
  dashboard  summary charts of the analyses (03 / 03b / 03c outputs)
Networks load vis-network from a CDN; --vis-js <file> inlines a local copy for offline use.
Colour and shape both encode the corpus; line style encodes the relation.

DEPRECATED (PV4, MP3): the viewer replaces this script. `ego` is the viewer's network page (#/ego/<uid>, reachable
from every law and article page; radial or force layout drawn in-house, reading-burden circle from the PA1 table);
`laws` is the viewer's law map (#/map) with the ranking in pa/network/top_laws.tsv. The script stays until the
parity list in app/web/docs/ego-parity.md is closed, then it will be removed. `dashboard` is not replaced yet.

[한국어] 지원 중단 예정: 뷰어의 법령 지도(#/map)와 관계망(#/ego/<uid>)이 `laws`와 `ego`를 대체한다.

[한국어]
7단계: 시각화 — 단독 실행 HTML 파일을 만든다 (브라우저로 열기).

  ego       조문·법령 하나를 중심으로 참조/위임/하위법령/행정규칙/자치법규/판례 관계망
  laws      법령 단위 참조망 (가장 많이 인용되는 법령 상위 N 개)
  dashboard 분석 결과 요약 차트 (03 / 03b / 03c 산출물)

예)
  python scripts/07_visualize.py ego --out out --unit L011357.A15 --depth 1  > viz_pipa15.html
  python scripts/07_visualize.py ego --out out --unit L011357 --depth 1 --html viz/pipa.html
  python scripts/07_visualize.py laws --out out --top 150 --html viz/laws.html
             (also writes viz/laws_citations/: top2000.md, ranking.csv, hist.svg, rank.svg, scc.md, scc_*.csv, cycles.md, cycles.csv,
              scc_list.csv, law_girth.csv, scc_hist.svg, cycle_len_hist.svg, girth_hist.svg)
  python scripts/07_visualize.py dashboard --out out --html viz/dashboard.html

관계망은 vis-network (unpkg CDN) 을 쓰므로 인터넷 연결된 브라우저에서 연다.
색 = 코퍼스(법령·행정규칙·자치법규·판례), 모양 = 코퍼스(색만으로 구분하지 않도록), 선 = 관계 종류.
"""
from __future__ import annotations

import argparse
import html
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# 기본 팔레트 (dataviz 참조 팔레트, 범주 1~4 순서 고정)
CORPUS_STYLE = {
    "law":       {"label": "법령",     "light": "#257de0", "dark": "#338ced", "shape": "dot"},
    "admrule":   {"label": "행정규칙", "light": "#f47230", "dark": "#e76624", "shape": "box"},
    "ordinance": {"label": "자치법규", "light": "#00b894", "dark": "#00a888", "shape": "diamond"},
    "precedent": {"label": "판례",     "light": "#f2a600", "dark": "#d28e05", "shape": "triangle"},
}
EDGE_STYLE = {"ref": {"label": "참조", "dashes": False}, "delegation": {"label": "위임", "dashes": [6, 4]},
              "mutatis": {"label": "준용", "dashes": [2, 4]}, "case": {"label": "참조판례", "dashes": [1, 3]},
              "subordinate_of": {"label": "하위법령", "dashes": [10, 4]}}

BASE_CSS = """
.viz-root{color-scheme:light;--surface-1:#ffffff;--surface-2:#f5f5f5;--text-primary:#191919;--text-secondary:#666666;
--grid:#e6e6e6;--series-1:#257de0;font:14px/1.5 system-ui,-apple-system,'Apple SD Gothic Neo','Noto Sans KR',sans-serif;
background:var(--surface-1);color:var(--text-primary);margin:0;padding:16px 20px}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .viz-root{color-scheme:dark;--surface-1:#191919;
--surface-2:#242424;--text-primary:#efefef;--text-secondary:#9c9c9c;--grid:#333333;--series-1:#338ced}}
:root[data-theme="dark"] .viz-root{color-scheme:dark;--surface-1:#191919;--surface-2:#242424;--text-primary:#efefef;
--text-secondary:#9c9c9c;--grid:#333333;--series-1:#338ced}
h1{font-size:18px;margin:0 0 4px} h2{font-size:15px;margin:24px 0 8px} .sub{color:var(--text-secondary);margin:0 0 12px}
.legend{display:flex;gap:16px;flex-wrap:wrap;color:var(--text-secondary);font-size:13px;margin:8px 0}
.legend span{display:inline-flex;align-items:center;gap:6px} .sw{width:12px;height:12px;display:inline-block}
#net{height:78vh;border:1px solid var(--grid);border-radius:8px;background:var(--surface-1)}
#detail{position:fixed;right:24px;top:80px;width:360px;max-height:70vh;overflow:auto;background:var(--surface-2);
border-radius:8px;padding:12px;font-size:13px;display:none;box-shadow:0 2px 12px rgba(0,0,0,.2)}
table{border-collapse:collapse;font-size:13px} td,th{padding:3px 8px;border-bottom:1px solid var(--grid);text-align:left}
td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.tip{position:fixed;pointer-events:none;background:var(--surface-2);color:var(--text-primary);padding:6px 8px;
border-radius:6px;font-size:12px;box-shadow:0 2px 8px rgba(0,0,0,.25);display:none;max-width:420px}
details{margin:6px 0 0} summary{cursor:pointer;color:var(--text-secondary);font-size:13px}
"""


def jl(p: Path):
    if p.exists():
        with p.open(encoding="utf-8") as fh:
            for line in fh:
                yield json.loads(line)


def corpus_of(uid: str) -> str:
    return {"R": "admrule", "O": "ordinance", "J": "precedent"}.get(uid[:1], "law")


def page(title: str, body: str, extra_head: str = "") -> str:
    return (f"<!DOCTYPE html><html lang='ko'><head><meta charset='utf-8'><title>{html.escape(title)}</title>"
            f"<meta name='viewport' content='width=device-width,initial-scale=1'><style>{BASE_CSS}</style>{extra_head}</head>"
            f"<body class='viz-root'>{body}</body></html>")


def legend_html(corpora: set[str], edges: set[str]) -> str:
    items = [f"<span><svg width='14' height='14'><rect class='sw' width='12' height='12' x='1' y='1' rx='{6 if CORPUS_STYLE[c]['shape']=='dot' else 1}' "
             f"style='fill:{CORPUS_STYLE[c]['light']}'/></svg>{CORPUS_STYLE[c]['label']} ({CORPUS_STYLE[c]['shape']})</span>"
             for c in CORPUS_STYLE if c in corpora]
    items += [f"<span>{'—' if not EDGE_STYLE[k]['dashes'] else '- -'} {EDGE_STYLE[k]['label']}</span>" for k in EDGE_STYLE if k in edges]
    return "<div class='legend'>" + "".join(items) + "</div>"


NET_JS = """
<script src="https://unpkg.com/vis-network@9.1.9/standalone/umd/vis-network.min.js"></script>
<script>
const DATA = __DATA__;
const dark = matchMedia('(prefers-color-scheme: dark)').matches && document.documentElement.dataset.theme !== 'light'
             || document.documentElement.dataset.theme === 'dark';
const ink = dark ? '#efefef' : '#191919', ink2 = dark ? '#9c9c9c' : '#666666', surf = dark ? '#191919' : '#ffffff';
const nodes = new vis.DataSet(DATA.nodes.map(n => ({id:n.id, label:n.label, shape:n.shape, size:n.size,
  color:{background: dark? n.dark : n.light, border: surf, highlight:{background: dark? n.dark : n.light, border: ink}},
  borderWidth:2, font:{color: ink, size: n.center? 16:12, strokeWidth:3, strokeColor: surf}, title:n.tip})));
const edges = new vis.DataSet(DATA.edges.map(e => ({from:e.from, to:e.to, arrows:'to', dashes:e.dashes, width:Math.min(1+Math.log2(e.w),4),
  color:{color: ink2, opacity:0.55}, title:e.tip})));
const net = new vis.Network(document.getElementById('net'), {nodes, edges},
  {physics:{solver:'forceAtlas2Based', stabilization:{iterations:300}}, interaction:{hover:true, tooltipDelay:80}});
net.on('click', p => { const d = document.getElementById('detail');
  if (!p.nodes.length) { d.style.display='none'; return; }
  const n = DATA.nodes.find(x => x.id === p.nodes[0]); d.style.display='block';
  d.innerHTML = '<b>'+n.id+'</b><br>'+n.full; });
</script>
"""


def ego(args) -> str:
    out = args.out
    center = args.unit
    laws = {l["uid"]: l for l in jl(out / "laws.jsonl")}
    docs = dict(laws)
    for c in ("admrule", "ordinance", "precedent"):
        for d in jl(out / f"docs_{c}.jsonl"):
            docs[d["uid"]] = d
    # 조문 단위로 묶어 보여 준다 (항·호는 조로 접음)
    level = 2 if "." in center else 1

    def key(uid: str) -> str:
        parts = uid.split(".")
        if parts[0].startswith("J"):
            return parts[0]
        return ".".join(parts[:level]) if level == 2 else parts[0]

    inside = lambda uid: uid == center or uid.startswith(center + ".")  # noqa: E731
    files = ["edges.jsonl"] + [f"edges_{c}.jsonl" for c in ("admrule", "ordinance", "precedent")]
    frontier = {center}
    agg: Counter = Counter()
    for depth in range(args.depth):
        nxt = set()
        for f in files:
            for e in jl(out / f):
                s, d = e["src"], e.get("dst") or e.get("dst_law")
                if not d:
                    continue
                d = d.split("@")[0] + ("." + ".".join(d.split(".")[1:]) if "@" in d.split(".")[0] and "." in d else "") if "@" in d else d
                ks, kd = key(s), key(d)
                if ks == kd:
                    continue
                hit_s = any(inside(s) or ks == fr or s.startswith(fr + ".") for fr in frontier)
                hit_d = any(inside(d) or kd == fr or d.startswith(fr + ".") for fr in frontier)
                if hit_s or hit_d:
                    agg[(ks, kd, e["kind"])] += 1
                    nxt.update([ks, kd])
        frontier = nxt
        if len(agg) > args.max_edges:
            break
    # 상위 max_edges 간선만
    top = agg.most_common(args.max_edges)
    nodes: dict[str, dict] = {}
    deg = Counter()
    for (s, d, k), w in top:
        deg[s] += w
        deg[d] += w
    for uid in deg:
        doc = docs.get(uid.split(".")[0], {})
        c = corpus_of(uid)
        st = CORPUS_STYLE[c]
        if c == "precedent":
            label = f"{doc.get('case_no', uid)}"
            full = f"{doc.get('court','')} {doc.get('decided','')} {doc.get('case_no','')}<br>{html.escape(doc.get('title',''))}"
        else:
            art = uid.split(".")[1] if "." in uid else ""
            label = (doc.get("title", uid)[:18] + (" " + art if art else ""))
            full = html.escape(doc.get("title", "")) + (f" {art}" if art else "") + f"<br>{doc.get('kind','')} {doc.get('issuer','') or ''}"
        nodes[uid] = {"id": uid, "label": label, "shape": st["shape"], "light": st["light"], "dark": st["dark"],
                      "size": 10 + min(30, deg[uid] ** 0.5 * 2), "tip": f"{label} — 연결 {deg[uid]}", "full": full,
                      "center": uid == key(center)}
    edges = [{"from": s, "to": d, "w": w, "dashes": EDGE_STYLE.get(k, EDGE_STYLE["ref"])["dashes"],
              "tip": f"{EDGE_STYLE.get(k, {'label': k})['label']} ×{w}"} for (s, d, k), w in top]
    data = json.dumps({"nodes": list(nodes.values()), "edges": edges}, ensure_ascii=False)
    title = docs.get(center.split(".")[0], {}).get("title", center)
    rows = "".join(f"<tr><td>{s}</td><td>{EDGE_STYLE.get(k, {'label': k})['label']}</td><td>{d}</td><td class='num'>{w}</td></tr>"
                   for (s, d, k), w in top[:300])
    body = (f"<h1>{html.escape(title)} {center} 관계망</h1><p class='sub'>깊이 {args.depth}, 간선 {len(edges)}개 (조 단위로 접음). "
            f"노드를 누르면 상세.</p>{legend_html({corpus_of(u) for u in nodes}, {k for (_, _, k) in agg})}"
            f"<div id='net'></div><div id='detail'></div>"
            f"<details><summary>표로 보기 (상위 300)</summary><table><tr><th>출발</th><th>관계</th><th>도착</th><th class='num'>수</th></tr>{rows}</table></details>"
            + NET_JS.replace("__DATA__", data))
    return page(f"{title} 관계망", body)


def laws_graph(args) -> str:
    out = args.out
    laws = {l["uid"]: l for l in jl(out / "laws.jsonl")}
    w: Counter = Counter()
    for line in (out / "law_edges.csv").open(encoding="utf-8").readlines()[1:]:
        s, t, typ, n = line.rstrip("\n").split(",")
        w[(s, t, typ)] += int(n)
    indeg = Counter()
    for (s, t, typ), n in w.items():
        if typ == "ref":
            indeg[t] += n
    keep = {u for u, _ in indeg.most_common(args.top)}
    top = [((s, t, k), n) for (s, t, k), n in w.items() if s in keep and t in keep]
    nodes = [{"id": u, "label": laws[u]["title"][:16], "shape": "dot", "light": CORPUS_STYLE["law"]["light"],
              "dark": CORPUS_STYLE["law"]["dark"], "size": 8 + indeg[u] ** 0.5 / 2, "tip": f"{laws[u]['title']} — 피인용 {indeg[u]}",
              "full": f"{html.escape(laws[u]['title'])}<br>{laws[u]['kind']} · 피인용 {indeg[u]}", "center": False} for u in keep if u in laws]
    edges = [{"from": s, "to": t, "w": n, "dashes": EDGE_STYLE.get(k, EDGE_STYLE["ref"])["dashes"],
              "tip": f"{laws[s]['title']} → {laws[t]['title']} ({EDGE_STYLE.get(k, {'label': k})['label']} ×{n})"} for (s, t, k), n in top]
    data = json.dumps({"nodes": nodes, "edges": edges}, ensure_ascii=False)
    # citation ranking + giant SCC: written as files beside the HTML (not drawn in the network; too many nodes)
    from lawlean.graph.citations import report
    cdir = (args.html.parent / (args.html.stem + "_citations")) if args.html else (out / "citations")
    r = report(out, cdir, top=args.rank_top, with_subordinate=args.with_subordinate, peel=args.peel,
               max_cycle_len=args.max_cycle_len, cycle_cap=args.cycle_cap)
    rel = (cdir.name + "/") if args.html else (str(cdir) + "/")
    hist = "".join((cdir / f).read_text(encoding="utf-8") for f in ("hist.svg", "scc_hist.svg", "cycle_len_hist.svg"))
    stats = (f"<h2>피인용 순위와 거대 순환</h2><p class='sub'>법령 {r['n_laws']}개 · 가장 큰 강연결요소(SCC) "
             f"<b>{r['giant']}</b>개 법령 · 2개 이상 SCC 크기 {', '.join(map(str, r['comps']))}</p>"
             f"<div style='overflow-x:auto'>{hist}</div><p>"
             + " · ".join(f"<a href='{rel}{f}'>{f}</a>" for f in ("top2000.md", "ranking.csv", "rank.svg", "scc.md",
                                                                   "scc_members.csv", "scc_edges.csv", "cycles.md",
                                                                   "scc_list.csv", "cycles.csv", "law_girth.csv",
                                                                   "girth_hist.svg"))
             + "</p><ol>" + "".join(f"<li>{html.escape(t)} — {n}</li>" for t, n in r["top"]) + "</ol>")
    body = (f"<h1>법령 참조망 — 피인용 상위 {args.top}개</h1><p class='sub'>노드 크기 = 다른 법령에서 인용된 횟수, 선 굵기 = 인용 수.</p>"
            f"{legend_html({'law'}, {'ref', 'subordinate_of'})}<div id='net'></div><div id='detail'></div>{stats}"
            + NET_JS.replace("__DATA__", data))
    return page("법령 참조망", body)


# ------------------------------------------------------------------ dashboard
def bar_chart(cid: str, title: str, rows: list[tuple[str, float]], unit: str = "", note: str = "") -> str:
    """가로 막대 (한 계열 = 범례 없음). 막대 끝 4px 둥글게, 막대 사이 2px 간격, 호버 툴팁, 표 보기."""
    if not rows:
        return ""
    mx = max(v for _, v in rows) or 1
    bh, gap, lw, W = 18, 6, 260, 760
    H = len(rows) * (bh + gap)
    bars = []
    for i, (lab, v) in enumerate(rows):
        y = i * (bh + gap)
        wpx = max(2, (W - lw - 70) * v / mx)
        bars.append(
            f"<g class='bar' data-tip='{html.escape(lab)}: {v:,.0f}{unit}'>"
            f"<rect x='0' y='{y - gap / 2}' width='{W}' height='{bh + gap}' fill='transparent'/>"
            f"<text x='{lw - 8}' y='{y + bh * 0.72}' text-anchor='end' fill='var(--text-primary)' font-size='12'><title>{html.escape(lab)}</title>{html.escape(lab if len(lab) <= 20 else lab[:19] + '…')}</text>"
            f"<path d='M{lw},{y} h{wpx - 4} a4,4 0 0 1 4,4 v{bh - 8} a4,4 0 0 1 -4,4 h-{wpx - 4} z' fill='var(--series-1)'/>"
            f"<text x='{lw + wpx + 6}' y='{y + bh * 0.72}' fill='var(--text-secondary)' font-size='12'>{v:,.0f}{unit}</text></g>")
    table = "".join(f"<tr><td>{html.escape(l)}</td><td class='num'>{v:,.0f}{unit}</td></tr>" for l, v in rows)
    return (f"<h2>{html.escape(title)}</h2>" + (f"<p class='sub'>{html.escape(note)}</p>" if note else "") +
            f"<svg id='{cid}' width='{W}' height='{H}' role='img' aria-label='{html.escape(title)}'>"
            f"<line x1='{lw}' y1='-4' x2='{lw}' y2='{H}' stroke='var(--grid)'/>{''.join(bars)}</svg>"
            f"<details><summary>표로 보기</summary><table>{table}</table></details>")


def read_csv(p: Path) -> list[list[str]]:
    import csv
    if not p.exists():
        return []
    with p.open(encoding="utf-8") as fh:
        r = list(csv.reader(fh))
    return r[1:]


def dashboard(args) -> str:
    out = args.out
    parts = ["<h1>Lawlean 분석 대시보드</h1><p class='sub'>규칙 기반 1차 추정치 (거짓양성 포함). 막대에 마우스를 올리면 값, 각 차트 아래 표로 보기.</p>"]
    hub = read_csv(out / "analysis" / "hub_laws.csv")[:20]
    parts.append(bar_chart("hub", "다른 법령에서 가장 많이 인용되는 법령", [(r[1], float(r[3])) for r in hub], "회"))
    pc = read_csv(out / "analysis_ext" / "precedent_law_citations.csv")[:20]
    parts.append(bar_chart("prec", "판례가 가장 많이 인용한 법령", [(r[1], float(r[2]) + float(r[3])) for r in pc], "회",
                           "현행 + 옛 판본 합계"))
    pa = read_csv(out / "analysis_ext" / "precedent_article_citations.csv")[:20]
    parts.append(bar_chart("preca", "판례가 가장 많이 인용한 조문", [(f"{r[1]} {r[2] or r[0]}", float(r[5])) for r in pa], "회"))
    ot = Counter()
    for r in read_csv(out / "open_texture" / "by_phrase.csv"):
        ot[r[1]] += int(r[3])
    parts.append(bar_chart("ot", "불확정 개념 출현 (법령·행정규칙·자치법규)", ot.most_common(20), "건"))
    gov = [r for r in read_csv(out / "analysis_ext" / "ordinance_coverage_by_gov.csv") if r[4]]
    gov.sort(key=lambda r: float(r[4]))
    parts.append(bar_chart("gov", "조례 위임 이행률이 낮은 지자체 (하위 20)",
                           [(f"{r[0]} {r[1] if r[1] != '_본청' else '본청'}", float(r[4]) * 100) for r in gov[:20]], "%",
                           "법령의 '조례로 정한다' 조문 중 그 지자체 조례가 인용한 비율 (인용 없이 정한 경우는 잡히지 않음)"))
    fam = read_csv(out / "analysis_ext" / "ordinance_families.csv")[:20]
    parts.append(bar_chart("fam", "가장 널리 쓰이는 같은 이름 조례 (지자체 수)", [(r[1], float(r[2])) for r in fam], "곳"))
    summ = []
    for f in ("analysis/summary.md", "analysis_ext/summary.md", "open_texture/summary.md"):
        p = out / f
        if p.exists():
            summ.append(f"<details><summary>{f}</summary><pre style='white-space:pre-wrap'>{html.escape(p.read_text(encoding='utf-8'))}</pre></details>")
    parts.append("<h2>요약 파일</h2>" + "".join(summ))
    tip_js = """<div class='tip' id='tip'></div><script>
const tip=document.getElementById('tip');
document.querySelectorAll('g.bar').forEach(g=>{g.addEventListener('mousemove',e=>{tip.textContent=g.dataset.tip;
tip.style.display='block';tip.style.left=(e.clientX+12)+'px';tip.style.top=(e.clientY+12)+'px';});
g.addEventListener('mouseleave',()=>tip.style.display='none');});</script>"""
    return page("Lawlean 대시보드", "".join(parts) + tip_js)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("ego"); a.add_argument("--unit", required=True); a.add_argument("--depth", type=int, default=1)
    a.add_argument("--max-edges", type=int, default=400)
    b = sub.add_parser("laws"); b.add_argument("--top", type=int, default=150)
    b.add_argument("--rank-top", type=int, default=2000, help="피인용 순위 목록(top2000.md)에 넣을 개수")
    b.add_argument("--with-subordinate", action="store_true", help="SCC 에 시행령→법률 간선도 포함")
    b.add_argument("--peel", type=int, default=30, help="거대 SCC 에서 허브를 하나씩 빼 볼 횟수")
    b.add_argument("--max-cycle-len", type=int, default=4, help="열거할 짧은 순환의 최대 길이")
    b.add_argument("--cycle-cap", type=int, default=200000, help="열거할 순환 개수 상한")
    sub.add_parser("dashboard")
    for p in (a, b, sub.choices["dashboard"]):
        p.add_argument("--out", required=True, type=Path)
        p.add_argument("--html", type=Path, help="저장 경로 (없으면 표준출력)")
    for p in (a, b):
        p.add_argument("--vis-js", type=Path, help="오프라인용: 로컬 vis-network.min.js 를 HTML 에 넣음 (CDN 대신)")
    args = ap.parse_args()
    doc = {"ego": ego, "laws": laws_graph, "dashboard": dashboard}[args.cmd](args)
    if getattr(args, "vis_js", None):
        cdn = '<script src="https://unpkg.com/vis-network@9.1.9/standalone/umd/vis-network.min.js"></script>'
        js = args.vis_js.read_text(encoding="utf-8").replace("</script", "<\\/script")
        doc = doc.replace(cdn, "<script>" + js + "</script>")
    if args.html:
        args.html.parent.mkdir(parents=True, exist_ok=True)
        args.html.write_text(doc, encoding="utf-8")
        print(f"→ {args.html}", file=sys.stderr)
    else:
        sys.stdout.write(doc)


if __name__ == "__main__":
    main()
