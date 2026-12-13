// SPDX-License-Identifier: Apache-2.0
// Structure views (PV2): the ministry x ministry reference matrix, the delegation flow (Sankey) and the body
// registry graph. Pure functions over the law map and the PA bodies tables (export.md §9); no DOM.
import type { LawMap, MapEdge, MapKind, MapNode } from "./lawmap";
import { parseTsv } from "./parse";

// ---- ministry x ministry matrix ---------------------------------------------------------------------------------

export interface MatrixGroup {
  /** Ministry (the group of the law map). */
  name: string;
  domain: string;
  laws: number;
}

export interface Matrix {
  groups: MatrixGroup[];
  index: Map<string, number>;
  /** key i * n + j (citing ministry i, cited ministry j) -> law pairs and summed references. */
  cells: Map<number, { pairs: number; weight: number }>;
  /** Lower bounds of the five colour bins over the non-empty cells. */
  bins: number[];
}

const gkey = (n: MapNode) => `${n.domain}/${n.group}`;

/** Ministries ordered by domain (the order of the map's domain list), then by number of laws; cells count the law
 *  pairs (one per citing law and cited law) of the given edge kinds. */
export function ministryMatrix(map: LawMap, kinds: MapKind[] = ["ref"]): Matrix {
  const rank = new Map(map.domains.map((d, i) => [d.id, i]));
  const byKey = new Map<string, MatrixGroup>();
  for (const n of map.nodes) {
    const g = byKey.get(gkey(n)) ?? { name: n.group, domain: n.domain, laws: 0 };
    g.laws++;
    byKey.set(gkey(n), g);
  }
  const groups = [...byKey.values()].sort((a, b) =>
    (rank.get(a.domain) ?? 99) - (rank.get(b.domain) ?? 99) || b.laws - a.laws || (a.name < b.name ? -1 : 1));
  const index = new Map(groups.map((g, i) => [`${g.domain}/${g.name}`, i]));
  const n = groups.length;
  const cells = new Map<number, { pairs: number; weight: number }>();
  for (const e of map.edges) {
    if (!kinds.includes(e.kind)) continue;
    const s = map.byUid.get(e.src);
    const d = map.byUid.get(e.dst);
    if (!s || !d) continue;
    const k = index.get(gkey(s))! * n + index.get(gkey(d))!;
    const c = cells.get(k) ?? { pairs: 0, weight: 0 };
    c.pairs++;
    c.weight += e.weight;
    cells.set(k, c);
  }
  const values = [...cells.values()].map((c) => c.pairs).sort((a, b) => a - b);
  const bins: number[] = [];
  for (let i = 0; i < 5 && values.length; i++) {
    const v = values[Math.floor((values.length * i) / 5)]!;
    if (!bins.length || v > bins.at(-1)!) bins.push(v);
  }
  return { groups, index, cells, bins };
}

/** A short axis name: ministries with long names (commissions of one law) are cut; the full name stays in the hover and the pair list. */
export function shortMinistry(name: string, max = 6): string {
  const s = name.replace(/\s+/g, "");
  return s.length > max ? s.slice(0, max - 1) + "…" : s;
}

/** The heaviest cells (citing, cited), for the ranked list that backs the grid when its cells are small. */
export function topCells(m: Matrix, k = 10): { i: number; j: number; pairs: number }[] {
  const n = m.groups.length;
  return [...m.cells.entries()].map(([key, c]) => ({ i: Math.floor(key / n), j: key % n, pairs: c.pairs }))
    .sort((a, b) => b.pairs - a.pairs || a.i - b.i || a.j - b.j).slice(0, k);
}

export const matrixBin = (m: Matrix, pairs: number): number => {
  let b = 0;
  m.bins.forEach((lo, i) => {
    if (pairs >= lo) b = i;
  });
  return b;
};

/** The law pairs behind one cell, the heaviest first. */
export function matrixPairs(map: LawMap, m: Matrix, i: number, j: number, kinds: MapKind[] = ["ref"]): MapEdge[] {
  return map.edges.filter((e) => {
    if (!kinds.includes(e.kind)) return false;
    const s = map.byUid.get(e.src);
    const d = map.byUid.get(e.dst);
    return !!s && !!d && m.index.get(gkey(s)) === i && m.index.get(gkey(d)) === j;
  }).sort((a, b) => b.weight - a.weight || (a.src + a.dst < b.src + b.dst ? -1 : 1));
}

// ---- delegation flow --------------------------------------------------------------------------------------------

export type Level = "statute" | "decree" | "rule" | "admrule" | "ordinance";
export const LEVELS: Level[] = ["statute", "decree", "rule", "admrule", "ordinance"];

/** A subordinate law is a decree (대통령령, 총리령, 각령) or a ministerial rule (…부령, …원령); the rest stand on their own. */
export function levelOf(kind: string): Level {
  if (kind === "대통령령" || kind === "총리령" || kind === "각령") return "decree";
  if (kind.endsWith("부령") || kind.endsWith("원령")) return "rule";
  return "statute";
}

export interface Flow {
  from: Level;
  to: Level;
  /** Delegation clauses (summed edge weights). */
  value: number;
  /** Law pairs. */
  pairs: number;
}

/** Delegations between levels, from the map's delegation edges, for one domain or all (null). */
export function delegationFlows(map: LawMap, domain: string | null): Flow[] {
  const acc = new Map<string, Flow>();
  for (const e of map.edges) {
    if (e.kind !== "deleg") continue;
    const s = map.byUid.get(e.src);
    const d = map.byUid.get(e.dst);
    if (!s || !d || (domain && s.domain !== domain)) continue;
    const from = levelOf(s.kind), to = levelOf(d.kind);
    const f = acc.get(from + to) ?? { from, to, value: 0, pairs: 0 };
    f.value += e.weight;
    f.pairs++;
    acc.set(from + to, f);
  }
  return [...acc.values()].sort((a, b) => LEVELS.indexOf(a.from) - LEVELS.indexOf(b.from) || LEVELS.indexOf(a.to) - LEVELS.indexOf(b.to));
}

/** Target level of a column of `map/delegation_levels.by_law.tsv`; court, assembly and commission rules and unresolved targets stay out of the chain. */
const TARGET_COLUMN: Record<string, Level> = { law: "statute", decree: "decree", ministry_decree: "rule", admrule: "admrule", ordinance: "ordinance" };

/** Delegations by level of the delegating law and of the target, from the per-law table (delegation rows of the impact files);
 *  the level of the delegating law comes from its node. Null domain = all. `rest` counts the rows left out of the chain. */
export function flowsFromLawTable(map: LawMap, text: string, domain: string | null): { flows: Flow[]; rest: number } {
  const acc = new Map<string, Flow>();
  let rest = 0;
  for (const r of parseTsv(text, "delegation_levels.by_law.tsv")) {
    const n = map.byUid.get(r.law_uid!);
    if (!n || (domain && n.domain !== domain)) continue;
    const from = levelOf(n.kind);
    for (const [col, v] of Object.entries(r)) {
      if (col === "law_uid" || col === "total") continue;
      const value = Number(v) || 0;
      const to = TARGET_COLUMN[col];
      if (!value) continue;
      if (!to) { rest += value; continue; }
      const f = acc.get(from + to) ?? { from, to, value: 0, pairs: 0 };
      f.value += value;
      f.pairs++;
      acc.set(from + to, f);
    }
  }
  return { flows: [...acc.values()].sort((a, b) => LEVELS.indexOf(a.from) - LEVELS.indexOf(b.from) || LEVELS.indexOf(a.to) - LEVELS.indexOf(b.to)), rest };
}

export interface SankeyNode {
  id: string;
  column: number;
  value: number;
  y: number;
  h: number;
}

export interface SankeyLink {
  from: string;
  to: string;
  value: number;
  /** Top of the band at the source and at the target. */
  y0: number;
  y1: number;
  h: number;
}

/** Sankey layout: nodes stacked per column, links as bands whose height follows their value. */
export function sankey(nodes: { id: string; column: number }[], links: { from: string; to: string; value: number }[], height: number, gap = 16) {
  const value = new Map<string, number>();
  for (const n of nodes) {
    const out = links.filter((l) => l.from === n.id).reduce((a, l) => a + l.value, 0);
    const inn = links.filter((l) => l.to === n.id).reduce((a, l) => a + l.value, 0);
    value.set(n.id, Math.max(out, inn));
  }
  const cols = [...new Set(nodes.map((n) => n.column))].sort((a, b) => a - b);
  let k = Infinity;
  for (const c of cols) {
    const ns = nodes.filter((n) => n.column === c);
    const total = ns.reduce((a, n) => a + value.get(n.id)!, 0);
    if (total > 0) k = Math.min(k, (height - gap * (ns.length - 1)) / total);
  }
  if (!Number.isFinite(k)) k = 0;
  const placed: SankeyNode[] = [];
  for (const c of cols) {
    let y = 0;
    for (const n of nodes.filter((x) => x.column === c)) {
      const v = value.get(n.id)!;
      placed.push({ id: n.id, column: c, value: v, y, h: v * k });
      y += v * k + gap;
    }
  }
  const at = new Map(placed.map((n) => [n.id, n]));
  const outOff = new Map<string, number>();
  const inOff = new Map<string, number>();
  const order = [...links].sort((a, b) => at.get(a.to)!.y - at.get(b.to)!.y || at.get(a.from)!.y - at.get(b.from)!.y);
  const laid: SankeyLink[] = [];
  for (const l of order) {
    const s = at.get(l.from)!, t = at.get(l.to)!;
    const h = l.value * k;
    const y0 = s.y + (outOff.get(l.from) ?? 0), y1 = t.y + (inOff.get(l.to) ?? 0);
    outOff.set(l.from, (outOff.get(l.from) ?? 0) + h);
    inOff.set(l.to, (inOff.get(l.to) ?? 0) + h);
    laid.push({ ...l, y0, y1, h });
  }
  return { nodes: placed, links: laid };
}

// ---- body registry ----------------------------------------------------------------------------------------------

export interface BodyRow {
  id: string;
  name: string;
  creatorLaw: string;
  creatorTitle: string;
  creatorUid: string;
  kind: string;
  ministry: string;
  generic: boolean;
  /** Later units that name the body, per law. */
  refs: Map<string, number>;
}

/** `bodies.tsv` and `body_edges.tsv` of pa/bodies (statute sentences are not exported). */
export function parseBodies(bodies: string, edges: string): BodyRow[] {
  const refs = new Map<string, Map<string, number>>();
  for (const r of parseTsv(edges, "body_edges.tsv")) {
    if (r.edge !== "refers") continue;
    const m = refs.get(r.body_id!) ?? new Map<string, number>();
    m.set(r.src_law!, (m.get(r.src_law!) ?? 0) + 1);
    refs.set(r.body_id!, m);
  }
  return parseTsv(bodies, "bodies.tsv").map((r) => ({
    id: r.body_id!, name: r.body!, creatorLaw: r.creator_law_uid!, creatorTitle: r.creator_law!, creatorUid: r.creator_uid!,
    kind: r.kind!, ministry: r.ministry!, generic: r.generic === "1", refs: refs.get(r.body_id!) ?? new Map(),
  }));
}

export const bodyRefs = (b: BodyRow): number => [...b.refs.values()].reduce((a, n) => a + n, 0);

export interface StarNode {
  id: string;
  role: "body" | "creator" | "referrer" | "more";
  label: string;
  count: number;
  uid?: string;
  x: number;
  y: number;
  r: number;
}

/** A body in the middle, the law that creates it above, the laws that name it on a ring (the most citing first). */
export function bodyStar(b: BodyRow, titleOf: (law: string) => string, top = 16): { nodes: StarNode[]; omitted: number } {
  const R = 190;
  const nodes: StarNode[] = [
    { id: b.id, role: "body", label: b.name, count: bodyRefs(b), x: 0, y: 0, r: 20 },
    { id: b.creatorLaw, role: "creator", label: b.creatorTitle || titleOf(b.creatorLaw), count: 1, uid: b.creatorUid, x: 0, y: -R, r: 12 },
  ];
  const others = [...b.refs.entries()].filter(([l]) => l !== b.creatorLaw).sort((a, c) => c[1] - a[1] || (a[0] < c[0] ? -1 : 1));
  const shown = others.slice(0, top);
  const omitted = others.length - shown.length;
  const slots = shown.length + (omitted ? 1 : 0);
  const at = (i: number) => {
    const a = -Math.PI / 2 + ((i + 1) / (slots + 1)) * Math.PI * 2;
    return [Math.cos(a) * R, Math.sin(a) * R] as const;
  };
  shown.forEach(([law, n], i) => {
    const [x, y] = at(i);
    nodes.push({ id: law, role: "referrer", label: titleOf(law), count: n, uid: law, x, y, r: Math.min(5 + 2 * Math.sqrt(n), 14) });
  });
  if (omitted) {
    const [x, y] = at(shown.length);
    nodes.push({ id: "more", role: "more", label: `+${omitted}`, count: omitted, x, y, r: 10 });
  }
  return { nodes, omitted };
}
