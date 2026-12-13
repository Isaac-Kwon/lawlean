// SPDX-License-Identifier: Apache-2.0
// Where a shown item came from (export.md §8). The data's records are the only source: a fact they do not carry is
// `null`, which the dialog writes as "not recorded". What the browser itself computes is labelled as such.
import type {
  ArticleNorms, LawFacts, LeanDecl, LeanVariant, Lineage, Provenance, Ref, RuleRecord, SymbolInfo, TermSummary,
} from "./contract";
import type { Source } from "./source";
import { lawOf, within } from "./uid";

export type Method = "rule" | "model" | "api" | "file" | "browser" | "unknown";

export interface Origin {
  method: Method;
  /** For "model": the recorded id, "" when the data does not record it. For "api": what the API said. */
  detail?: string;
}

export const RULE: Origin = { method: "rule" };
export const BROWSER: Origin = { method: "browser" };
export const UNKNOWN: Origin = { method: "unknown" };

/** A norm record. Data sets without provenance name only the model, often not even that. */
export function recordOrigin(record: { method?: string; model?: string } | null | undefined): Origin {
  if (!record) return UNKNOWN;
  if (record.method === "file" || record.model === "manual") return { method: "file" };
  if (record.model) return { method: "model", detail: record.model };
  return record.method === "model" ? { method: "model", detail: "" } : UNKNOWN;
}

const modelList = (value: unknown): string => (Array.isArray(value) ? value.join(", ") : typeof value === "string" ? value : "");

export function symbolOrigin(symbol: SymbolInfo, record: ArticleNorms | null, prov: Provenance | null): Origin {
  if (symbol.origin === "model") return recordOrigin(record ?? { method: "model", model: modelList(prov?.activities.sym_model?.model) });
  if (!symbol.origin) return UNKNOWN;
  const activity = prov?.activities[symbol.origin];
  return activity?.method === "model" ? { method: "model", detail: modelList(activity.model) } : UNKNOWN;
}

// ---- chains -----------------------------------------------------------------------------------------------

export interface Step {
  id: string;
  title: string;
  /** null when the data does not record this step at all. */
  method: string | null;
  name: string | null;
  runId: string | null;
  commit: string | null;
  facts: [string, unknown][];
}

export const STEP_TITLES: Record<string, string> = {
  corpus: "Source text", parse: "Statute parser", graph: "Reference parser", api_refs: "law.go.kr comparison",
  api_network: "law.go.kr citation network", clauses: "Clause split", slots: "Clause slots",
  sym_document: "Sym document file", sym_model: "Model request", sym_recovery: "Batch recovery",
  sym_check: "Validator and repair", gate: "Coverage gate", grounding: "Term grounding check",
  citations: "Citation coverage check", lean: "Lean code generator", lean_compile: "Lean compile",
  rules: "Rule-based extraction", export: "Exporter", base_vocab: "Shared word list",
  hand_lexicon: "Example lexicon", browser: "This browser",
};

/** The steps shown for a data set without provenance.json, all of them as far as not recorded. */
const DEFAULT_CHAINS: Record<string, string[]> = {
  ref: ["corpus", "parse", "graph", "export"], delegation: ["corpus", "parse", "graph", "export"],
  term: ["corpus", "parse", "graph", "export"], clause: ["corpus", "parse", "clauses", "export"],
  sym: ["corpus", "parse", "slots", "sym_model", "sym_check", "export"],
  lean: ["corpus", "parse", "slots", "sym_model", "sym_check", "lean", "lean_compile", "export"],
  rule: ["corpus", "parse", "rules", "export"], analysis: ["corpus", "parse", "graph", "export"],
};

type Facts = Record<string, [string, unknown][]>;

const COMMON = new Set(["method", "name", "run_id", "code_commit"]);

export function steps(prov: Provenance | null, kind: string, facts: Facts, extra: string[] = []): Step[] {
  const chain = prov?.chains[kind] ?? DEFAULT_CHAINS[kind] ?? DEFAULT_CHAINS[kind.split(":")[0]!] ?? [];
  return [...chain, ...extra].map((id) => {
    const activity = prov?.activities[id];
    const own = Object.entries(activity ?? {}).filter(([k]) => !COMMON.has(k));
    return {
      id, title: STEP_TITLES[id] ?? (id.startsWith("analysis:") ? "Rule analysis" : id),
      method: id === "browser" ? "browser" : (activity?.method ?? null), name: activity?.name ?? null,
      runId: activity?.run_id ?? null, commit: activity?.code_commit ?? null, facts: [...own, ...(facts[id] ?? [])],
    };
  });
}

// ---- subjects ---------------------------------------------------------------------------------------------

export type SymKind = "record" | "norm" | "sanction" | "deeming" | "skipped";

export type Subject =
  | { type: "ref"; edge: Ref }
  | { type: "sym"; kind: SymKind; record: ArticleNorms; item?: { id?: string; src?: string; slot?: string } }
  | { type: "symbol"; symbol: SymbolInfo; record?: ArticleNorms | null }
  | { type: "lean"; decl: LeanDecl; variant: LeanVariant; record: ArticleNorms | null }
  | { type: "term"; term: TermSummary }
  | { type: "clause"; unit: string; clause?: number }
  | { type: "analysis"; record: Record<string, unknown> & { kind: string; unit: string } }
  | { type: "rule"; record: RuleRecord };

const NOT_CHECKED = "not checked";

async function corpus(source: Source, unit: string): Promise<[string, unknown][]> {
  const facts: LawFacts | null = await source.lawFacts(lawOf(unit));
  return [["source unit", unit], ["MST", facts?.mst ?? null], ["corpus file", facts?.source.file ?? null]];
}

function ruleFacts(records: RuleRecord[] | null, unit: string): [string, unknown][] {
  if (!records) return [["rule-made counterpart", null]];
  const mine = records.filter((r) => within(r.unit, unit) || within(unit, r.unit));
  if (!mine.length) return [["rule-made counterpart", "none for this unit"]];
  return mine.map((r) => [r.type === "sanction_difference" ? "difference from the model" : "rule-made counterpart", r]);
}

/** The model side of a norm record: what the request, recovery, validation and checks did to this article. */
async function symFacts(source: Source, record: ArticleNorms, unit: string, slot: string | undefined): Promise<Facts> {
  const [line, rules, base] = await Promise.all([
    source.lineage(record.article), source.ruleRecords(record.article), corpus(source, unit),
  ]);
  const l: Record<string, unknown> = line ?? {};
  const at = record.slots.find((s) => s.slot === slot);
  const pick = (names: string[]): [string, unknown][] => names.map((n) => [n, l[n] ?? null]);
  const gate = l.gate as Record<string, unknown> | null | undefined;
  const grounding = l.grounding as unknown[][] | undefined;
  const citations = l.citations as Record<string, unknown[]> | undefined;
  return {
    corpus: base,
    slots: at ? [["slot", at.slot], ["slot unit", at.unit], ["hint", at.hint ?? null], ["span", at.span]] : [["slots", record.slots.length]],
    sym_document: [["run", record.run_id]],
    sym_model: [["model of this article", (l.model ?? record.model) || null],
      ...pick(["round", "custom_id", "batch", "message", "submitted", "in_tok", "out_tok", "stop", "tries", "answers", "request_errors"])],
    sym_recovery: pick(["mapped"]),
    sym_check: [["accepted", record.ok], ["accepted_by", l.accepted_by ?? null], ...pick(["first_ok", "vocab_dropped", "code_skipped"]),
      ["repair applied to this answer", null], ...(record.ok ? [] : [["errors", record.errors ?? []] as [string, unknown]])],
    gate: gate ? Object.entries(gate) : [["result", line ? NOT_CHECKED : null]],
    grounding: grounding
      ? [["terms not found in the text", grounding.filter((g) => slot === undefined || g[0] === slot)]]
      : [["result", line ? NOT_CHECKED : null]],
    citations: citations ? Object.entries(citations) : [["result", line ? NOT_CHECKED : null]],
    rules: [...ruleFacts(rules, unit), ...(l.rule_fill ? [["rule fill, not applied to the shown record", l.rule_fill] as [string, unknown]] : []),
      ...(l.api_only ? [["cited per law.go.kr, missing in the reference parser", l.api_only] as [string, unknown]] : [])],
    export: [["run of the record", record.run_id]],
  };
}

async function leanFacts(source: Source, subject: Extract<Subject, { type: "lean" }>, prov: Provenance | null): Promise<Facts> {
  const { decl, variant, record } = subject;
  const norm = record?.norms.find((n) => n.id === decl.norm_id);
  const group = (await source.lawFacts(lawOf(decl.article)))?.sym_group ?? lawOf(decl.article);
  const [check, line] = await Promise.all([source.lawFacts(group), source.lineage(decl.article)]);
  const facts: Facts = record ? await symFacts(source, record, norm?.src ?? decl.article, norm?.slot) : { corpus: await corpus(source, decl.article) };
  facts.lean = [["declaration", decl.name], ["norm", decl.norm_id ?? null], ["variant", variant],
    ["file", `${decl.file}:${decl.startLine}-${decl.endLine}`],
    ["automatic repairs", decl.fixes ?? (prov ? "none recorded" : null)],
    ...(line?.lean_omitted ? [["left out of the Lean of this article", line.lean_omitted] as [string, unknown]] : [])];
  facts.lean_compile = [["sym run group file", check?.lean_check ?? null], ["this exported file", NOT_CHECKED]];
  delete facts.export;
  return facts;
}

/** The chain of one item. Loads what it needs; only called when a badge is opened. */
export async function trace(source: Source, subject: Subject): Promise<Step[]> {
  const prov = await source.provenance();
  switch (subject.type) {
    case "ref": {
      const e = subject.edge;
      const rules = e.kind === "delegation" ? await source.ruleRecords(e.src) : null;
      const confirmed = e.api === "confirmed";
      return steps(prov, e.kind === "delegation" ? "delegation" : "ref", {
        corpus: await corpus(source, e.src),
        graph: [["rule", e.via], ["kind", e.kind], ["span", e.span ?? null], ["target", e.dst ?? e.dst_law ?? e.to ?? null],
          ["ambiguous", e.ambiguous ?? false], ...(e.candidates?.length ? [["candidates", e.candidates] as [string, unknown]] : []),
          ...(e.dst_missing ? [["cited unit that does not exist", e.dst_missing] as [string, unknown]] : [])],
        api_refs: [["result", !confirmed && e.api ? e.api : NOT_CHECKED]],
        api_network: [["result", confirmed ? "confirmed" : NOT_CHECKED]],
        rules: ruleFacts(rules?.filter((r) => r.type.endsWith("delegation")) ?? null, e.src),
      });
    }
    case "sym": {
      const unit = subject.item?.src ?? subject.record.article;
      const slot = subject.item?.slot;
      const facts = await symFacts(source, subject.record, unit, slot);
      if (subject.item?.id) facts.export = [["item", subject.item.id], ...facts.export!];
      return steps(prov, "sym", facts);
    }
    case "symbol": {
      const { symbol } = subject;
      const declared: [string, unknown][] = [["symbol", `${symbol.name}/${symbol.arity}`], ["declared as from", symbol.origin ?? null]];
      if (symbol.origin === "base_vocab" || symbol.origin === "hand_lexicon") {
        return steps(prov, `vocab:${symbol.origin}`, { [symbol.origin]: declared, export: [["symbol group", symbol.group]] });
      }
      const record = subject.record ?? (await source.norms(symbol.src));
      const facts = record ? await symFacts(source, record, symbol.src, undefined) : { corpus: await corpus(source, symbol.src) };
      return steps(prov, "sym", { ...facts, sym_model: [...declared, ...(facts.sym_model ?? [])] });
    }
    case "lean":
      return steps(prov, "lean", await leanFacts(source, subject, prov));
    case "term": {
      const x = subject.term;
      return steps(prov, "term", {
        corpus: await corpus(source, x.defined_in),
        graph: [["term", x.term], ["defined in", x.defined_in], ["form", x.form], ["scope", x.scope]],
      });
    }
    case "clause":
      return steps(prov, "clause", {
        corpus: await corpus(source, subject.unit),
        clauses: subject.clause === undefined ? [] : [["clause", subject.clause]],
      });
    case "analysis": {
      const { kind, unit, quote: _quote, ...rest } = subject.record;
      const chain = steps(prov, `analysis:${kind}`, { corpus: await corpus(source, unit) });
      for (const step of chain) if (step.id.startsWith("analysis:")) step.facts.push(["kind", kind], ...Object.entries(rest));
      return chain;
    }
    case "rule": {
      const { unit, ...rest } = subject.record;
      return steps(prov, "rule", { corpus: await corpus(source, unit), rules: Object.entries(rest) });
    }
  }
}

/** The same chain, ending in what this browser computed from it. */
export async function traceInBrowser(source: Source, subject: Subject, facts: [string, unknown][]): Promise<Step[]> {
  return [...(await trace(source, subject)), ...steps(null, "", { browser: facts }, ["browser"])];
}

// ---- one law ----------------------------------------------------------------------------------------------

export interface LawPartRow {
  part: string;
  origin: Origin;
  count: number;
}

export interface LawParts {
  refs: { kind: string; api?: string }[];
  sym: Pick<ArticleNorms, "article" | "model" | "method" | "norms" | "sanctions" | "deemings" | "skipped">[];
  vocab: Omit<SymbolInfo, "group">[];
  clauses: unknown[];
  notes: unknown[];
  findings: unknown[];
  rules: unknown[];
  decls: { article: string }[];
}

/** How many of a law's shown items each origin made. */
export function lawSummary(x: LawParts, prov: Provenance | null): LawPartRow[] {
  const rows = new Map<string, LawPartRow>();
  const add = (part: string, origin: Origin, count = 1) => {
    if (!count) return;
    const key = `${part}|${origin.method}|${origin.detail ?? ""}`;
    const row = rows.get(key);
    if (row) row.count += count;
    else rows.set(key, { part, origin, count });
  };
  for (const e of x.refs) {
    add(e.kind === "delegation" ? "Delegations" : "References", prov ? RULE : UNKNOWN);
    if (e.api === "confirmed") add("References and delegations confirmed by law.go.kr", { method: "api" });
    else if (e.api) add("References and delegations flagged by law.go.kr", { method: "api" });
  }
  const rule = prov ? RULE : UNKNOWN;
  add("Clause splits", rule, x.clauses.length);
  add("Notes", rule, x.notes.length);
  add("Review candidates", rule, x.findings.length);
  const byArticle = new Map(x.sym.map((r) => [r.article, r]));
  for (const r of x.sym) {
    const origin = recordOrigin(r);
    add("Norms", origin, r.norms.length);
    add("Sanctions", origin, r.sanctions.length);
    add("Deemings", origin, r.deemings.length);
    add("Skipped", origin, r.skipped.length);
  }
  const models = [...new Set(x.sym.map((r) => r.model).filter(Boolean))].join(", ");
  for (const v of x.vocab) {
    add("Symbols", symbolOrigin({ ...v, group: "" }, v.origin === "model" ? ({ method: "model", model: models } as ArticleNorms) : null, prov));
  }
  for (const d of x.decls) {
    add("Lean declarations (code)", rule);
    add("Lean declarations (content)", recordOrigin(byArticle.get(d.article)));
  }
  add("Rule-made records (for comparison)", rule, x.rules.length);
  return [...rows.values()];
}

