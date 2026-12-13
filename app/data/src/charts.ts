// SPDX-License-Identifier: Apache-2.0
// Charts (PV3): complexity trends by year split by in-force status, and the style-rule heatmap per ministry.
// Pure functions over the PA tables (export.md §9); the penalty scatter waits on review and has no data here.
import { parseTsv } from "./parse";

// ---- complexity trend ---------------------------------------------------------------------------------------------

export interface TrendMetric {
  column: string;
  /** English label (also the i18n key). */
  label: string;
  digits: number;
}

export const TREND_METRICS: TrendMetric[] = [
  { column: "max_sentence_len_mean", label: "Longest sentence of an article (mean)", digits: 1 },
  { column: "max_sentence_len_p90", label: "Longest sentence of an article (90th percentile)", digits: 0 },
  { column: "mean_sentence_len_mean", label: "Sentence length (mean)", digits: 1 },
  { column: "max_depth_mean", label: "Nesting depth (mean)", digits: 2 },
  { column: "dampi_mean", label: "Provisos per article (mean)", digits: 3 },
  { column: "igyeongu_mean", label: "이 경우 clauses per article (mean)", digits: 3 },
  { column: "paren_depth_mean", label: "Parenthesis depth (mean)", digits: 2 },
  { column: "branch_share", label: "Share of 가지 articles", digits: 3 },
  { column: "deleted_shell_share", label: "Share of deleted articles", digits: 3 },
];

export const FORCES = ["in_force", "not_yet_in_force"] as const;
export type Force = (typeof FORCES)[number];

export interface TrendPoint {
  year: number;
  laws: number;
  articles: number;
  value: number;
}

/** Points of one column per in-force status, by year; years without a row are absent. */
export function parseTrend(text: string, column: string): Record<Force, TrendPoint[]> {
  const out: Record<Force, TrendPoint[]> = { in_force: [], not_yet_in_force: [] };
  for (const r of parseTsv(text, "trend_by_year.tsv")) {
    const force = r.force as Force;
    const year = Number(r.key);
    const value = Number(r[column]);
    if (!(force in out) || !Number.isFinite(year) || r[column] === undefined || r[column] === "" || !Number.isFinite(value)) continue;
    out[force].push({ year, laws: Number(r.n_laws) || 0, articles: Number(r.n_articles) || 0, value });
  }
  for (const f of FORCES) out[f].sort((a, b) => a.year - b.year);
  return out;
}

/** Round axis ticks covering [lo, hi]. */
export function niceTicks(lo: number, hi: number, count = 5): number[] {
  if (!(hi > lo)) return [lo];
  const raw = (hi - lo) / count;
  const mag = 10 ** Math.floor(Math.log10(raw));
  const step = ([1, 2, 5, 10].find((m) => m * mag >= raw) ?? 10) * mag;
  const ticks: number[] = [];
  const first = Math.floor(lo / step + 1e-9);
  for (let k = first; ; k++) {
    ticks.push(Math.round(k * step * 1e9) / 1e9);
    if (k * step >= hi - step * 1e-9) break;
  }
  return ticks;
}

// ---- style-rule heatmap -------------------------------------------------------------------------------------------

export interface StyleRule {
  id: string;
  label: string;
}

export interface StyleRow {
  ministry: string;
  laws: number;
  /** Per rule id: laws with at least one hit, and all hits. */
  lawsWith: Record<string, number>;
  hits: Record<string, number>;
}

export type StyleMode = "share" | "per_law";

export function parseRules(text: string): StyleRule[] {
  return parseTsv(text, "rule_counts.tsv").map((r) => ({ id: r.id!, label: r.label! }));
}

/** Per ministry and rule from `law_metrics.style.tsv` (columns `n_S01` …); not-yet-effective laws only when asked. */
export function parseStyle(text: string, includeNotYet: boolean): { rules: string[]; rows: StyleRow[] } {
  const table = parseTsv(text, "law_metrics.style.tsv");
  const rules = table.length ? Object.keys(table[0]!).filter((k) => /^n_S\d+$/.test(k)).map((k) => k.slice(2)) : [];
  const by = new Map<string, StyleRow>();
  for (const r of table) {
    if (!includeNotYet && r.force !== "in_force") continue;
    const m = r.ministry || "(none)";
    const row = by.get(m) ?? { ministry: m, laws: 0, lawsWith: Object.fromEntries(rules.map((k) => [k, 0])), hits: Object.fromEntries(rules.map((k) => [k, 0])) };
    row.laws++;
    for (const k of rules) {
      const n = Number(r["n_" + k]) || 0;
      if (n > 0) row.lawsWith[k]!++;
      row.hits[k]! += n;
    }
    by.set(m, row);
  }
  return { rules, rows: [...by.values()].sort((a, b) => b.laws - a.laws || (a.ministry < b.ministry ? -1 : 1)) };
}

export const styleValue = (row: StyleRow, rule: string, mode: StyleMode): number =>
  row.laws ? (mode === "share" ? row.lawsWith[rule]! : row.hits[rule]!) / row.laws : 0;

/** Five equal-count bins over the positive values (bin 0 is zero); cuts are the upper bounds of bins 0 to 3. */
export function heatBins(values: number[]): number[] {
  const pos = values.filter((v) => v > 0).sort((a, b) => a - b);
  if (!pos.length) return [0, 0, 0, 0];
  return [0.25, 0.5, 0.75].map((q) => pos[Math.min(pos.length - 1, Math.floor(q * pos.length))]!).reduce<number[]>((a, c) => [...a, c], [0]);
}

/** Bin 0 to 4 of a value: 0 for zero, then by the cuts (`heatBins`). */
export function heatBin(cuts: number[], v: number): number {
  if (v <= 0) return 0;
  let b = 1;
  for (const c of cuts.slice(1)) if (v > c) b++;
  return Math.min(b, 4);
}
