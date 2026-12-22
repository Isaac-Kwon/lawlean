// SPDX-License-Identifier: Apache-2.0
// TX4: the "how is this computed" view of a tax chain and the drafter impact of one article.
// The data is `tax/chain.json` of the analyses tree (lawlean/tax/readerview.py). Amounts and rates are shown as the
// extracted tables give them; nothing here computes a tax. Review aid, not tax advice.
import type { AnalysisFiles } from "./ego";
import type { UnitNode } from "./contract";
import { articleOf } from "./uid";

export interface TaxHit {
  uid: string;
  label?: string;
  kind?: string;
  status?: string;
}
export interface TaxOperation {
  id: string;
  unit: string;
  article: string;
  label: string;
  file: string;
  operations: string[];
  operands: string[];
  result: string | null;
  guard?: string | null;
  /** Not in the exported file (statute text is not exported); read it with `unitTexts`. */
  text?: string;
  status?: string;
  confidence?: string;
  cross_status?: boolean;
}
export interface TaxDelegation {
  id: string;
  unit: string;
  article: string;
  phrase?: string;
  delegate?: string;
  context?: string; // not exported, see `text` above
  to_units: string[];
  to_count: number;
  match?: string;
  status?: string;
}
export interface TaxOverlay {
  id: string;
  overlay?: string;
  unit: string;
  article: string;
  label: string;
  file: string;
  heading?: string; // not exported
  status?: string;
}
export interface TaxQuantity {
  id: string;
  korean: string;
  kind?: string;
  stage: string | null;
  law?: string;
  status?: string;
  defined_at: TaxHit[];
  defined_total: number;
  computed_by: TaxOperation[];
  used_in_operations: number;
  delegated: TaxDelegation[];
  tables: string[];
  overlays: TaxOverlay[];
}
export interface TaxRow {
  lower: number | null;
  upper: number | null;
  bracket: string;
  tax: string;
  base: number | null;
  threshold: number | null;
  rate_num: number | null;
  rate_den: number | null;
}
export interface TaxTable {
  id: string;
  unit: string;
  article: string;
  label: string;
  heading?: string; // not exported
  status?: string;
  quantity: string | null;
  rows: TaxRow[];
}
export interface TaxImpactItem {
  article: string;
  direct: { node: string; roles: string[] }[];
  downstream: { node: string; depth: number }[];
  dependents?: { depth: number; n: number; in_chain: number }[];
}
export interface TaxView {
  schema: string;
  notice: string;
  meta: { run?: string; rule_table_sha256?: string; status_filter?: string; files?: { law: string; kind: string; effective: string; status: string }[] };
  stages: string[];
  spine: TaxQuantity[];
  tables: TaxTable[];
  impact: Record<string, TaxImpactItem>;
  counts: Record<string, number>;
}

/** The part of a source that serves article text: the same call the reading view uses. */
export interface ArticleText {
  article(uid: string): Promise<{ article: UnitNode } | null>;
}

/** What the view shows for a unit whose text it reads from the corpus: the unit's own text, cut for a list. */
export interface UnitText {
  text: string;
  title: string;
}

const flat = (n: UnitNode): UnitNode[] => [n, ...n.children.flatMap(flat)];

/**
 * Text and heading of units by uid, read from the corpus the way the reading view reads an article (one request
 * per article). A unit whose text is not in this data set, or is not the pinned text, is left out: the view then
 * shows the article link only. The exported file never carries statute text.
 */
export async function unitTexts(src: ArticleText, uids: Iterable<string>): Promise<Map<string, UnitText>> {
  const out = new Map<string, UnitText>();
  const byArticle = new Map<string, Set<string>>();
  for (const uid of uids) {
    const a = articleOf(uid) ?? uid;
    (byArticle.get(a) ?? byArticle.set(a, new Set()).get(a)!).add(uid);
  }
  await Promise.all(
    [...byArticle].map(async ([a, want]) => {
      const art = await src.article(a).catch(() => null);
      if (!art) return;
      for (const u of flat(art.article)) if (want.has(u.uid) && u.textStatus === "ok") out.set(u.uid, { text: u.text, title: u.title });
    }),
  );
  return out;
}

/** Every unit uid of the view whose text the exported file leaves out. */
export function textUnits(v: TaxView): string[] {
  const s = new Set<string>();
  for (const q of v.spine) {
    for (const o of q.computed_by) s.add(o.unit);
    for (const d of q.delegated) s.add(d.unit);
    for (const o of q.overlays) s.add(o.unit);
  }
  for (const t of v.tables) s.add(t.unit);
  return [...s];
}

/** A line of unit text for a list: whitespace collapsed, cut at `n` characters (code points). */
export function snippet(text: string, n = 300): string {
  const c = [...text.split(/\s+/).filter(Boolean).join(" ")];
  return c.length <= n ? c.join("") : c.slice(0, n - 1).join("") + "…";
}

export const TAX_FILE = "tax/chain.json";

export async function loadTaxView(src: AnalysisFiles): Promise<TaxView | null> {
  const text = await src.analysisText(TAX_FILE);
  if (!text) return null;
  const v = JSON.parse(text) as TaxView;
  return v.schema === "lawlean.tax-view/v1" ? v : null;
}

/** The spine grouped by stage, in the order the stages are listed. */
export function byStage(v: TaxView): { stage: string; items: TaxQuantity[] }[] {
  return v.stages.map((stage) => ({ stage, items: v.spine.filter((q) => q.stage === stage) })).filter((g) => g.items.length);
}

export const quantityOf = (v: TaxView, id: string): TaxQuantity | undefined => v.spine.find((q) => q.id === id);
export const koreanOf = (v: TaxView, id: string): string => quantityOf(v, id)?.korean ?? id;
export const tableOf = (v: TaxView, id: string): TaxTable | undefined => v.tables.find((t) => t.id === id);

/** Quantities that feed `q` (the operands of the operations that compute it), without repeats. */
export function inputsOf(q: TaxQuantity): string[] {
  return [...new Set(q.computed_by.flatMap((o) => o.operands).filter((n) => n !== q.id))];
}

/** Whole won as the table states it (digits grouped), and a spoken form in 억/만 when it is exact. */
export function won(n: number): string {
  return `${n.toLocaleString("en-US")}`;
}
export function wonKo(n: number): string {
  if (!Number.isFinite(n) || n === 0) return n === 0 ? "0" : String(n);
  const eok = Math.floor(n / 1e8);
  const man = Math.floor((n % 1e8) / 1e4);
  const rest = n % 1e4;
  return [eok ? `${eok.toLocaleString("en-US")}억` : "", man ? `${man.toLocaleString("en-US")}만` : "", rest ? `${rest}` : ""].filter(Boolean).join(" ") + "원";
}

/** A rate as the exact fraction and its percent; the percent is exact decimal (integer arithmetic), never rounded. */
export function rateText(num: number | null, den: number | null): string {
  if (num == null || den == null || den === 0) return "";
  let scaled = num * 100;
  let whole = Math.floor(scaled / den);
  let rem = scaled - whole * den;
  let frac = "";
  for (let i = 0; i < 6 && rem !== 0; i++) {
    rem *= 10;
    frac += Math.floor(rem / den);
    rem -= Math.floor(rem / den) * den;
  }
  const pct = frac ? `${whole}.${frac}` : `${whole}`;
  return `${num}/${den} (${rem === 0 ? "" : "~"}${pct}%)`;
}

/** Drafter view of one article: what changes when it changes. Reader impact (RE3) is read separately. */
export interface DrafterImpact {
  article: string;
  direct: { node: string; korean: string; roles: string[] }[];
  downstream: { node: string; korean: string; depth: number }[];
  dependents: { depth: number; n: number; in_chain: number }[];
}
export function impactOf(v: TaxView, uidOrArticle: string): DrafterImpact | null {
  const a = articleOf(uidOrArticle) ?? uidOrArticle;
  const it = v.impact[a];
  if (!it) return null;
  return {
    article: a,
    direct: it.direct.map((d) => ({ ...d, korean: koreanOf(v, d.node) })),
    downstream: it.downstream.map((d) => ({ ...d, korean: koreanOf(v, d.node) })),
    dependents: it.dependents ?? [],
  };
}

/** Articles that hold a chain item, most downstream effect first (ties by article id). */
export function impactIndex(v: TaxView): { article: string; direct: number; downstream: number }[] {
  return Object.values(v.impact)
    .map((i) => ({ article: i.article, direct: i.direct.length, downstream: i.downstream.length }))
    .sort((a, b) => b.downstream - a.downstream || b.direct - a.direct || a.article.localeCompare(b.article));
}

export const TAX_NOTICE = "Review aid, not tax advice. Rule-based reading of the statute text; every item is a candidate to check against the article it points to.";

export function chainMarkdown(v: TaxView, labelOf: (uid: string) => string = (u) => u): string {
  const out = [`# How the chain is computed`, "", `> ${TAX_NOTICE}`, ""];
  for (const g of byStage(v)) {
    out.push(`## ${g.stage}`, "");
    for (const q of g.items) {
      const ins = inputsOf(q).map((n) => koreanOf(v, n));
      out.push(`- **${q.korean}** (${q.defined_at.slice(0, 3).map((h) => labelOf(h.uid)).join(", ") || "-"})${ins.length ? ` <- ${ins.join(", ")}` : ""}`);
      for (const d of q.delegated) out.push(`  - delegated: ${d.phrase ?? ""} ${labelOf(d.unit)} -> ${d.to_units.map(labelOf).join(", ") || "(not resolved)"}`);
    }
    out.push("");
  }
  return out.join("\n");
}
