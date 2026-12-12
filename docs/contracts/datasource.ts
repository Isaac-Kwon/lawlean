/**
 * Viewer DataSource contract (v1).
 *
 * One viewer codebase reads data through this interface. StaticSource reads the export tree of export.md over
 * HTTP (lawlean-data); DaemonSource reads the same tree from the local daemon (/v1/dataset) and adds run
 * control. Record types keep the field names of the files (schemas/export.v1.json, schemas/run.v1.json,
 * schemas/stage.v1.json, daemon-openapi.yaml), so no mapping layer is needed.
 *
 * Conventions: methods are async; a missing law, article or symbol resolves to null (or an empty list);
 * other failures reject with DataSourceError. Lists keep the order of export.md §3 unless stated otherwise.
 */

export type Uid = string; // "L011357.A15.P1.I1"
export type LawUid = string; // "L011357"
export type RunId = string;

export class DataSourceError extends Error {
  constructor(
    readonly code: "network" | "not_found" | "bad_data" | "unsupported" | "query_error" | "forbidden" | "conflict",
    message: string,
  ) {
    super(message);
  }
}

// ---- dataset ----------------------------------------------------------------------------------------------

export interface DatasetInfo {
  schema: "lawlean.export/v1";
  corpus_pins: { name: string; commit: string }[];
  source_runs: { stage: string; run_id: RunId }[];
  counts: Record<string, number>;
}

export interface LawSummary {
  law_uid: LawUid;
  law_id: string;
  mst: number | null;
  title: string;
  kind: string;
  ministries: string[];
  status: string;
  promulgated: string | null; // YYYY-MM-DD
  effective: string | null;
  parent_uid: LawUid | null;
  n_articles: number;
  has_sym: boolean;
  has_lean: boolean;
}

export interface LawFilter {
  q?: string; // substring of the title, spaces ignored
  kinds?: string[];
  ministry?: string;
  hasSym?: boolean;
  offset?: number;
  limit?: number;
}

export interface Page<T> {
  items: T[];
  total: number;
}

// ---- law tree and article ---------------------------------------------------------------------------------

export type UnitKind = "article" | "paragraph" | "item" | "subitem";

export interface Unit {
  uid: Uid;
  parent: Uid;
  kind: UnitKind;
  label_ko: string;
  title: string;
  text: string;
  deleted: boolean;
  tags: string[];
  path: Record<string, string> | null; // articles only, e.g. {"장": "제3장 …"}
}

export interface UnitNode extends Unit {
  children: UnitNode[];
}

export interface Division {
  level: string;
  label: string;
  name: string;
}

export interface TreeNode {
  /** "law", a division level ("편", "장", "절", "관") or "article". */
  level: string;
  label: string;
  name: string;
  uid?: Uid; // articles and the root
  deleted?: boolean;
  children: TreeNode[];
}

export interface LawTree {
  law: LawSummary;
  divisions: Division[];
  root: TreeNode;
}

export interface Ref {
  src: Uid;
  kind: "ref" | "delegation" | "mutatis" | "attachment";
  surface: string;
  via: string;
  dst?: Uid;
  dst_law?: LawUid | null;
  to?: string;
  law_name?: string | null;
  ambiguous?: boolean;
  dst_missing?: boolean;
  range_end?: boolean;
  negated?: boolean;
}

export interface Article {
  law: LawSummary;
  article: UnitNode;
  cites: Ref[]; // src inside this article
  citedBy: Ref[]; // dst inside this article
  delegations: Ref[]; // the delegation edges among cites
  prev: Uid | null;
  next: Uid | null;
}

// ---- norms ------------------------------------------------------------------------------------------------

export interface Slot {
  slot: string; // "N1"
  unit: Uid;
  hint?: string;
  /** [start, end) in Unicode code points of the unit text; null when not located. */
  span: [number, number] | null;
}

export interface Norm {
  id: string;
  src: Uid;
  slot: string;
  kind: string;
  vars: string[];
  subject?: string;
  cond?: string;
  act?: string;
  exempt?: string;
  alt?: string;
  overrides?: string[];
  tgt?: string;
  tgt_class?: string;
  obj?: string;
  obj_class?: string;
  axes?: Record<string, string>;
  note?: string;
}

export interface Sanction {
  id: string;
  src: Uid;
  sort: string;
  [key: string]: unknown;
}

export interface Deeming {
  id: string;
  src: Uid;
  as: string;
  who: string;
  [key: string]: unknown;
}

export type SymbolKind = "prim" | "def" | "delegated" | "ot" | "timely" | "measure" | "ext";

export interface SymbolInfo {
  group: LawUid;
  name: string;
  kind: SymbolKind;
  arity: number;
  src: Uid;
  params?: string[];
  def?: string;
  gloss?: string;
  phrase?: string;
}

export interface ArticleNorms {
  article: Uid;
  ok: boolean;
  run_id: RunId;
  model: string;
  errors?: string[];
  slots: Slot[];
  norms: Norm[];
  sanctions: Sanction[];
  deemings: Deeming[];
  skipped: { slot: string; reason: string }[];
  vocab: SymbolInfo[]; // symbols used by these records
}

// ---- Lean -------------------------------------------------------------------------------------------------

export type LeanVariant = "pure" | "human";

export interface LeanDecl {
  name: string;
  article: Uid;
  norm_id?: string;
  /** 1-based inclusive line numbers inside `code`. */
  startLine: number;
  endLine: number;
  code: string;
}

export interface ArticleLean {
  article: Uid;
  variant: LeanVariant;
  decls: LeanDecl[];
  conversion: { term: string; ident: string }[]; // "<<term>>" <-> identifier
}

// ---- terms and symbols ------------------------------------------------------------------------------------

export interface TermSummary {
  term_id: string; // "L011357#정보주체"
  term: string;
  law_uid: LawUid;
  defined_in: Uid;
  form: "main" | "abbr" | "delegation_fill";
  scope: string;
  n_uses: number;
}

export interface TermUsages {
  term: TermSummary;
  definitionText: string | null;
  uses: { src: Uid; lawTitle: string }[];
}

export interface SymbolSummary {
  group: LawUid;
  name: string;
  kind: SymbolKind;
  arity: number;
  src: Uid;
  n_articles: number;
}

/** A word -> the Lean symbols linked to it -> the articles each came from. */
export interface WordUsages {
  word: string;
  terms: TermSummary[];
  symbols: (SymbolSummary & { uses: { article: Uid; owner: string }[] })[];
}

// ---- statistics -------------------------------------------------------------------------------------------

export type SqlValue = string | number | boolean | null;

export interface StatsQuery {
  /** One SELECT over the public tables of export.md §7, with ? placeholders. */
  sql: string;
  params?: SqlValue[];
  limit?: number; // default 1000
}

export interface StatsResult {
  columns: { name: string; type: string }[];
  rows: unknown[][];
  truncated: boolean;
  elapsed_ms: number;
}

/** Loading of the query engine or its data (DuckDB-WASM and Parquet on the web). */
export interface LoadProgress {
  loadedBytes: number;
  totalBytes: number | null;
  label: string;
}

// ---- run control ------------------------------------------------------------------------------------------

export type RunStatus =
  | "queued" | "running" | "waiting_external" | "interrupted" | "succeeded" | "failed" | "cancelled";

export interface Progress {
  done: number;
  total: number | null;
  failed?: number;
  unit?: "law" | "article" | "file" | "row";
  note?: string;
}

export interface StageInfo {
  id: string;
  version: number;
  title: string;
  description?: string;
  status: "current" | "legacy";
  inputs: { artifact: string; required: boolean; from_stage?: string }[];
  params: { type: "object"; properties: Record<string, unknown>; required?: string[] };
  parallel_unit: "none" | "law" | "article";
  resource_class: "cpu" | "io" | "llm" | "lean";
}

export interface RunSummary {
  run_id: RunId;
  stage: string;
  status: RunStatus;
  origin: "executed" | "imported";
  created_at: string;
  ended_at?: string | null;
  current?: boolean;
  model?: string | null;
}

export interface JobRequest {
  stage: string;
  preset?: string;
  params?: Record<string, unknown>;
  inputs?: Record<string, RunId>;
  scope?: { laws?: LawUid[]; articles?: Uid[] };
  priority?: number;
}

export interface Job {
  job_id: string;
  run_id: RunId;
  stage: string;
  status: RunStatus;
  resource_class: "cpu" | "io" | "llm" | "lean";
  created_at: string;
  started_at?: string | null;
  ended_at?: string | null;
  progress?: Progress;
  params?: Record<string, unknown>;
  error?: string | null;
}

export interface Preset {
  name: string;
  stage: string;
  params: Record<string, unknown>;
  description?: string;
}

export type RunEvent =
  | { type: "job"; job: Job }
  | { type: "progress"; job_id: string; progress: Progress }
  | { type: "log"; job_id: string; line: string; stream: string }
  | { type: "run"; run: RunSummary }
  /** State may have been missed (daemon restart or buffer overrun): reload jobs and runs. */
  | { type: "reset" };

export interface RunControl {
  stages(): Promise<StageInfo[]>;
  runs(filter?: { stage?: string; status?: RunStatus; limit?: number }): Promise<RunSummary[]>; // newest first
  jobs(filter?: { status?: RunStatus; limit?: number }): Promise<Job[]>; // newest first
  submit(request: JobRequest): Promise<Job>;
  cancel(jobId: string): Promise<Job>;
  resume(jobId: string): Promise<Job>;
  adopt(stageId: string, runId: RunId): Promise<void>;
  presets(): Promise<Preset[]>;
  savePreset(preset: Preset): Promise<void>;
  deletePreset(name: string): Promise<void>;
  /** Returns the unsubscribe function. Reconnecting is the source's job. */
  subscribe(listener: (event: RunEvent) => void): () => void;
}

// ---- source -----------------------------------------------------------------------------------------------

export interface DataReader {
  info(): Promise<DatasetInfo>;
  listLaws(filter?: LawFilter): Promise<Page<LawSummary>>;
  lawTree(law: LawUid): Promise<LawTree | null>;
  /** Accepts any unit uid inside the article. */
  article(uid: Uid): Promise<Article | null>;
  norms(article: Uid): Promise<ArticleNorms | null>;
  lean(article: Uid, variant: LeanVariant): Promise<ArticleLean | null>;
  findTerms(query: string, options?: { law?: LawUid; limit?: number }): Promise<TermSummary[]>;
  termUsages(termId: string): Promise<TermUsages | null>;
  wordUsages(word: string): Promise<WordUsages>;
  /** Loads the engine on first use and reports progress while doing so. */
  stats(query: StatsQuery, onProgress?: (p: LoadProgress) => void): Promise<StatsResult>;
}

export interface StaticDataSource extends DataReader {
  readonly kind: "static";
  readonly canRun: false;
}

export interface DaemonDataSource extends DataReader {
  readonly kind: "daemon";
  readonly canRun: true;
  readonly run: RunControl;
}

/** Narrow on `canRun` before using `run`. */
export type DataSource = StaticDataSource | DaemonDataSource;
