// SPDX-License-Identifier: Apache-2.0
// Reader views (RV1-RV3): the article reading bundle (re/bundles), the per-actor obligation sheet (re/obligations) and the
// amendment impact panel (re/impact), read from the analyses tree (export.md §9). Pure functions; no DOM.
// The exported files carry no statute text: text is taken from the pinned corpus by uid, and everything derived here is
// a reading aid with its source unit, not legal advice.
import type { AnalysisFiles, ImpactRecord } from "./ego";
import { absolute, loadImpact } from "./ego";
import { articleOf, lawOf, unitLabel } from "./uid";

// ---- reading bundle (RE1) ---------------------------------------------------------------------------------------

export interface BundleTarget {
  uid: string;
  law: string;
  deleted?: boolean;
  later_text?: boolean;
  text_truncated?: boolean;
}
export interface Substitution {
  from: string;
  to: string;
  rule_based?: boolean;
}
export interface MutatisItem {
  unit: string;
  status?: string;
  rule?: string;
  negated?: boolean;
  targets?: BundleTarget[];
  targets_omitted?: number;
  substitutions?: Substitution[];
  uncertain?: boolean;
  why?: string;
}
export interface TermUse {
  term: string;
  form: string;
  defined_in: string;
  units?: string[];
  uncertain?: boolean;
  why?: string;
  borrows?: boolean;
}
export interface LowerArticles {
  depth?: number;
  law: string;
  units: string[];
}
export interface LowerRule {
  dst: string;
  level?: string;
  unit?: string;
  instrument?: string;
  what?: string;
  link?: string;
  target_kind?: string;
  uncertain?: boolean;
}
export interface UpperRef {
  law: string;
  units?: string[];
  kind?: string;
}
export interface Mention {
  block?: number;
  promulgation?: string;
  label?: string;
  transitional?: { applies_old?: boolean };
  uncertain?: boolean;
}
export interface Effective {
  law?: string;
  promulgated?: string;
  effective?: string;
  status?: string;
  later_text?: boolean;
  pending_change_listed?: boolean;
  reference_date?: string;
  mentions?: Mention[];
  latest_buchik?: { promulgation?: string };
  n_buchik_blocks?: number;
}
export interface Decision {
  kind: string;
  decided?: string;
  case_no?: string;
  part?: string;
  legislative_action?: string;
  action_date?: string;
  source?: string;
}
export interface ReadBundle {
  uid: string;
  in_force?: boolean;
  later_text?: boolean;
  mutatis?: MutatisItem[];
  terms?: { used?: TermUse[]; defines?: TermUse[] };
  delegation?: { delegates?: LowerRule[]; lower_articles?: LowerArticles[]; admrule?: LowerRule[]; ordinance?: LowerRule[]; upper?: UpperRef[] };
  effective?: Effective;
  decisions?: Decision[];
  truncated?: string[];
  /** Optional Lean-to-Korean reading, written by another stage; absent means no block. */
  reading_ko?: string;
}
/** The first line of a law in a bundle shard: what is the same on every article of the law. */
export interface BundleHeader {
  law: string;
  effective?: Effective;
  in_force?: boolean;
  later_text?: boolean;
}
export interface Reading {
  header: BundleHeader | null;
  /** An article without any part is absent from the file; it reads as empty. */
  bundle: ReadBundle;
  /** True when the data set has no bundle file for the law at all. */
  missing: boolean;
}

const indexFiles = async (src: AnalysisFiles, kind: string, law: string): Promise<string[] | null> => {
  const index = await src.analysisText(`re/${kind}/index.tsv`);
  if (!index) return null;
  return index.split("\n").slice(1).map((l) => l.split("\t")).filter((r) => r[0] === law && r[1]).map((r) => r[1]!);
};
const shardPath = (f: string) => f.replace(/^\/?(analyses\/)?/, "");

/** The bundle of one article with the law header; reads only the shard(s) of its law. */
export async function loadReading(src: AnalysisFiles, article: string): Promise<Reading> {
  const law = lawOf(article);
  const files = await indexFiles(src, "bundles", law);
  const empty: ReadBundle = { uid: article };
  if (!files || !files.length) return { header: null, bundle: empty, missing: true };
  let header: BundleHeader | null = null;
  let bundle: ReadBundle | null = null;
  const needle = `"uid":"${article}"`;
  const headNeedle = `"law":"${law}"`;
  for (const f of files) {
    const text = await src.analysisText(shardPath(f));
    for (const line of text?.split("\n") ?? []) {
      if (!line) continue;
      if (!header && line.includes('"kind":"law"') && line.includes(headNeedle)) {
        const h = JSON.parse(line) as BundleHeader & { kind: string };
        if (h.kind === "law" && h.law === law) header = h;
      } else if (!bundle && line.includes(needle)) {
        const r = JSON.parse(line) as ReadBundle;
        if (r.uid === article) bundle = absolute(r, article);
      }
    }
  }
  return { header, bundle: bundle ?? empty, missing: false };
}

/** Bundle with the law's header folded in (flags and the dates shared by all articles). */
export function merged(r: Reading): ReadBundle {
  const b = r.bundle;
  const h = r.header;
  const eff: Effective = { ...(h?.effective ?? {}), ...(b.effective ?? {}) };
  return {
    ...b,
    in_force: b.in_force ?? h?.in_force ?? false,
    later_text: b.later_text ?? h?.later_text ?? false,
    effective: Object.keys(eff).length ? eff : undefined,
  };
}

const titleCache = new WeakMap<object, Promise<Map<string, string>>>();
/** `re/titles.tsv`: law, administrative rule and ordinance ids to titles. Empty when the file is absent. */
export function loadTitles(src: AnalysisFiles): Promise<Map<string, string>> {
  let hit = titleCache.get(src);
  if (!hit) {
    hit = src.analysisText("re/titles.tsv").then((text) => {
      const m = new Map<string, string>();
      for (const line of text?.split("\n").slice(1) ?? []) {
        const i = line.indexOf("\t");
        if (i > 0) m.set(line.slice(0, i), line.slice(i + 1));
      }
      return m;
    });
    titleCache.set(src, hit);
  }
  return hit;
}

/** Codes of `why` texts (manifest codes.why); a text that is not a code is kept as it is. */
export const WHY: Record<string, string> = {
  s1: "scope guessed by rule",
  d1: "term filled in from a delegation",
  a1: "no actor of the table in the unit or its parents",
  a2: "relative clause, not a table actor",
  a3: "inherited from the parent unit",
  m1: "no target article found by the rule",
  m2: "a range gave only its end points",
  m3: "several 준용 clauses in one sentence; the rule may have kept only some targets",
};
export const whyText = (code: string | undefined): string => (code ? WHY[code] ?? code : "");

// ---- 준용 expansion ---------------------------------------------------------------------------------------------

export interface Piece {
  text: string;
  /** Set on a piece that the substitution rule produced; `from` is what the text said. */
  sub?: Substitution;
}

/** Applies the "A는 B로 본다" substitutions of a 준용 to the text of a target. Rule-based: every replaced piece is marked. */
export function applySubstitutions(text: string, subs: Substitution[] | undefined): Piece[] {
  let pieces: Piece[] = [{ text }];
  for (const s of subs ?? []) {
    if (!s.from || s.from === s.to) continue;
    const next: Piece[] = [];
    for (const p of pieces) {
      if (p.sub) {
        next.push(p);
        continue;
      }
      const parts = p.text.split(s.from);
      parts.forEach((part, i) => {
        if (part) next.push({ text: part });
        if (i < parts.length - 1) next.push({ text: s.to, sub: s });
      });
    }
    pieces = next;
  }
  return pieces.length ? pieces : [{ text }];
}

/** Number of pieces that a substitution changed. */
export const changedPieces = (p: Piece[]): number => p.filter((x) => x.sub).length;

// ---- terms ------------------------------------------------------------------------------------------------------

export interface TermPiece {
  text: string;
  /** Index of the term in the list given to `termPieces`. */
  term?: number;
}

/** Splits a text at the terms that occur in it (longest first, first occurrence of each position wins). */
export function termPieces(text: string, terms: string[]): TermPiece[] {
  const order = terms.map((t, i) => ({ t, i })).filter((x) => x.t).sort((a, b) => b.t.length - a.t.length || a.i - b.i);
  const out: TermPiece[] = [];
  let at = 0;
  while (at < text.length) {
    let best: { start: number; t: string; i: number } | null = null;
    for (const o of order) {
      const start = text.indexOf(o.t, at);
      if (start >= 0 && (!best || start < best.start)) best = { start, t: o.t, i: o.i };
    }
    if (!best) break;
    if (best.start > at) out.push({ text: text.slice(at, best.start) });
    out.push({ text: best.t, term: best.i });
    at = best.start + best.t.length;
  }
  if (at < text.length) out.push({ text: text.slice(at) });
  return out.length ? out : [{ text }];
}

// ---- delegation chain -------------------------------------------------------------------------------------------

export interface ChainStep {
  /** statute (this article) -> decree (시행령 level) -> rule (시행규칙 level) -> admrule -> ordinance. */
  level: "upper" | "statute" | "decree" | "rule" | "admrule" | "ordinance" | "unresolved";
  /** Article uid to open, a law uid, an administrative rule or an ordinance id. */
  id: string;
  /** Units of the delegating (or delegated) side that carry the link. */
  units: string[];
  note?: string;
  uncertain?: boolean;
}

/** Article uids of a list of unit uids, in first-seen order. */
export const articlesOfUnits = (units: string[]): string[] => [...new Set(units.map((u) => articleOf(u) ?? u))];

/** The chain from the statute article down, as flat steps in reading order; links go to the ids that are given. */
export function delegationChain(b: ReadBundle, self: string): ChainStep[] {
  const d = b.delegation ?? {};
  const out: ChainStep[] = [];
  for (const u of d.upper ?? []) {
    for (const a of articlesOfUnits(u.units ?? [])) out.push({ level: "upper", id: a, units: (u.units ?? []).filter((x) => articleOf(x) === a), note: u.kind });
  }
  out.push({ level: "statute", id: self, units: [] });
  for (const x of d.delegates ?? []) {
    out.push({ level: "unresolved" === x.level ? "unresolved" : "decree", id: x.dst, units: x.unit ? [x.unit] : [], note: [x.instrument, x.what].filter(Boolean).join(" · "), uncertain: x.uncertain });
  }
  for (const l of d.lower_articles ?? []) {
    for (const a of articlesOfUnits(l.units)) out.push({ level: (l.depth ?? 1) >= 2 ? "rule" : "decree", id: a, units: l.units.filter((u) => articleOf(u) === a) });
  }
  for (const x of d.admrule ?? []) out.push({ level: "admrule", id: x.dst, units: x.unit ? [x.unit] : [], note: [x.target_kind, x.link].filter(Boolean).join(" · "), uncertain: x.uncertain });
  for (const x of d.ordinance ?? []) out.push({ level: "ordinance", id: x.dst, units: x.unit ? [x.unit] : [], note: x.link, uncertain: x.uncertain });
  return out;
}

// ---- impact (RE3) -----------------------------------------------------------------------------------------------

export interface ImpactEntry {
  article: string;
  kind: string;
  via: string[];
  srcUnits: string[];
  targetUnits: string[];
}
export interface ImpactLower {
  kind: string;
  level: string;
  unit: string;
  instrument: string;
  dst: string;
  via: string;
  link: string;
  targetKind: string;
  uncertain: boolean;
}
export interface ImpactSummary {
  reverseRefs: ImpactEntry[];
  mutatisDependents: ImpactEntry[];
  lowerArticles: ImpactEntry[];
  lower: ImpactLower[];
  bodies: string[];
  counts: { depth: number; all: number; later: number }[];
  truncated: boolean;
  later: boolean;
  deleted: boolean;
}

const str = (v: unknown): string => (typeof v === "string" ? v : "");
export function summariseImpact(r: ImpactRecord | null): ImpactSummary {
  const a: ImpactEntry[] = (r?.a ?? []).map((e) => ({ article: e[0], kind: e[1], via: e[2] ?? [], srcUnits: e[3] ?? [], targetUnits: e[4] ?? [] }));
  const raw = r as (ImpactRecord & { d?: boolean; l?: boolean; t?: boolean }) | null;
  return {
    reverseRefs: a.filter((e) => e.kind === "ref"),
    mutatisDependents: a.filter((e) => e.kind === "mutatis"),
    lowerArticles: a.filter((e) => e.kind === "basis"),
    lower: (r?.lw ?? []).map((x) => ({
      kind: str(x[0]), level: str(x[1]), unit: str(x[2]), instrument: str(x[3]), dst: str(x[4]), via: str(x[5]), link: str(x[6]),
      targetKind: str(x[7]), uncertain: x[8] === true,
    })),
    bodies: (r?.b ?? []).map((x) => (typeof x === "string" ? x : str((x as { name?: string; body?: string })?.name ?? (x as { body?: string })?.body))).filter(Boolean),
    counts: Object.entries(r?.c ?? {}).map(([d, v]) => ({ depth: Number(d), all: v.all, later: v.later })).sort((x, y) => x.depth - y.depth),
    truncated: !!raw?.t,
    later: !!raw?.l,
    deleted: !!raw?.d,
  };
}
export { loadImpact };

// ---- obligation sheet (RE2) -------------------------------------------------------------------------------------

export interface Filing {
  noun: string;
  kind?: string;
}
export interface Deadline {
  amount?: number | null;
  unit?: string | null;
  phrase?: string;
  open_texture?: boolean;
}
export interface FormRef {
  form?: string;
  unit: string;
  law?: string;
  where?: string;
}
export interface Sanction {
  unit: string;
  category?: string;
  sorts?: string[];
  max_won?: number;
  max_prison_months?: number;
  mandatory?: boolean;
  imposer?: string;
  rule?: string;
  match?: string;
  uncertain?: boolean;
}
export interface DutyItem {
  unit: string;
  actor: string;
  actor_class?: string;
  actor_group?: string;
  filings?: Filing[];
  to?: string[];
  deadline?: Deadline[];
  forms?: FormRef[];
  sanctions?: Sanction[];
  uncertain?: boolean;
  why?: string;
}
export interface ActorSheet {
  actor: string;
  class: string;
  n: number;
  n_uncertain?: number;
  items: DutyItem[];
}
export interface ObligationSheet {
  law: string;
  title?: string;
  kind?: string;
  effective?: string;
  later_text?: boolean;
  n_items?: number;
  actors?: ActorSheet[];
}

/** The obligation sheet of a law, or null when the data set has none for it. */
export async function loadObligations(src: AnalysisFiles, law: string): Promise<ObligationSheet | null> {
  const files = await indexFiles(src, "obligations", law);
  if (!files) return null;
  const needle = `"law":"${law}"`;
  for (const f of files) {
    const text = await src.analysisText(shardPath(f));
    for (const line of text?.split("\n") ?? []) {
      if (!line.includes(needle)) continue;
      const rec = JSON.parse(line) as ObligationSheet;
      if (rec.law === law) return absolute(rec, law);
    }
  }
  return null;
}

export const deadlineText = (d: Deadline): string => d.phrase ?? (d.amount != null ? `${d.amount} ${d.unit ?? ""}`.trim() : "");
export function sanctionText(s: Sanction): string {
  const bits = [s.category ?? "?"];
  if (s.max_prison_months) bits.push(`징역 ${s.max_prison_months}개월 이하`);
  if (s.max_won) bits.push(`${s.max_won.toLocaleString("en-US")}원 이하`);
  return bits.join(" ") + (s.uncertain || (s.match && s.match !== "exact") ? " (?)" : "");
}
export const formText = (f: FormRef): string => f.form || unitLabel(f.unit);

/** What the run summary says about precision: the ready text of the manifest family, else the counts recorded with the run. */
export interface PrecisionNote {
  text: string;
  counts?: { correct: number; partly: number; wrong: number; judged: number };
}
export function obligationPrecision(manifestText: string | null): PrecisionNote | null {
  if (!manifestText) return null;
  try {
    const fam = (JSON.parse(manifestText) as { families?: Record<string, { precision_label?: { text?: string }; precision?: { lane?: Record<string, unknown> | null } }> }).families ?? {};
    const f = fam["reader_obligations"] ?? fam["re_obligations"] ?? fam["obligations"];
    const lane = f?.precision?.lane as { correct?: number; partly?: number; wrong?: number; judged?: number; n?: number } | null | undefined;
    const counts = lane && typeof lane.correct === "number"
      ? { correct: lane.correct, partly: lane.partly ?? 0, wrong: lane.wrong ?? 0, judged: lane.judged ?? lane.n ?? lane.correct + (lane.partly ?? 0) + (lane.wrong ?? 0) }
      : undefined;
    const text = f?.precision_label?.text ?? "";
    return text || counts ? { text, counts } : null;
  } catch {
    return null;
  }
}

const csvCell = (v: string): string => (/[",\r\n]/.test(v) ? `"${v.replace(/"/g, '""')}"` : v);
const mdCell = (v: string): string => v.replace(/\|/g, "\\|").replace(/\r?\n/g, " ");

const itemCells = (it: DutyItem, titles: Map<string, string>) => ({
  unit: it.unit,
  where: unitLabel(it.unit),
  filing: (it.filings ?? []).map((f) => f.noun).join(", "),
  to: (it.to ?? []).join(", "),
  deadline: (it.deadline ?? []).map(deadlineText).filter(Boolean).join(", "),
  form: (it.forms ?? []).slice(0, 3).map((f) => formText(f) + (f.law && titles.get(f.law) ? ` (${titles.get(f.law)})` : "")).join(", "),
  sanction: (it.sanctions ?? []).slice(0, 2).map((s) => `${sanctionText(s)} [${unitLabel(s.unit)}]`).join("; "),
  review: it.uncertain ? whyText(it.why) || "uncertain" : "",
});

export const REVIEW_AID = "Review aid, not legal advice. Rule-based reading of the statute text; rows marked (?) are uncertain. Check every row against the article it points to.";

export function sheetMarkdown(sh: ObligationSheet, opts: { titles?: Map<string, string>; actor?: string | null; precision?: string } = {}): string {
  const titles = opts.titles ?? new Map();
  const L = [`# ${sh.title ?? sh.law} - obligation sheet`, "", `> ${REVIEW_AID}`];
  if (opts.precision) L.push(`> ${opts.precision}`);
  L.push("", `Law ${sh.law}${sh.effective ? `, effective ${sh.effective}` : ""}${sh.later_text ? " (later text: not yet in force at the reference date)" : ""}.`);
  for (const a of sh.actors ?? []) {
    if (opts.actor && a.actor !== opts.actor) continue;
    L.push("", `## ${a.actor} (${a.class}; ${a.n} duties${a.n_uncertain ? `, ${a.n_uncertain} uncertain` : ""})`, "",
      "| article unit | filing | to | deadline | form | sanction for breach | review |", "|---|---|---|---|---|---|---|");
    for (const it of a.items) {
      const c = itemCells(it, titles);
      L.push(`| ${[`${c.where} \`${c.unit}\`${it.uncertain ? " (?)" : ""}`, c.filing, c.to, c.deadline, c.form, c.sanction, c.review].map((x, i) => (i === 0 ? x : mdCell(x))).join(" | ")} |`);
    }
  }
  return L.join("\n") + "\n";
}

export function sheetCsv(sh: ObligationSheet, opts: { titles?: Map<string, string>; actor?: string | null } = {}): string {
  const titles = opts.titles ?? new Map();
  const rows: string[][] = [["law", "actor", "actor_class", "unit", "article_unit", "filing", "to", "deadline", "form", "sanction", "uncertain", "review_note"]];
  for (const a of sh.actors ?? []) {
    if (opts.actor && a.actor !== opts.actor) continue;
    for (const it of a.items) {
      const c = itemCells(it, titles);
      rows.push([sh.law, a.actor, a.class, c.unit, c.where, c.filing, c.to, c.deadline, c.form, c.sanction, it.uncertain ? "yes" : "", c.review]);
    }
  }
  return "﻿" + rows.map((r) => r.map(csvCell).join(",")).join("\r\n") + "\r\n";
}
