// SPDX-License-Identifier: Apache-2.0
// The ego network (PV4): what stands around one law or article (references, delegations, 준용, lower rules,
// bodies), read from the analyses tree (export.md §9), and its radial and force layouts. Pure functions; no DOM.
// The reading burden is the PA1 measure of the law (pa/network/law_metrics.network.tsv). Findings are not shown here.
import type { LawMap } from "./lawmap";
import { lawOf, unitLabel } from "./uid";

export interface AnalysisFiles {
  analysisText(rel: string): Promise<string | null>;
}

// ---- reading the files ------------------------------------------------------------------------------------------

/** PA1 reading burden of a law: what it depends on by following ref, 준용, delegation and basis edges. */
export interface Burden {
  laws: number;
  articles: number;
  depth: number;
  d1: number;
  d2: number;
  d3: number;
  weighted: number;
}

export async function loadBurden(src: AnalysisFiles, law: string): Promise<Burden | null> {
  const text = await src.analysisText("pa/network/law_metrics.network.tsv");
  if (!text) return null;
  const nl = text.indexOf("\n");
  const header = text.slice(0, nl).split("\t");
  const at = text.startsWith(law + "\t") ? 0 : text.indexOf("\n" + law + "\t") + 1;
  if (at <= 0 && !text.startsWith(law + "\t")) return null;
  const row = text.slice(at, text.indexOf("\n", at) < 0 ? undefined : text.indexOf("\n", at)).split("\t");
  const num = (name: string) => Number(row[header.indexOf(name)] ?? 0) || 0;
  return {
    laws: num("burden_laws"), articles: num("burden_articles"), depth: num("burden_depth"),
    d1: num("burden_d1"), d2: num("burden_d2"), d3: num("burden_d3"), weighted: num("burden_weighted"),
  };
}

/** Impact record of an article (`re/impact`): `a` the articles that cite it or rest on it, `lw` its lower rules. */
export interface ImpactRecord {
  u: string;
  /** [article, kind (ref|basis), via, source units, target units] */
  a?: [string, string, string[], string[], string[]][];
  c?: Record<string, { all: number; later: number }>;
  /** [kind, level, unit, instrument, dst, via, link, target_kind, uncertain, issuer], trailing empty values absent */
  lw?: (string | boolean | null)[][];
  /** Bodies (기관) named in the article; the export does not define their shape yet, so names are read leniently. */
  b?: unknown[];
}

/** Reading bundle of an article (`re/bundles`): 준용 targets and the delegation chain, without statute text. */
export interface BundleArticle {
  uid: string;
  mutatis?: { unit: string; status?: string; targets?: { uid: string; law: string }[] }[];
  delegation?: {
    delegates?: { dst: string; level?: string; unit?: string; instrument?: string; what?: string }[];
    lower_articles?: { depth?: number; law: string; units: string[] }[];
    admrule?: { dst: string; unit?: string; target_kind?: string }[];
    ordinance?: { dst: string; unit?: string }[];
    upper?: { law: string; units?: string[]; kind?: string }[];
  };
}

/** Ids inside a record are relative: "~" is the record's uid, "^" its law (export.md §9). */
export function absolute<T>(value: T, uid: string): T {
  const law = lawOf(uid);
  const fix = (v: unknown): unknown => {
    if (typeof v === "string") return v[0] === "~" ? uid + v.slice(1) : v[0] === "^" ? law + v.slice(1) : v;
    if (Array.isArray(v)) return v.map(fix);
    if (v && typeof v === "object") return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, k === "u" || k === "uid" || k === "law" ? x : fix(x)]));
    return v;
  };
  return fix(value) as T;
}

async function shardRecord<T>(src: AnalysisFiles, kind: "impact" | "bundles", uid: string, key: "u" | "uid"): Promise<T | null> {
  const law = lawOf(uid);
  const index = await src.analysisText(`re/${kind}/index.tsv`);
  if (!index) return null;
  const files = index.split("\n").slice(1).map((l) => l.split("\t")).filter((r) => r[0] === law).map((r) => r[1]!);
  const needle = `"${key}":"${uid}"`;
  for (const f of files) {
    const text = await src.analysisText(f.replace(/^\/?(analyses\/)?/, ""));
    for (const line of text?.split("\n") ?? []) {
      if (!line.includes(needle)) continue;
      const rec = JSON.parse(line) as Record<string, unknown>;
      if (rec[key] === uid) return absolute(rec, uid) as T;
    }
  }
  return null;
}

export const loadImpact = (src: AnalysisFiles, article: string) => shardRecord<ImpactRecord>(src, "impact", article, "u");
export const loadBundle = (src: AnalysisFiles, article: string) => shardRecord<BundleArticle>(src, "bundles", article, "uid");

// ---- the graph --------------------------------------------------------------------------------------------------

/** How a neighbour stands to the centre. */
export type EgoRel =
  | "cites" | "cited_by" | "delegates" | "delegated_by" | "basis_of" | "basis_on" | "mutatis" | "admrule" | "ordinance" | "body";

export const REL_ORDER: EgoRel[] = ["cites", "delegates", "mutatis", "admrule", "ordinance", "body", "basis_on", "delegated_by", "cited_by", "basis_of"];
/** Relations whose arrow points from the neighbour to the centre. */
const INWARD = new Set<EgoRel>(["cited_by", "delegated_by", "basis_of"]);

export type EgoType = "center" | "law" | "article" | "admrule" | "ordinance" | "body" | "more";

export interface EgoNode {
  id: string;
  type: EgoType;
  label: string;
  /** Second line: kind, article of the law, count. */
  sub: string;
  /** 1 = direct neighbour, 2 = neighbour of a neighbour. */
  ring: number;
  rel: EgoRel;
  weight: number;
  /** Uid to open as a law, article or ego centre; absent for bodies and rules known only by their id. */
  uid?: string;
  x: number;
  y: number;
  r: number;
}

export interface EgoEdge {
  from: string;
  to: string;
  rel: EgoRel;
  weight: number;
}

export interface EgoGraph {
  center: string;
  level: "law" | "article";
  nodes: EgoNode[];
  edges: EgoEdge[];
  burden: Burden | null;
  /** Neighbours left out by the per-relation limit. */
  omitted: number;
}

const rank = (r: EgoRel) => REL_ORDER.indexOf(r);

class Builder {
  nodes = new Map<string, EgoNode>();
  edges: EgoEdge[] = [];
  constructor(readonly center: EgoNode) {
    this.nodes.set(center.id, center);
  }
  add(id: string, init: Omit<EgoNode, "id" | "x" | "y" | "r" | "weight">, rel: EgoRel, weight = 1, from?: string): void {
    const own = from ?? this.center.id;
    let n = this.nodes.get(id);
    if (!n) this.nodes.set(id, (n = { id, ...init, x: 0, y: 0, r: 0, weight: 0 }));
    n.weight += weight;
    const inward = INWARD.has(rel);
    const dup = this.edges.find((e) => e.from === (inward ? id : own) && e.to === (inward ? own : id) && e.rel === rel);
    if (dup) dup.weight += weight;
    else this.edges.push({ from: inward ? id : own, to: inward ? own : id, rel, weight });
  }
  finish(level: "law" | "article", burden: Burden | null, omitted: number): EgoGraph {
    const nodes = [...this.nodes.values()];
    for (const n of nodes) n.r = n.type === "center" ? 18 : Math.round(Math.min(5 + 2.2 * Math.sqrt(n.weight), 15));
    return { center: this.center.id, level, nodes, edges: this.edges, burden, omitted };
  }
}

/** Keeps the `top` heaviest of each relation; the rest become one "+N" node per relation. */
function limit(b: Builder, top: number): number {
  let omitted = 0;
  for (const rel of REL_ORDER) {
    const ns = [...b.nodes.values()].filter((n) => n.rel === rel && n.ring === 1 && n.type !== "center");
    if (ns.length <= top) continue;
    ns.sort((x, y) => y.weight - x.weight || (x.id < y.id ? -1 : 1));
    const drop = new Set(ns.slice(top).map((n) => n.id));
    for (const id of drop) b.nodes.delete(id);
    b.edges = b.edges.filter((e) => !drop.has(e.from) && !drop.has(e.to));
    omitted += drop.size;
    const id = `more:${rel}`;
    b.nodes.set(id, { id, type: "more", label: `+${drop.size}`, sub: rel, ring: 1, rel, weight: 1, x: 0, y: 0, r: 0 });
    b.edges.push(INWARD.has(rel) ? { from: id, to: b.center.id, rel, weight: 1 } : { from: b.center.id, to: id, rel, weight: 1 });
  }
  return omitted;
}

/** Ego network of a law from the law map: its citations, delegations and bases, and with `depth` 2 theirs. */
export function lawEgo(map: LawMap, uid: string, opts: { top?: number; depth?: 1 | 2; burden?: Burden | null } = {}): EgoGraph | null {
  const me = map.byUid.get(uid);
  if (!me) return null;
  const b = new Builder({ id: uid, type: "center", label: me.title, sub: me.kind, ring: 0, rel: "cites", weight: 1, uid, x: 0, y: 0, r: 0 });
  const node = (id: string, ring: number, rel: EgoRel) => {
    const n = map.byUid.get(id)!;
    return { type: "law" as const, label: n?.title ?? id, sub: n?.kind ?? "", ring, rel, uid: id };
  };
  const touching = new Map<string, typeof map.edges>();
  for (const e of map.edges) {
    for (const end of [e.src, e.dst]) {
      let l = touching.get(end);
      if (!l) touching.set(end, (l = []));
      l.push(e);
    }
  }
  const relOf = (e: { src: string; dst: string; kind: string }, from: string): [string, EgoRel] => {
    const out = e.src === from;
    const other = out ? e.dst : e.src;
    if (e.kind === "ref") return [other, out ? "cites" : "cited_by"];
    if (e.kind === "deleg") return [other, out ? "delegates" : "delegated_by"];
    return [other, out ? "basis_on" : "basis_of"];
  };
  for (const e of touching.get(uid) ?? []) {
    const [other, rel] = relOf(e, uid);
    if (other !== uid && map.byUid.has(other)) b.add(other, node(other, 1, rel), rel, e.weight);
  }
  const omitted = limit(b, opts.top ?? 14);
  if (opts.depth === 2) {
    const first = [...b.nodes.values()].filter((n) => n.ring === 1 && n.type === "law").sort((x, y) => y.weight - x.weight).slice(0, 10);
    for (const f of first) {
      const seen = new Set<string>();
      const cands = (touching.get(f.id) ?? []).map((e) => {
        const [other, rel] = relOf(e, f.id);
        return { e, other, rel };
      })
        .filter((c) => c.other !== uid && !b.nodes.has(c.other) && map.byUid.has(c.other))
        .sort((x, y) => y.e.weight - x.e.weight || (x.other < y.other ? -1 : 1));
      for (const c of cands) {
        if (seen.size >= 3) break;
        if (seen.has(c.other)) continue;
        seen.add(c.other);
        b.add(c.other, node(c.other, 2, c.rel), c.rel, c.e.weight, f.id);
      }
    }
  }
  return b.finish("law", opts.burden ?? null, omitted);
}

export interface ArticleEgoInput {
  uid: string;
  titleOf: (law: string) => string;
  cites: { dst?: string; dst_law?: string | null; kind: string }[];
  citedBy: { src: string; kind: string }[];
  impact: ImpactRecord | null;
  bundle: BundleArticle | null;
  burden?: Burden | null;
  top?: number;
}

const articleUid = (uid: string): string => uid.split(".").slice(0, 2).join(".");

/** Ego network of an article: what it cites, who cites it, its delegations, 준용 targets, lower rules and bodies. */
export function articleEgo(i: ArticleEgoInput): EgoGraph {
  const law = lawOf(i.uid);
  const label = (u: string) => (lawOf(u) === law ? unitLabel(u) : `${i.titleOf(lawOf(u))} ${unitLabel(u)}`.trim());
  const b = new Builder({ id: i.uid, type: "center", label: label(i.uid), sub: i.titleOf(law), ring: 0, rel: "cites", weight: 1, uid: i.uid, x: 0, y: 0, r: 0 });
  const art = (u: string, rel: EgoRel) => ({ type: "article" as const, label: label(articleUid(u)), sub: lawOf(u) === law ? "" : i.titleOf(lawOf(u)), ring: 1, rel, uid: articleUid(u) });
  const lawNode = (l: string, rel: EgoRel) => ({ type: "law" as const, label: i.titleOf(l), sub: "", ring: 1, rel, uid: l });
  for (const r of i.cites) {
    if (r.kind === "delegation") {
      if (r.dst_law) b.add(r.dst_law, lawNode(r.dst_law, "delegates"), "delegates");
    } else if (r.kind === "mutatis" && r.dst) {
      b.add(articleUid(r.dst), art(r.dst, "mutatis"), "mutatis");
    } else if (r.dst && articleUid(r.dst) !== i.uid) {
      b.add(articleUid(r.dst), art(r.dst, "cites"), "cites");
    } else if (r.dst_law && r.dst_law !== law) {
      b.add(r.dst_law, lawNode(r.dst_law, "cites"), "cites");
    }
  }
  for (const r of i.citedBy) {
    const a = articleUid(r.src);
    if (a !== i.uid) b.add(a, art(a, "cited_by"), "cited_by");
  }
  for (const [a, kind] of i.impact?.a ?? []) {
    const rel: EgoRel = kind === "basis" ? "basis_of" : "cited_by";
    if (articleUid(a) !== i.uid) b.add(articleUid(a), art(a, rel), rel);
  }
  for (const m of i.bundle?.mutatis ?? []) {
    for (const t of m.targets ?? []) if (t.uid !== i.uid) b.add(articleUid(t.uid), { ...art(t.uid, "mutatis"), sub: [m.status, lawOf(t.uid) === law ? "" : i.titleOf(t.law)].filter(Boolean).join(" · ") }, "mutatis");
  }
  const d = i.bundle?.delegation;
  for (const x of d?.delegates ?? []) b.add(x.dst, { ...lawNode(x.dst, "delegates"), sub: x.instrument ?? "" }, "delegates");
  for (const x of d?.lower_articles ?? []) {
    for (const u of new Set(x.units.map(articleUid))) b.add(u, art(u, "basis_of"), "basis_of");
  }
  for (const x of d?.upper ?? []) for (const u of new Set((x.units ?? [x.law]).map(articleUid))) b.add(u, art(u, "basis_on"), "basis_on");
  for (const x of d?.admrule ?? []) b.add(x.dst, { type: "admrule", label: x.dst, sub: x.target_kind ?? "", ring: 1, rel: "admrule" }, "admrule");
  for (const x of d?.ordinance ?? []) b.add(x.dst, { type: "ordinance", label: x.dst, sub: "", ring: 1, rel: "ordinance" }, "ordinance");
  for (const row of i.impact?.lw ?? []) {
    const [, level, , instrument, dst, , , targetKind] = row as string[];
    if (!dst) continue;
    if (level === "law") b.add(dst, { ...lawNode(dst, "delegates"), sub: instrument ?? "" }, "delegates");
    else if (level === "admrule") b.add(dst, { type: "admrule", label: dst, sub: targetKind ?? "", ring: 1, rel: "admrule" }, "admrule");
    else if (level === "ordinance") b.add(dst, { type: "ordinance", label: dst, sub: "", ring: 1, rel: "ordinance" }, "ordinance");
  }
  for (const body of i.impact?.b ?? []) {
    const name = typeof body === "string" ? body : Array.isArray(body) ? String(body[0]) : typeof body === "object" && body ? String((body as Record<string, unknown>).name ?? (body as Record<string, unknown>).body ?? "") : "";
    if (name) b.add(`body:${name}`, { type: "body", label: name, sub: "", ring: 1, rel: "body" }, "body");
  }
  const omitted = limit(b, i.top ?? 14);
  return b.finish("article", i.burden ?? null, omitted);
}

// ---- layouts ----------------------------------------------------------------------------------------------------

export interface RadialOptions {
  /** Radius of ring 1 and the step to the next ring. */
  r1?: number;
  step?: number;
}

/** Neighbours on rings round the centre, grouped by relation, the heaviest first inside a group. */
export function radialLayout(g: EgoGraph, o: RadialOptions = {}): { r1: number; step: number } {
  // Room for a label of about 110 px per neighbour on ring 1.
  const r1 = o.r1 ?? Math.max(170, g.nodes.filter((n) => n.ring === 1).length * 24);
  const step = o.step ?? 120;
  const centre = g.nodes.find((n) => n.id === g.center)!;
  centre.x = centre.y = 0;
  const first = g.nodes.filter((n) => n.ring === 1).sort((a, b) => rank(a.rel) - rank(b.rel) || b.weight - a.weight || (a.id < b.id ? -1 : 1));
  let slots = first.length;
  let prev: EgoRel | null = null;
  for (const n of first) {
    if (prev !== null && n.rel !== prev) slots += 0.7;
    prev = n.rel;
  }
  prev = null;
  let slot = 0;
  const angle = new Map<string, number>();
  for (const n of first) {
    if (prev !== null && n.rel !== prev) slot += 0.7;
    prev = n.rel;
    const a = -Math.PI / 2 + ((slot + 0.5) / Math.max(slots, 1)) * Math.PI * 2;
    angle.set(n.id, a);
    n.x = Math.cos(a) * r1;
    n.y = Math.sin(a) * r1;
    slot++;
  }
  const parentOf = new Map<string, string>();
  for (const e of g.edges) {
    const second = g.nodes.find((n) => n.ring === 2 && (n.id === e.from || n.id === e.to));
    if (second) parentOf.set(second.id, second.id === e.from ? e.to : e.from);
  }
  const kids = new Map<string, EgoNode[]>();
  for (const n of g.nodes) {
    if (n.ring !== 2) continue;
    const p = parentOf.get(n.id) ?? g.center;
    let l = kids.get(p);
    if (!l) kids.set(p, (l = []));
    l.push(n);
  }
  for (const [p, ns] of kids) {
    const a0 = angle.get(p) ?? 0;
    ns.forEach((n, k) => {
      const a = a0 + (k - (ns.length - 1) / 2) * 0.16;
      n.x = Math.cos(a) * (r1 + step);
      n.y = Math.sin(a) * (r1 + step);
    });
  }
  return { r1, step };
}

/** A small force layout started from the radial one: nodes push each other apart, edges pull, the centre stays. */
export function forceLayout(g: EgoGraph, iterations = 240): void {
  radialLayout(g);
  const nodes = g.nodes;
  const idx = new Map(nodes.map((n, k) => [n.id, k]));
  const n = nodes.length;
  const vx = new Float64Array(n);
  const vy = new Float64Array(n);
  for (let it = 0; it < iterations; it++) {
    const cool = 1 - it / iterations;
    const fx = new Float64Array(n);
    const fy = new Float64Array(n);
    for (let a = 0; a < n; a++) {
      for (let c = a + 1; c < n; c++) {
        let dx = nodes[a]!.x - nodes[c]!.x;
        let dy = nodes[a]!.y - nodes[c]!.y;
        let d2 = dx * dx + dy * dy;
        if (d2 < 1) {
          dx = (a % 2 ? 1 : -1) * 0.7;
          dy = (c % 2 ? 1 : -1) * 0.7;
          d2 = 1;
        }
        const f = 5200 / d2;
        const d = Math.sqrt(d2);
        fx[a]! += (dx / d) * f;
        fy[a]! += (dy / d) * f;
        fx[c]! -= (dx / d) * f;
        fy[c]! -= (dy / d) * f;
      }
    }
    for (const e of g.edges) {
      const a = idx.get(e.from)!;
      const c = idx.get(e.to)!;
      const dx = nodes[c]!.x - nodes[a]!.x;
      const dy = nodes[c]!.y - nodes[a]!.y;
      const d = Math.hypot(dx, dy) || 1;
      const rest = nodes[a]!.ring === 2 || nodes[c]!.ring === 2 ? 90 : 140;
      const f = 0.04 * (d - rest);
      fx[a]! += (dx / d) * f;
      fy[a]! += (dy / d) * f;
      fx[c]! -= (dx / d) * f;
      fy[c]! -= (dy / d) * f;
    }
    for (let k = 0; k < n; k++) {
      const node = nodes[k]!;
      if (node.id === g.center) continue;
      fx[k]! -= node.x * 0.004;
      fy[k]! -= node.y * 0.004;
      vx[k] = (vx[k]! + fx[k]!) * 0.6;
      vy[k] = (vy[k]! + fy[k]!) * 0.6;
      const s = Math.hypot(vx[k]!, vy[k]!);
      const cap = 24 * cool + 1;
      const m = s > cap ? cap / s : 1;
      node.x += vx[k]! * m;
      node.y += vy[k]! * m;
    }
  }
  for (const node of nodes) {
    node.x = Math.round(node.x * 10) / 10;
    node.y = Math.round(node.y * 10) / 10;
  }
}

/** Radius of the burden circle: the log of the articles the law depends on, between 0.55 of ring 1 and `rmax`. */
export function burdenRadius(b: Burden, r1: number, rmax: number): number {
  const t = Math.min(Math.log10(1 + b.articles) / 6, 1);
  return r1 * 0.55 + t * (rmax - r1 * 0.55);
}
