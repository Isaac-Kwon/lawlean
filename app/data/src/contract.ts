// SPDX-License-Identifier: Apache-2.0
// Vendored from the lawlean repo, docs/contracts/datasource.ts (contract v2). Do not edit here; re-copy.
/**
 * Viewer DataSource contract (v2).
 *
 * One viewer codebase reads data through this interface. StaticSource reads the export tree of export.md over
 * HTTP (lawlean-data); DaemonSource reads the same tree from the local daemon (/v1/dataset) and adds run
 * control. Record types keep the field names of the files (schemas/export.v2.json, schemas/run.v1.json,
 * schemas/stage.v1.json, daemon-openapi.yaml), so no mapping layer is needed. The exceptions are the view
 * types assembled from several files (LawTree, Article, ArticleNorms.vocab, ArticleLean, TermUsages, WordUsages)
 * and RunEvent, which DaemonSource maps from the wire events of /v1/events.
 *
 * The export tree holds no statute text (export.md §5). A reader takes it from the corpus file of the law (the
 * public fork at the pin tag for StaticSource, the local pinned corpus for DaemonSource), finds units by their
 * numbers and shows a unit's text only if the law's dates and the unit's hash agree (TextStatus "ok").
 *
 * DaemonSource connects to http://127.0.0.1:<port> (never "localhost"; see daemon-api.md §1).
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
  schema: "lawlean.export/v2";
  /** `commit` is provenance only; text is read from `repo` at `tag`. */
  corpus_pins: { name: string; commit: string; repo: string; tag: string }[];
  source_runs: { stage: string; run_id: RunId }[];
  counts: Record<string, number>;
}

export interface LawSummary {
  law_uid: LawUid;
  law_id: string;
  mst: number | null; // integer below 2^53
  title: string;
  kind: string;
  ministries: string[];
  status: string | null;
  promulgated: string | null; // YYYY-MM-DD
  effective: string | null;
  issued: string | null; // 발령일자 (administrative rules)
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

/**
 * "ok": the source has this version and the text is shown. "differs": the source file has other dates or another
 * text for this unit. "unavailable": the source file could not be read. Unless "ok", text and titles are empty.
 */
export type TextStatus = "ok" | "differs" | "unavailable";

export interface Unit {
  uid: Uid;
  parent: Uid;
  kind: UnitKind;
  label_ko: string;
  title: string;
  text: string;
  deleted: boolean;
  tags: string[];
  /**
   * Articles only, e.g. {"장": "제3장 …", "절": "제1절 …"}; {} when the law has no divisions; null below
   * articles. Key order is not meaningful: order levels as 편, 장, 절, 관.
   */
  path: Record<string, string> | null;
  textStatus: TextStatus;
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
  /** Of the law's source file as a whole. */
  textStatus: TextStatus;
  /** The law on law.go.kr. */
  lawUrl: string;
}

export interface Ref {
  src: Uid;
  kind: "ref" | "delegation" | "mutatis" | "attachment";
  /** [start, end) in code points of the src unit's text; absent when the exporter could not locate it. */
  span?: [number, number];
  /** The words of the citation, cut from the source text; "" when that text is not shown. */
  surface: string;
  via: string;
  dst?: Uid;
  dst_law?: LawUid | null;
  to?: string;
  law_name?: string | null;
  ambiguous?: boolean;
  /** What the law.go.kr API says about the edge (export.md §8); absent = not checked. */
  api?: string;
  /** The cited uid that does not exist; `dst` then holds its nearest existing ancestor. */
  dst_missing?: Uid;
  range_end?: boolean;
  negated?: boolean;
  candidates?: LawUid[] | null; // delegation edges with several possible target laws
  table?: string | null; // attachment edges: 별표 number
  form?: string | null; // attachment edges: 별지 서식 number
  extra?: Record<string, unknown>;
}

export interface Article {
  law: LawSummary;
  article: UnitNode;
  cites: Ref[]; // src inside this article
  citedBy: Ref[]; // dst inside this article
  delegations: Ref[]; // the delegation edges among cites
  /** Citing laws whose edges were not loaded (ask with allCiting). */
  citedByOmitted: number;
  /** Citations of this law from laws that are not in the data set (law level: no article is known). */
  citedByOutside: number;
  textStatus: TextStatus;
  lawUrl: string;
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
  /** Where the symbol was declared (export.md §8); absent = not recorded. */
  origin?: "model" | "base_vocab" | "hand_lexicon";
  phrase?: string;
  instrument?: string;
  what?: string;
  see?: string;
  note?: string;
}

export interface ArticleNorms {
  article: Uid;
  ok: boolean;
  run_id: RunId; // the run that produced this record (may predate the adopted run, run.md §3.4)
  model: string; // "" = not recorded
  method?: "model" | "file"; // absent in data sets without provenance
  errors?: string[];
  slots: Slot[];
  norms: Norm[];
  sanctions: Sanction[];
  deemings: Deeming[];
  skipped: { slot: string; reason: string }[];
  vocab: SymbolInfo[]; // symbols used by these records
  /** Where each symbol's words are (export.md §5); absent in data sets whose exporter did not record them. */
  align?: AlignRow[];
}

export type AlignVia = "phrase" | "name" | "compound" | "inflected" | "parts" | "gloss";
/** [unit, start, end (code points), symbol name ("" = a tgt / obj field), rule, "<item id>.<field>" uses]. */
export type AlignRow = [Uid, number, number, string, AlignVia, string[]];

/** Lines of a symbol in the Lean files: "<pure> <human>" for the declaration, "<item> <field|-> <pure> <human>" per use. */
export interface LeanSymbol {
  decl?: string;
  uses: string[];
}

// ---- Lean -------------------------------------------------------------------------------------------------

export type LeanVariant = "pure" | "human";

export interface LeanDecl {
  name: string;
  article: Uid;
  norm_id?: string;
  /** Automatic repairs the Lean generator applied to this declaration: rule name -> count. */
  fixes?: Record<string, number>;
  /** Export path of the Lean file (shard) that holds the declaration, from lean/index.json. */
  file: string;
  /** 1-based inclusive line range of the declaration in `file`. */
  startLine: number;
  endLine: number;
  /** The text of those lines. */
  code: string;
}

/** Lean lives with the symbol group (export.md §1): a 시행령's article may resolve to its parent's files. */
export interface ArticleLean {
  article: Uid;
  variant: LeanVariant;
  decls: LeanDecl[];
  conversion: { term: string; ident: string }[]; // "<<term>>" <-> identifier
  /** term -> lines in the file of this variant (lean/index.json `symbols`); absent = not recorded. */
  symbols?: Record<string, LeanSymbol>;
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
  definitionText: string | null; // text of the defined_in unit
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

/** A run status, or `waiting`: the job waits for the jobs in `waiting_for` and has no run yet (daemon-api.md §4a). */
export type JobStatus = RunStatus | "waiting";

export interface Progress {
  done: number;
  total: number | null;
  failed?: number;
  unit?: "law" | "article" | "file" | "row";
  note?: string;
  /** Present when the job reports structured progress (lawlean/platform/progress.py). */
  phase?: string;
  ok?: number;
  rate?: number;
  eta_sec?: number | null;
  errors?: string[];
  latency?: number | null;
  controls?: { paused?: boolean; workers?: number; workers_max?: number; gap?: number };
  groups?: { name: string; done: number; total: number; ok: number; failed: number }[];
  workers?: { name: string; item: string; state?: string; latency?: number | null; done: number; total: number | null; ok: number; failed: number }[];
  /** A live excerpt of the current step, at most every ~10 s (daemon-api.md §4). Cleared when a phase starts. */
  peek?: Peek;
}

/** The "progress state view": the most recent rows of the step in progress and some counts. */
export interface Peek {
  title?: string;
  step?: string;
  note?: string;
  /** Seconds since the epoch. */
  t?: number;
  columns?: string[];
  rows?: (string | number | boolean | null)[][];
  counts?: Record<string, number>;
}

/** One valid value of an option and what it is (GET /v1/cli/choices). */
export interface CliChoice {
  value: string;
  label: string;
}

/** Which values to list: a provider with its arguments, or the option a command takes; `filter` and `limit` narrow. */
export interface CliChoicesQuery {
  provider?: string;
  args?: Record<string, string>;
  group?: string;
  command?: string;
  option?: string;
  filter?: string;
  limit?: number;
}

export interface CliChoices {
  items: CliChoice[];
  /** Matches before the limit. */
  total: number;
  provider?: string | null;
  where?: string;
  free_text?: boolean | string | null;
  free_text_kind?: string | null;
}

/** The parts of `lawlean.view/v1` (view.md) the job screen reads: the steps a run went through. */
export interface RunView {
  schema: "lawlean.view/v1";
  stage: string;
  title: string;
  title_ko?: string;
  summary?: string;
  steps: { id: string; title: string; title_ko?: string; status: "done" | "skipped" | "failed" | "pending"; counts?: Record<string, number>; note?: string }[];
}

export interface StageInfo {
  id: string;
  version: number;
  title: string;
  description?: string;
  status: "current" | "legacy";
  inputs: { artifact: string; required: boolean; from_stage?: string }[];
  outputs: { artifact: string; path: string; optional?: boolean }[];
  requires_corpora?: string[];
  params: { type: "object"; properties: Record<string, unknown>; required?: string[] };
  parallel_unit: "none" | "law" | "article";
  resource_class: "cpu" | "io" | "llm" | "lean";
  resumable?: boolean;
}

export interface Counts {
  unit?: "law" | "article" | "file" | "row";
  total?: number;
  ok?: number;
  failed?: number;
  skipped?: number;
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
  counts?: Counts;
}

/** The parts of a run manifest (run.md, schemas/run.v1.json) the viewer reads. */
export interface RunManifest {
  run_id: RunId;
  stage: { id: string; version?: number };
  status: RunStatus;
  /** A `path` ending in "/" is a directory, which cannot be fetched as a file. */
  outputs: { artifact: string; path: string; bytes?: number; rows?: number }[];
}

export interface RunFile {
  text: string;
  /** True when the file is longer than what was asked for; `text` is its beginning. */
  truncated: boolean;
}

export interface JobRequest {
  stage: string;
  preset?: string;
  params?: Record<string, unknown>;
  /** artifact -> run id (or ids); a value `step:<id>` names the run of a job of the same plan, or an existing job. */
  inputs?: Record<string, RunId | RunId[]>;
  scope?: { laws?: LawUid[]; articles?: Uid[] };
  /** Partial rerun completing this earlier run of the same stage (run.md §3.4); needs scope. */
  base_run?: RunId;
  priority?: number;
  /** Ids of jobs already in the queue (or, in a plan step, of other steps); the job waits until all have succeeded. */
  depends_on?: string[];
}

export interface Job {
  job_id: string;
  /** null while the job is `waiting`: its run is made when the jobs it waits for have succeeded. */
  run_id: RunId | null;
  stage: string;
  status: JobStatus;
  /** Present for a job that depends on others. */
  depends_on?: string[];
  /** Present while `waiting`: the jobs of `depends_on` that have not succeeded yet. */
  waiting_for?: string[];
  /** Present for a job submitted through POST /v1/plans, with its local id in that plan. */
  plan_id?: string;
  step?: string;
  resource_class: "cpu" | "io" | "llm" | "lean";
  created_at: string;
  started_at?: string | null;
  ended_at?: string | null;
  progress?: Progress;
  params?: Record<string, unknown>;
  scope?: { laws?: LawUid[]; articles?: Uid[] };
  base_run?: RunId | null;
  /** error.message of the run; for a job cancelled because a job it waited for failed or was cancelled, the reason naming that job. */
  error?: string | null;
}

export interface Preset {
  name: string;
  stage: string;
  params: Record<string, unknown>;
  description?: string;
}

/**
 * Mapped from the wire events (daemon-openapi.yaml JobEvent): job.queued/started/finished -> "job",
 * job.progress -> "progress", job.log -> "log", run.updated -> "run", current.changed -> "current", reset ->
 * "reset". hello and resources are handled inside the source.
 */
export type RunEvent =
  | { type: "job"; job: Job }
  | { type: "progress"; job_id: string; progress: Progress }
  | { type: "log"; job_id: string; line: string; stream: string }
  | { type: "run"; run: RunSummary }
  /** An adopted run changed, so dataset files may have changed: the source has already dropped its cache. */
  | { type: "current"; stage: string; run_id: RunId }
  /** State may have been missed (daemon restart or buffer overrun): reload jobs and runs. */
  | { type: "reset" };

// ---- plans (daemon-api.md §4a) ----------------------------------------------------------------------------

/** A job request with a plan-local id. Values `step:<id>` in inputs/params name the run of that step. */
export interface PlanStep extends JobRequest {
  id: string;
}

export interface Plan {
  plan_id: string;
  steps: { id: string; job: Job }[];
}

export interface FlowGoal {
  kind: "command" | "artifact";
  id: string;
}

export interface CliFlow {
  flow: { schema: "lawlean.command-flow/v1"; nodes: Record<string, unknown>[]; edges: Record<string, unknown>[]; artifacts: Record<string, unknown>; gaps: Record<string, unknown> };
  goals: FlowGoal[];
}

export interface CliScriptQuery extends CliPlanQuery {
  shell?: "bash" | "powershell";
  /** `flags`: options on each command line; `json`: a params file per step. */
  settings?: "flags" | "json";
}

export interface CliScript {
  schema: "lawlean.flow-script/v1";
  goal: Record<string, unknown>;
  shell: string;
  settings: string;
  script: string;
  values: Record<string, unknown>[];
  env: Record<string, unknown>[];
  reused: Record<string, unknown>[];
  goal_existing: Record<string, unknown> | null;
}

export interface CliPlanQuery {
  /** A command id (`graph.build`) or `artifact:<name>`. */
  goal: string;
  /** `ARTIFACT=COMMAND` each. */
  choose?: string[];
  /** `NAME=VALUE` (or `sN.NAME=VALUE`) each. */
  set?: string[];
  /** Bind inputs to existing succeeded runs and leave out steps whose outputs exist (the goal step is kept). */
  reuse?: boolean;
}

export interface FlowPlan {
  schema: "lawlean.flow-plan/v1";
  goal: FlowGoal;
  choices: { key: string; artifact: string | null; consumer: string; options: string[]; chosen: string }[];
  steps: {
    id: string; command: string; kind: "stage" | "tool"; resource_class: "cpu" | "io" | "llm" | "lean"; depends_on: string[];
    shell: string; request: JobRequest; provides: { artifact: string; to: string[] }[];
  }[];
  /** The steps of POST /v1/plans. */
  jobs: PlanStep[];
  reused: { step: string; command: string; stage: string; run_id: RunId }[];
  /** The goal's own output already exists in this run (the goal step is kept in the plan). */
  goal_existing: { run_id: RunId; stage: string } | null;
  /** Values the caller must fill in (`<name>` strings in a step's params) before it submits. */
  placeholders: { step: string; key: string; value: string }[];
}

export interface RunControl {
  stages(): Promise<StageInfo[]>;
  runs(filter?: { stage?: string; status?: RunStatus; limit?: number }): Promise<RunSummary[]>; // newest first
  manifest(runId: RunId): Promise<RunManifest>;
  /** The `lawlean.cli-schema/v1` document of the daemon (GET /v1/cli/schema); validate it with parseCliSchema. */
  cliSchema(): Promise<unknown>;
  /** The valid values of a choice provider (GET /v1/cli/choices), read from the daemon's local state. */
  cliChoices(query: CliChoicesQuery): Promise<CliChoices>;
  /** `view.json` of a run (GET /v1/runs/{id}/view); null when the run wrote none. */
  runView(runId: RunId): Promise<RunView | null>;
  /** A declared output or log of a run (/v1/runs/{id}/files/{path}), at most `maxBytes` from the start. */
  runFile(runId: RunId, path: string, maxBytes?: number): Promise<RunFile>;
  jobs(filter?: { status?: JobStatus; limit?: number }): Promise<Job[]>; // newest first
  submit(request: JobRequest): Promise<Job>;
  cancel(jobId: string): Promise<Job>;
  /** Stops a running job of a resumable stage; it becomes `interrupted` and `resume` continues it. */
  pause(jobId: string): Promise<Job>;
  resume(jobId: string): Promise<Job>;
  adopt(stageId: string, runId: RunId): Promise<void>;
  /** POST /v1/plans: all steps or none. */
  submitPlan(steps: PlanStep[]): Promise<Plan>;
  /** GET /v1/plans/{id}: the jobs of a plan with their current state. */
  plan(planId: string): Promise<Plan>;
  cancelPlan(planId: string): Promise<Plan>;
  /** GET /v1/cli/flow: the command-flow document and the goals a plan can be made for. */
  cliFlow(): Promise<CliFlow>;
  /** GET /v1/cli/plan: the plan of a goal as `lawlean-cli flow plan` makes it. */
  cliPlan(query: CliPlanQuery): Promise<FlowPlan>;
  /** GET /v1/cli/script: the plan of a goal as a shell script, as `lawlean-cli flow script` prints it. */
  cliScript(query: CliScriptQuery): Promise<CliScript>;
  presets(): Promise<Preset[]>;
  savePreset(preset: Preset): Promise<void>;
  deletePreset(name: string): Promise<void>;
  /** Returns the unsubscribe function. Reconnecting is the source's job. */
  subscribe(listener: (event: RunEvent) => void): () => void;
}

// ---- provenance (export.md §8) ----------------------------------------------------------------------------

export interface ProvActivity {
  method: "source" | "rule" | "model" | "api" | "unknown";
  name: string;
  run_id: RunId | null;
  code_commit: string | null; // null = not recorded
  /** Further facts of the activity, e.g. model, prompt_files, prompt_hash, params; null = not recorded. */
  [fact: string]: unknown;
}

export interface Provenance {
  schema: "lawlean.provenance/v1";
  activities: Record<string, ProvActivity>;
  /** Record kind -> ordered activity ids; an id without an activity is a step the data does not record. */
  chains: Record<string, string[]>;
}

/** What differs per article: the model answer behind the record and the checks on it. */
export interface Lineage {
  article: Uid;
  [fact: string]: unknown;
}

export interface LawFacts {
  mst: number | null;
  source: { corpus: string; file: string };
  sym_group: LawUid | null;
  /** Compile result of the sym run's group file, not of the exported one. */
  lean_check: { status: string; errors: number } | null;
}

export interface RuleRecord {
  type: string;
  rule: string | null;
  unit: Uid;
  [fact: string]: unknown;
}

// ---- interpretation outputs (interp-export.md) ------------------------------------------------------------

/** Producer tracks of the law view; `studies` is a separate section with its own blob domain. */
export type InterpTrack = "harness" | "free" | "batch" | "haiku" | (string & {});

/** interp/index.json. `laws` keys are "<law>/<track>" (law is a uid, a code slug or "_run"), values the entry counts. */
export interface InterpIndex {
  schema: string;
  tracks: InterpTrack[];
  studies: string[];
  laws: Record<string, number>;
  /** Code slug (`civil`, `constitution`, ...) to the law uid it stands for; absent in older exports. */
  aliases?: Record<string, string>;
  blobs?: number;
  /** Set when `.lean` blobs are in the Lean tree; the URL is resolved against the data URL. */
  lean_split?: { url: string; blobs?: number; rule?: string };
}

/** One part of a file that the exporter cut by law (it was too large for one blob). */
export interface InterpPart {
  /** "blobs/<track>/<aa>/<sha256>", relative to interp/. */
  blob: string;
  sha256: string;
  size: number;
  lines: number;
  law?: string;
}

export interface InterpFile {
  /** Path inside the run. */
  path: string;
  sha256: string;
  size: number;
  lines: number;
  /** Present when the file is stored as parts; `sha256` and `size` are then those of the whole. */
  split?: { by: string; parts: InterpPart[]; whole_sha256?: string; whole_size?: number };
}

export interface InterpEntry {
  stage: string;
  run_id: string;
  producer: string;
  model: string;
  date: string;
  status: string;
  placed_by: string;
  counts: { bytes: number; files: number; lines: number };
  /** Change against the previous entry of the same law and track; null for the first one. */
  diff: { added: number; removed: number; changed: number; unchanged: number; lines_added: number; lines_removed: number } | null;
  files: InterpFile[];
  manifest: { sha256: string; size: number } | null;
}

export interface InterpStages {
  /** "studies" for the study section, else absent. */
  section?: string;
  stage?: string;
  entries: InterpEntry[];
}

/** A stage entry with the index key it was filed under (the law uid itself, or a code slug that is an alias of it). */
export type InterpKeyedEntry = InterpEntry & { key: string };

/** One track of a law page: entries of the uid's own key and of its aliases, in date order. */
export interface InterpLawTrack {
  track: InterpTrack;
  entries: InterpKeyedEntry[];
}

export interface InterpLaw {
  law: string;
  tracks: { track: InterpTrack; entries: number }[];
}

/** interp/provenance.json: which exporter and runs the interpretation outputs come from. */
export interface InterpProvenance {
  exporter?: { commit?: string; repo?: string; note?: string };
  exports?: { id: string; covers: string[]; files: number }[];
  run_ids?: Record<string, string[]>;
  merge?: string;
  post_scan?: string;
}

/**
 * The text of one stored file, or why there is none. `repo_only`: the Pages site does not carry raw message batches;
 * `url` points at the file in the repository. `missing`: not found or the Lean site did not answer.
 */
export type InterpBlob =
  | { kind: "text"; text: string; size: number }
  | { kind: "repo_only"; url: string }
  | { kind: "missing"; message: string };

/** What the viewer reads from `interp/`. A data set without it gives null or empty results, never an error. */
export interface InterpReader {
  interpIndex(): Promise<InterpIndex | null>;
  interpProvenance(): Promise<InterpProvenance | null>;
  /** Laws (and slugs) that have outputs, with the tracks present, in index order. */
  interpLaws(): Promise<InterpLaw[]>;
  /** Code slug to law uid: `aliases` of the index, else the six codes found by name in the law index. */
  interpAliases(): Promise<Record<string, string>>;
  /** Tracks of a law uid, merged with those filed under slugs that are aliases of it; empty when there are none. */
  interpLawTracks(uid: LawUid): Promise<InterpLawTrack[]>;
  /** Stage entries of one law and track; empty when there are none. */
  interpStages(law: string, track: InterpTrack): Promise<InterpEntry[]>;
  /** Study stages listed by the index. */
  interpStudies(): Promise<string[]>;
  interpStudy(stage: string): Promise<InterpEntry[]>;
  /** Text of a file (or of one part of a split file) of a track; `.lean` comes from the Lean tree. */
  interpBlob(track: InterpTrack | "studies", file: { path: string; sha256: string }): Promise<InterpBlob>;
}

// ---- source -----------------------------------------------------------------------------------------------

export interface DataReader {
  info(): Promise<DatasetInfo>;
  listLaws(filter?: LawFilter): Promise<Page<LawSummary>>;
  lawTree(law: LawUid): Promise<LawTree | null>;
  /** Accepts any unit uid inside the article. */
  article(uid: Uid, options?: { allCiting?: boolean }): Promise<Article | null>;
  norms(article: Uid): Promise<ArticleNorms | null>;
  lean(article: Uid, variant: LeanVariant): Promise<ArticleLean | null>;
  /** null when the data set carries no provenance. */
  provenance(): Promise<Provenance | null>;
  lineage(article: Uid): Promise<Lineage | null>;
  /** Rule-made records of the units inside the article; null when the data set has none for the law. */
  ruleRecords(article: Uid): Promise<RuleRecord[] | null>;
  lawFacts(law: LawUid): Promise<LawFacts | null>;
  symbolEntry(group: LawUid, name: string): Promise<SymbolInfo | null>;
  findTerms(query: string, options?: { law?: LawUid; limit?: number }): Promise<TermSummary[]>;
  termUsages(termId: string): Promise<TermUsages | null>;
  wordUsages(word: string): Promise<WordUsages>;
  /** Symbols used by the most articles, most first; reads only the symbol index. */
  frequentSymbols(limit: number): Promise<SymbolSummary[]>;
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
