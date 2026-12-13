// SPDX-License-Identifier: Apache-2.0
// Law metrics (PV1): the `law_metrics.*` tables of the PA families as one number per law, binned for a colour scale.
import { parseTsv } from "./parse";

export type MetricScale = "seq" | "div";

export interface MetricDef {
  id: string;
  family: string;
  column: string;
  /** English label (also the i18n key). */
  label: string;
  /** Decimals shown. */
  digits: number;
}

/** The metrics offered. The penalty family waits on review and is not offered. */
export const METRICS: MetricDef[] = [
  { id: "burden_weighted", family: "network", column: "burden_weighted", label: "Reading burden (weighted)", digits: 1 },
  { id: "burden_laws", family: "network", column: "burden_laws", label: "Laws reachable from the law", digits: 0 },
  { id: "pagerank", family: "network", column: "pagerank", label: "PageRank", digits: 5 },
  { id: "max_sentence_len_mean", family: "complexity", column: "max_sentence_len_mean", label: "Longest sentence of an article (mean)", digits: 1 },
  { id: "branch_density", family: "complexity", column: "branch_density", label: "Share of 가지 articles", digits: 3 },
  { id: "max_depth_mean", family: "complexity", column: "max_depth_mean", label: "Nesting depth (mean)", digits: 2 },
  { id: "dampi_mean", family: "complexity", column: "dampi_mean", label: "Provisos per article (mean)", digits: 3 },
  { id: "style_total", family: "style", column: "total", label: "Style-rule hits", digits: 0 },
  { id: "blanket_share", family: "delegation_scope", column: "blanket_share", label: "Share of blanket delegations", digits: 3 },
  { id: "n_delegations", family: "delegation_scope", column: "n_delegations", label: "Delegations", digits: 0 },
  { id: "bodies_created", family: "bodies", column: "bodies_created", label: "Bodies created", digits: 0 },
];

export const metricPath = (d: MetricDef): string => `pa/${d.family}/law_metrics.${d.family}.tsv`;

/** One value per law; the law key is the first column (`uid` in the tables exported so far, `law_uid` in export.md §9). */
export function parseMetric(text: string, def: MetricDef): Map<string, number> {
  const rows = parseTsv(text, metricPath(def));
  const out = new Map<string, number>();
  if (!rows.length) return out;
  const key = Object.keys(rows[0]!)[0]!;
  for (const r of rows) {
    const v = r[def.column];
    if (v === undefined || v === "") continue;
    const n = Number(v);
    if (Number.isFinite(n)) out.set(r[key]!, n);
  }
  return out;
}

export interface Binning {
  scale: MetricScale;
  /** Upper bounds of the bins below the last (4 cuts, 5 bins). */
  cuts: number[];
  median: number;
  min: number;
  max: number;
  /** Laws per bin. */
  counts: number[];
}

const quantile = (sorted: number[], q: number): number => sorted[Math.min(sorted.length - 1, Math.floor(q * sorted.length))]!;

/** Sequential: five equal-count bins. Diverging: two bins on each side of a middle bin that holds the median. */
export function binMetric(values: Map<string, number>, scale: MetricScale): Binning {
  const sorted = [...values.values()].sort((a, b) => a - b);
  const qs = scale === "seq" ? [0.2, 0.4, 0.6, 0.8] : [0.15, 0.4, 0.6, 0.85];
  const cuts = sorted.length ? qs.map((q) => quantile(sorted, q)) : [0, 0, 0, 0];
  const b: Binning = { scale, cuts, median: sorted.length ? quantile(sorted, 0.5) : 0, min: sorted[0] ?? 0, max: sorted.at(-1) ?? 0, counts: [0, 0, 0, 0, 0] };
  for (const v of sorted) b.counts[binOf(b, v)]!++;
  return b;
}

/** Bin of a value, 0 to 4: the number of cuts it exceeds (so equal cuts leave empty bins and the order stays). */
export function binOf(b: Binning, v: number): number {
  let i = 0;
  for (const c of b.cuts) if (v > c) i++;
  return i;
}

/** "a – b" range of a bin for a legend. */
export function binRange(b: Binning, i: number, digits: number): string {
  const f = (n: number) => (digits ? n.toFixed(digits).replace(/\.?0+$/, "") : String(Math.round(n)));
  const lo = i === 0 ? b.min : b.cuts[i - 1]!;
  const hi = i === 4 ? b.max : b.cuts[i]!;
  return i === 0 ? `${f(b.min)} – ${f(hi)}` : `> ${f(lo)} – ${f(hi)}`;
}

/** The laws with the highest values, for the ranked list. */
export function topLaws(values: Map<string, number>, k: number, uids?: Set<string>): [string, number][] {
  return [...values.entries()].filter(([u]) => !uids || uids.has(u)).sort((a, b) => b[1] - a[1] || (a[0] < b[0] ? -1 : 1)).slice(0, k);
}

export const formatMetric = (v: number, digits: number): string => (digits ? v.toFixed(digits) : String(Math.round(v)));

export interface FoldMetric {
  /** Median of the bins of the laws that have a value, or null when none has. */
  bin: number | null;
  withValue: number;
  without: number;
}

/** The colour of a "+N" fold cell: the median bin of the laws inside it (the lower middle for an even count). */
export function foldMetric(members: string[], values: Map<string, number>, b: Binning): FoldMetric {
  const bins: number[] = [];
  for (const u of members) {
    const v = values.get(u);
    if (v !== undefined) bins.push(binOf(b, v));
  }
  bins.sort((x, y) => x - y);
  return { bin: bins.length ? bins[Math.floor((bins.length - 1) / 2)]! : null, withValue: bins.length, without: members.length - bins.length };
}
