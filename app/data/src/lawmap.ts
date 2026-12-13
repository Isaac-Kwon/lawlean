// SPDX-License-Identifier: Apache-2.0
// The law map (MP3): parsing of analyses/map/lawmap.light.json (export.md §9) and the pure functions of the view:
// the squarified treemap with folds, edge geometry and the choice of edges by selection. No DOM; the desktop app
// uses the same functions. Findings are review candidates, not errors.

export type MapKind = "ref" | "basis" | "deleg";
export const KIND_INDEX: Record<MapKind, number> = { ref: 0, basis: 1, deleg: 2 };

export interface MapFinding {
  total: number;
  by: Record<string, number>;
}

export interface MapNode {
  uid: string;
  title: string;
  kind: string;
  domain: string;
  group: string;
  parent: string | null;
  children: string[];
  top: string;
  n_articles: number;
  effective: string | null;
  in_force: boolean;
  pending: boolean;
  in_degree: number;
  in_weight: number;
  in_bin: number;
  /** Review candidates per finding source (key of `finding_sources`). */
  findings: Record<string, MapFinding>;
  lineage?: unknown;
}

export interface MapDomain {
  id: string;
  ko: string;
  en: string;
  n_laws: number;
  n_articles: number;
}

export interface MapEdge {
  src: string;
  dst: string;
  kind: MapKind;
  weight: number;
}

export interface FindingSource {
  what: string;
  run: string | null;
  total?: number;
  laws_with_findings?: number;
  note?: string;
}

export interface LawMap {
  domains: MapDomain[];
  nodes: MapNode[];
  byUid: Map<string, MapNode>;
  edges: MapEdge[];
  /** Lower bounds of the in-degree bins; bin i holds the laws cited by `bins[i]` .. `bins[i+1]-1` laws. */
  bins: number[];
  binCounts: number[];
  findingSources: Record<string, FindingSource>;
  corpusPin: string;
  graphRun: string | null;
  parentless: number;
}

interface LawMapDoc {
  schema?: string;
  domains: MapDomain[];
  nodes: MapNode[];
  edge_columns: string[];
  edges: [string, string, MapKind, number][];
  indegree_bins: { lower_bounds: number[]; counts: number[] };
  finding_sources?: Record<string, FindingSource>;
  parentless_subordinate?: { count: number };
  run?: { corpus_pin?: string; graph_run?: string | null };
}

export function parseLawMap(text: string): LawMap {
  const d = JSON.parse(text) as LawMapDoc;
  if (d.schema !== "lawlean.lawmap/v1") throw new Error(`unsupported law map schema ${String(d.schema)}`);
  const cols = d.edge_columns.join(",");
  if (!cols.startsWith("src,dst,kind,weight")) throw new Error(`unexpected edge columns ${cols}`);
  return {
    domains: d.domains,
    nodes: d.nodes,
    byUid: new Map(d.nodes.map((n) => [n.uid, n])),
    edges: d.edges.map(([src, dst, kind, weight]) => ({ src, dst, kind, weight })),
    bins: d.indegree_bins.lower_bounds,
    binCounts: d.indegree_bins.counts,
    findingSources: d.finding_sources ?? {},
    corpusPin: d.run?.corpus_pin ?? "",
    graphRun: d.run?.graph_run ?? null,
    parentless: d.parentless_subordinate?.count ?? 0,
  };
}

/** "0", "1–3", "15+" for bin `i` of the lower bounds. */
export function binLabel(bins: number[], i: number): string {
  const lo = bins[i] ?? 0;
  const hi = bins[i + 1];
  if (i === 0 && lo === 0) return "0"; // bin 0 holds the laws nobody cites
  if (hi === undefined) return `${lo}+`;
  return hi - 1 === lo ? String(lo) : `${lo}–${hi - 1}`;
}

/** Review candidates of a law, from one source or from all of them. */
export function findingCount(n: MapNode, source: string | null): number {
  if (source) return n.findings[source]?.total ?? 0;
  let sum = 0;
  for (const f of Object.values(n.findings)) sum += f.total;
  return sum;
}

// ---- treemap ----------------------------------------------------------------------------------------------------

export interface Rect {
  x: number;
  y: number;
  w: number;
  h: number;
}

/** Squarified treemap (Bruls, Huizing, van Wijk): rectangles of `values` (sorted descending) filling `r`. */
export function squarify(values: number[], r: Rect): Rect[] {
  const n = values.length;
  const total = values.reduce((a, b) => a + b, 0);
  const out: Rect[] = values.map(() => ({ x: r.x, y: r.y, w: 0, h: 0 }));
  if (!n || total <= 0 || r.w <= 0 || r.h <= 0) return out;
  const scale = (r.w * r.h) / total;
  const areas = values.map((v) => v * scale);
  let { x, y, w, h } = r;
  let i = 0;
  while (i < n) {
    const side = Math.min(w, h);
    let j = i;
    let sum = 0;
    let prev = Infinity;
    while (j < n) {
      const s = sum + areas[j]!;
      const worst = Math.max((side * side * areas[i]!) / (s * s), (s * s) / (side * side * Math.max(areas[j]!, 1e-9)));
      if (j > i && worst > prev) break;
      sum = s;
      prev = worst;
      j++;
    }
    if (w >= h) {
      const rw = sum / h;
      let cy = y;
      for (let k = i; k < j; k++) {
        const rh = areas[k]! / rw;
        out[k] = { x, y: cy, w: rw, h: rh };
        cy += rh;
      }
      x += rw;
      w -= rw;
    } else {
      const rh = sum / w;
      let cx = x;
      for (let k = i; k < j; k++) {
        const rw = areas[k]! / rh;
        out[k] = { x: cx, y, w: rw, h: rh };
        cx += rw;
      }
      y += rh;
      h -= rh;
    }
    i = j;
  }
  return out;
}

export type CellType = "domain" | "group" | "law" | "fold";

export interface MapCell extends Rect {
  id: string;
  type: CellType;
  label: string;
  /** Law cell: the law. */
  uid?: string;
  domain: string;
  /** Group name (group, law and fold cells). */
  group?: string;
  /** Laws inside (group, domain, fold cells) or 1. */
  count: number;
  /** Review candidates of the laws inside (all sources). */
  findings: number;
  /** Fold cells: the laws folded; kept for the table and the search. */
  members?: string[];
  /** Cluster id of the parent: group of a law, domain of a group. */
  parent?: string;
}

export interface MapLayout {
  width: number;
  height: number;
  cells: MapCell[];
  byId: Map<string, MapCell>;
  /** Law uid -> id of the cell that shows it: its own box or the fold it is in. */
  cellOf: Map<string, string>;
  /** Law uid -> ids of its group and domain cells. */
  clusters: Map<string, [string, string]>;
  folds: number;
}

export interface LayoutOptions {
  width: number;
  height: number;
  /** A law whose box would be smaller than this (world units squared) goes into the group's "+N" cell. */
  minArea: number;
  expanded: ReadonlySet<string>;
  visible: (n: MapNode) => boolean;
  /** Height reserved for the label of a domain or group box. */
  header?: number;
  /** Source of the findings counted for emphasis (null: all). */
  source?: string | null;
}

export const domainId = (d: string) => `d:${d}`;
export const groupId = (d: string, g: string) => `g:${d}/${g}`;
export const foldId = (group: string) => `fold:${group}`;
const value = (n: MapNode) => Math.max(n.n_articles, 1);

function inner(r: Rect, header: number, pad: number): Rect {
  const head = r.h > header * 3 && r.w > header * 2 ? header : 0;
  return { x: r.x + pad, y: r.y + head + pad, w: Math.max(r.w - 2 * pad, 0), h: Math.max(r.h - head - 2 * pad, 0) };
}

export function layoutMap(map: LawMap, o: LayoutOptions): MapLayout {
  const header = o.header ?? 18;
  const pad = 1.5;
  const cells: MapCell[] = [];
  const cellOf = new Map<string, string>();
  const clusters = new Map<string, [string, string]>();
  const dnames = new Map(map.domains.map((d) => [d.id, d]));
  const tree = new Map<string, Map<string, MapNode[]>>();
  for (const n of map.nodes) {
    if (!o.visible(n)) continue;
    let g = tree.get(n.domain);
    if (!g) tree.set(n.domain, (g = new Map()));
    let l = g.get(n.group);
    if (!l) g.set(n.group, (l = []));
    l.push(n);
  }
  const sum = (ns: MapNode[]) => ns.reduce((a, n) => a + value(n), 0);
  const fcount = (ns: MapNode[]) => ns.reduce((a, n) => a + findingCount(n, o.source ?? null), 0);
  const byDesc = <T>(xs: T[], f: (x: T) => number, key: (x: T) => string) =>
    [...xs].sort((a, b) => f(b) - f(a) || (key(a) < key(b) ? -1 : 1));

  const domains = byDesc([...tree.entries()], ([, g]) => sum([...g.values()].flat()), ([d]) => d);
  const dRects = squarify(domains.map(([, g]) => sum([...g.values()].flat())), { x: 0, y: 0, w: o.width, h: o.height });
  let folds = 0;
  domains.forEach(([d, groups], di) => {
    const dr = dRects[di]!;
    const all = [...groups.values()].flat();
    const did = domainId(d);
    const dn = dnames.get(d);
    cells.push({ ...dr, id: did, type: "domain", label: dn ? dn.ko : d, domain: d, count: all.length, findings: fcount(all) });
    const gs = byDesc([...groups.entries()], ([, ns]) => sum(ns), ([g]) => g);
    const gRects = squarify(gs.map(([, ns]) => sum(ns)), inner(dr, header, pad));
    gs.forEach(([g, laws], gi) => {
      const gr = gRects[gi]!;
      const gid = groupId(d, g);
      cells.push({ ...gr, id: gid, type: "group", label: g, domain: d, group: g, count: laws.length, findings: fcount(laws), parent: did });
      const body = inner(gr, header, pad);
      const sorted = byDesc(laws, value, (n) => n.uid);
      const total = sum(sorted);
      const area = body.w * body.h;
      // The laws too small for a box of their own go into one "+N" cell; a single law is shown as it is.
      let shown = sorted.filter((n) => (value(n) / total) * area >= o.minArea);
      let tail = sorted.slice(shown.length);
      if (tail.length === 1) {
        shown = sorted;
        tail = [];
      }
      const fid = foldId(gid);
      const items: (MapNode | MapNode[])[] = [...shown, ...(tail.length ? [tail] : [])];
      const rects = squarify(items.map((it) => (Array.isArray(it) ? sum(it) : value(it))), body);
      items.forEach((it, k) => {
        const r = rects[k]!;
        if (!Array.isArray(it)) {
          cells.push({ ...r, id: it.uid, type: "law", label: it.title, uid: it.uid, domain: d, group: g, count: 1,
            findings: findingCount(it, o.source ?? null), parent: gid });
          cellOf.set(it.uid, it.uid);
          clusters.set(it.uid, [gid, did]);
          return;
        }
        folds++;
        const members = it.map((n) => n.uid);
        if (!o.expanded.has(fid)) {
          cells.push({ ...r, id: fid, type: "fold", label: `+${it.length}`, domain: d, group: g, count: it.length,
            findings: fcount(it), members, parent: gid });
          for (const n of it) {
            cellOf.set(n.uid, fid);
            clusters.set(n.uid, [gid, did]);
          }
          return;
        }
        // Expanded: the laws of the fold fill its box, all of them (a law has its own box however small).
        const rs = squarify(it.map(value), r);
        it.forEach((n, m) => {
          cells.push({ ...rs[m]!, id: n.uid, type: "law", label: n.title, uid: n.uid, domain: d, group: g, count: 1,
            findings: findingCount(n, o.source ?? null), parent: gid });
          cellOf.set(n.uid, n.uid);
          clusters.set(n.uid, [gid, did]);
        });
      });
    });
  });
  return { width: o.width, height: o.height, cells, byId: new Map(cells.map((c) => [c.id, c])), cellOf, clusters, folds };
}

// ---- edges ------------------------------------------------------------------------------------------------------

export interface EdgeSet {
  n: number;
  x1: Float32Array;
  y1: Float32Array;
  x2: Float32Array;
  y2: Float32Array;
  kind: Uint8Array;
  /** In-degree bin of the target law. */
  bin: Uint8Array;
  weight: Float32Array;
  /** Index into `LawMap.edges`. */
  index: Uint32Array;
}

const centre = (c: MapCell): [number, number] => [c.x + c.w / 2, c.y + c.h / 2];

/** The edges whose two laws are both shown, from the middle of one box to the middle of the other. */
export function buildEdges(map: LawMap, layout: MapLayout): EdgeSet {
  const keep: number[] = [];
  const ends = new Map<string, [number, number]>();
  const at = (uid: string) => {
    let p = ends.get(uid);
    if (!p) {
      const c = layout.byId.get(layout.cellOf.get(uid) ?? "");
      if (!c) return null;
      p = centre(c);
      ends.set(uid, p);
    }
    return p;
  };
  map.edges.forEach((e, i) => {
    const a = layout.cellOf.get(e.src);
    const b = layout.cellOf.get(e.dst);
    if (a && b && a !== b) keep.push(i);
  });
  const n = keep.length;
  const s: EdgeSet = {
    n, x1: new Float32Array(n), y1: new Float32Array(n), x2: new Float32Array(n), y2: new Float32Array(n),
    kind: new Uint8Array(n), bin: new Uint8Array(n), weight: new Float32Array(n), index: Uint32Array.from(keep),
  };
  keep.forEach((ei, k) => {
    const e = map.edges[ei]!;
    const p = at(e.src)!;
    const q = at(e.dst)!;
    s.x1[k] = p[0];
    s.y1[k] = p[1];
    s.x2[k] = q[0];
    s.y2[k] = q[1];
    s.kind[k] = KIND_INDEX[e.kind];
    s.bin[k] = map.byUid.get(e.dst)?.in_bin ?? 0;
    s.weight[k] = e.weight;
  });
  return s;
}

export type Selection = { type: "law"; uid: string } | { type: "cluster"; id: string } | null;

/** Indices into the edge set that stay shown: all, those of one law, or those into and out of one cluster. */
export function pickEdges(map: LawMap, set: EdgeSet, layout: MapLayout, sel: Selection): Uint32Array {
  const out: number[] = [];
  if (!sel) {
    for (let k = 0; k < set.n; k++) out.push(k);
  } else if (sel.type === "law") {
    for (let k = 0; k < set.n; k++) {
      const e = map.edges[set.index[k]!]!;
      if (e.src === sel.uid || e.dst === sel.uid) out.push(k);
    }
  } else {
    const inside = (uid: string) => {
      const c = layout.clusters.get(uid);
      return !!c && (c[0] === sel.id || c[1] === sel.id);
    };
    for (let k = 0; k < set.n; k++) {
      const e = map.edges[set.index[k]!]!;
      if (inside(e.src) !== inside(e.dst)) out.push(k);
    }
  }
  return Uint32Array.from(out);
}

/** Control point of the arc of an edge: a quadratic Bézier bending to the right of its direction, so that the
 *  two directions between a pair of laws do not lie on each other. */
export function controlPoint(x1: number, y1: number, x2: number, y2: number, bend = 0.18): [number, number] {
  const dx = x2 - x1;
  const dy = y2 - y1;
  return [(x1 + x2) / 2 - dy * bend, (y1 + y2) / 2 + dx * bend];
}

/** Distance from (px, py) to the arc, by 12 straight pieces. */
export function distanceToArc(px: number, py: number, x1: number, y1: number, x2: number, y2: number, bend = 0.18): number {
  const [cx, cy] = controlPoint(x1, y1, x2, y2, bend);
  let best = Infinity;
  let ax = x1;
  let ay = y1;
  for (let i = 1; i <= 12; i++) {
    const t = i / 12;
    const u = 1 - t;
    const bx = u * u * x1 + 2 * u * t * cx + t * t * x2;
    const by = u * u * y1 + 2 * u * t * cy + t * t * y2;
    const vx = bx - ax;
    const vy = by - ay;
    const len = vx * vx + vy * vy;
    const s = len ? Math.max(0, Math.min(1, ((px - ax) * vx + (py - ay) * vy) / len)) : 0;
    best = Math.min(best, Math.hypot(px - (ax + s * vx), py - (ay + s * vy)));
    ax = bx;
    ay = by;
  }
  return best;
}

/** The nearest of the picked edges within `radius` of (px, py), or -1. */
export function hitEdge(set: EdgeSet, picked: Uint32Array, px: number, py: number, radius: number): number {
  let best = -1;
  let bd = radius;
  for (const k of picked) {
    const x1 = set.x1[k]!;
    const y1 = set.y1[k]!;
    const x2 = set.x2[k]!;
    const y2 = set.y2[k]!;
    const [cx, cy] = controlPoint(x1, y1, x2, y2);
    if (px < Math.min(x1, x2, cx) - radius || px > Math.max(x1, x2, cx) + radius) continue;
    if (py < Math.min(y1, y2, cy) - radius || py > Math.max(y1, y2, cy) + radius) continue;
    const d = distanceToArc(px, py, x1, y1, x2, y2);
    if (d < bd) {
      bd = d;
      best = k;
    }
  }
  return best;
}

// ---- search and filters -----------------------------------------------------------------------------------------

const squash = (s: string) => s.replace(/\s+/g, "").toLowerCase();

/** Laws whose title or id contains `q` (spaces and case ignored), the most cited first. */
export function searchLaws(map: LawMap, q: string, limit = 20): MapNode[] {
  const k = squash(q);
  if (!k) return [];
  return map.nodes
    .filter((n) => squash(n.title).includes(k) || n.uid.toLowerCase().includes(k))
    .sort((a, b) => b.in_degree - a.in_degree || (a.uid < b.uid ? -1 : 1))
    .slice(0, limit);
}

/** Law kinds of the map, with how many laws each has, the commonest first. */
export function lawKinds(map: LawMap): [string, number][] {
  const c = new Map<string, number>();
  for (const n of map.nodes) c.set(n.kind, (c.get(n.kind) ?? 0) + 1);
  return [...c.entries()].sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1));
}

export interface MapFilter {
  /** Law kinds shown; null for all. */
  kinds: ReadonlySet<string> | null;
  /** Only laws with review candidates from this source ("" = from any source; null = no filter). */
  finding: string | null;
}

export const visibleOf = (f: MapFilter) => (n: MapNode): boolean =>
  (!f.kinds || f.kinds.has(n.kind)) && (f.finding === null || findingCount(n, f.finding || null) > 0);

/** A rectangle of the world that shows `r` in a viewport, with a margin: the view {k, tx, ty} (screen = k * world + t). */
export function fitView(r: Rect, vw: number, vh: number, margin = 24): { k: number; tx: number; ty: number } {
  const k = Math.min((vw - 2 * margin) / Math.max(r.w, 1), (vh - 2 * margin) / Math.max(r.h, 1));
  return { k, tx: (vw - r.w * k) / 2 - r.x * k, ty: (vh - r.h * k) / 2 - r.y * k };
}

/** Estimated width in px of a label at 12 px: Hangul and other wide glyphs count double. */
export function labelWidth(text: string): number {
  let w = 6;
  for (const ch of text) w += ch.charCodeAt(0) >= 0x2e80 ? 12 : 6.6;
  return w;
}

/** What a box shows of its label at zoom `k`: the whole text, a shortened "+N" (the number alone) for a fold that is too
 *  narrow for it, or nothing when even that would run into the box next to it. Law and group boxes keep their text (it is
 *  cut with an ellipsis) down to a minimum width. */
export function labelMode(cell: { type: CellType; w: number; h: number; label: string }, k: number): "full" | "short" | "none" {
  const w = cell.w * k, h = cell.h * k;
  if (h < 15) return "none";
  if (cell.type === "fold") {
    if (w >= Math.max(labelWidth(cell.label), 40)) return "full";
    return w >= Math.max(labelWidth(cell.label.replace(/^\+/, "").split(" ")[0]!), 24) ? "short" : "none";
  }
  return w >= (cell.type === "law" ? 44 : 56) ? "full" : "none";
}
