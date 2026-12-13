// SPDX-License-Identifier: Apache-2.0
// Run forms from the command schema (`lawlean.cli-schema/v1`, lawlean/cli/SCHEMA.md): pure functions shared by every
// GUI. The same rules as the TUI forms (lawlean/tui/forms.py) and `groups.job_bodies`: typed values from raw texts,
// the daemon job requests of a command, the steps of a pipeline, and the valid values the client can list itself.
import type { JobRequest, RunManifest, RunSummary, StageInfo } from "./contract";

export interface CliOption {
  name: string;
  flags: string[];
  type: "string" | "number" | "integer" | "path" | "boolean";
  required: boolean;
  default: unknown;
  multiple: boolean;
  positional: boolean;
  help: string;
  help_ko?: string;
  provider: string | null;
  provider_args: Record<string, string>;
  provider_where?: string;
  free_text: boolean;
  free_text_kind: "none" | "number" | "text" | "date" | "path";
  choices: string[] | null;
  accepts_file: boolean;
}

export interface CliCommand {
  id: string;
  group: string;
  name: string;
  kind: "stage" | "tool" | "native";
  target: string;
  summary: string;
  summary_ko?: string;
  description: string;
  description_ko?: string;
  examples: string[];
  resource_class: "cpu" | "io" | "llm" | "lean";
  options: CliOption[];
}

export interface CliSchema {
  schema: "lawlean.cli-schema/v1";
  groups: { name: string; summary: string; summary_ko?: string }[];
  commands: CliCommand[];
}

export function parseCliSchema(raw: unknown): CliSchema {
  const d = typeof raw === "string" ? (JSON.parse(raw) as unknown) : raw;
  if (!d || typeof d !== "object" || (d as CliSchema).schema !== "lawlean.cli-schema/v1" || !Array.isArray((d as CliSchema).commands))
    throw new Error("not a lawlean.cli-schema/v1 document");
  return d as CliSchema;
}

/** Text in the chosen language, falling back to English. */
export const pick = (en: string | undefined, ko: string | undefined, lang: string): string => (lang === "ko" && ko ? ko : (en ?? ""));

export function find(schema: CliSchema, id: string): CliCommand | undefined {
  return schema.commands.find((c) => c.id === id);
}

/** Commands whose id, summary (either language) or option names contain the text; groups keep schema order. */
export function filterCommands(schema: CliSchema, text: string): CliCommand[] {
  const q = text.trim().toLowerCase();
  if (!q) return schema.commands;
  return schema.commands.filter((c) =>
    [c.id, c.summary, c.summary_ko ?? "", ...c.options.map((o) => o.name)].some((s) => s.toLowerCase().includes(q)));
}

// ---- values -------------------------------------------------------------------------------------------------------

export type FormErrorKey = "required" | "integer" | "number" | "choose" | "file_list";
export interface FormProblem {
  key: FormErrorKey;
  /** The offending text, or for `choose` the valid values. */
  detail: string;
}

export const splitList = (text: string): string[] => text.replace(/\n/g, ",").split(",").map((x) => x.trim()).filter(Boolean);

/**
 * Typed values from the form's raw texts (a string, or a boolean for a switch). Every bad field is reported, not
 * only the first. `@file` lists are expanded by the CLI from files; a GUI has no file to read, so it asks for the
 * values themselves.
 */
export function collect(cmd: CliCommand, texts: Record<string, string | boolean | undefined>): {
  values: Record<string, unknown>; problems: Record<string, FormProblem>;
} {
  const values: Record<string, unknown> = {};
  const problems: Record<string, FormProblem> = {};
  for (const o of cmd.options) {
    const raw = texts[o.name];
    if (o.type === "boolean") {
      if (raw === true) values[o.name] = true;
      continue;
    }
    const text = typeof raw === "string" ? raw.trim() : "";
    if (!text) {
      if (o.required) problems[o.name] = { key: "required", detail: "" };
      continue;
    }
    const parts = o.multiple ? splitList(text) : [text];
    if (parts.some((p) => p.startsWith("@"))) {
      problems[o.name] = { key: "file_list", detail: text };
      continue;
    }
    let bad: FormProblem | undefined;
    const typed = parts.map((p) => {
      if (o.type === "integer") {
        if (!/^[+-]?\d+$/.test(p)) bad ??= { key: "integer", detail: p };
        return Number(p);
      }
      if (o.type === "number") {
        if (p === "" || !Number.isFinite(Number(p))) bad ??= { key: "number", detail: p };
        return Number(p);
      }
      return p;
    });
    if (!bad && o.choices?.length && typed.some((v) => !o.choices!.includes(String(v)))) bad = { key: "choose", detail: o.choices.join(", ") };
    if (bad) problems[o.name] = bad;
    else values[o.name] = o.multiple ? typed : typed[0];
  }
  return { values, problems };
}

// ---- jobs ---------------------------------------------------------------------------------------------------------

/** Options every stage command has that are not parameters of the stage itself. */
export const COMMON = ["input_run", "law", "article", "base_run", "preset", "job", "yes"] as const;

export class FormError extends Error {}

const asList = (v: unknown): string[] => (Array.isArray(v) ? v.map(String) : v === undefined ? [] : [String(v)]);

/**
 * The job request of a stage or tool command (`groups.job_bodies` and `main.job_requests` in Python): stage
 * parameters are the values the stage declares, `law` and `article` become the scope unless the stage has its own
 * `law` parameter, `input_run`s become `inputs` by the artifacts the stage reads. A model command needs `yes`.
 */
export async function jobRequest(
  stage: StageInfo, values: Record<string, unknown>, manifest: (runId: string) => Promise<RunManifest>,
): Promise<JobRequest> {
  const declared = Object.keys(stage.params?.properties ?? {});
  const params = Object.fromEntries(Object.entries(values).filter(([k]) => declared.includes(k)));
  const laws = declared.includes("law") ? [] : asList(values.law);
  const articles = asList(values.article);
  if (stage.resource_class === "llm" && values.yes !== true)
    throw new FormError("model: this command calls a model and can cost money; confirm it first");
  const req: JobRequest = { stage: stage.id, params, priority: 0 };
  if (typeof values.base_run === "string") req.base_run = values.base_run;
  if (typeof values.preset === "string") req.preset = values.preset;
  const runs = asList(values.input_run);
  if (runs.length) {
    const wanted = new Set(stage.inputs.map((i) => i.artifact));
    const inputs: Record<string, string[]> = {};
    for (const id of runs) {
      const used = (await manifest(id)).outputs.map((o) => o.artifact).filter((a) => wanted.has(a));
      if (!used.length) throw new FormError(`${stage.id} takes nothing from ${id}`);
      for (const a of [...new Set(used)].sort()) (inputs[a] ??= []).push(id);
    }
    req.inputs = Object.fromEntries(Object.entries(inputs).map(([k, v]) => [k, v.length === 1 ? v[0]! : v])) as never;
  }
  const scope = { ...(laws.length ? { laws } : {}), ...(articles.length ? { articles } : {}) };
  if (Object.keys(scope).length) req.scope = scope;
  return req;
}

/** The parameter names of a stage that the command's options set, for a preset. */
export function presetParams(stage: StageInfo, values: Record<string, unknown>): Record<string, unknown> {
  const declared = Object.keys(stage.params?.properties ?? {});
  return Object.fromEntries(Object.entries(values).filter(([k]) => declared.includes(k)));
}

// ---- pipelines (`pipeline rules|llm|official`, lawlean/cli/pipeline.py) --------------------------------------------

/** Step argument names of a stage that appears with a `:arg` suffix. */
export const STEP_ARG: Record<string, string> = { "01b_enumerate_ext": "corpus", "02b_ext_graph": "corpus", "04_llm_batch": "task" };

/** The stage runs of a native command from its `from_stage` choices, starting at the chosen step. */
export function pipelineSteps(cmd: CliCommand, from?: string): { stage: string; params: Record<string, string> }[] {
  const all = cmd.options.find((o) => o.name === "from_stage")?.choices ?? [];
  const start = from ? all.indexOf(from) : 0;
  if (start < 0) throw new FormError(`${cmd.id}: no step ${from}`);
  return all.slice(start).map((step) => {
    const [stage = "", arg] = step.split(":", 2);
    return { stage, params: arg && STEP_ARG[stage] ? { [STEP_ARG[stage]]: arg } : {} };
  });
}

// ---- valid values the client can list itself --------------------------------------------------------------------------

export interface Choice {
  value: string;
  label: string;
}

/**
 * The values of a choice provider that a client with a daemon connection can list: the fixed list, runs (narrowed by
 * `stage` or by the artifacts a stage writes), presets of the stage and laws. Others (models, profiles, directories,
 * batches, ...) are read by the CLI from local state; the client returns null and shows a plain text field.
 */
export function choicesOf(
  o: CliOption, ctx: { cmd: CliCommand; runs: RunSummary[]; stages: StageInfo[]; presets: { name: string; stage: string }[]; laws: { uid: string; title: string }[] },
): Choice[] | null {
  if (o.provider === "enum") return (o.choices ?? []).map((v) => ({ value: v, label: v }));
  if (o.provider === "laws") return ctx.laws.map((l) => ({ value: l.uid, label: l.title }));
  if (o.provider === "presets") {
    const stage = o.provider_args.stage ?? ctx.cmd.target;
    const names = stage.split(",");
    return ctx.presets.filter((p) => names.includes(p.stage)).map((p) => ({ value: p.name, label: p.stage }));
  }
  if (o.provider === "runs") {
    const stageNames = o.provider_args.stage?.split(",");
    const artifacts = o.provider_args.artifact?.split(",");
    const writes = new Map(ctx.stages.map((s) => [s.id, new Set(s.outputs.map((x) => x.artifact))]));
    return ctx.runs
      .filter((r) => r.status === "succeeded")
      .filter((r) => (stageNames ? stageNames.includes(r.stage) : true))
      .filter((r) => (artifacts ? artifacts.some((a) => writes.get(r.stage)?.has(a)) : true))
      .map((r) => ({ value: r.run_id, label: `${r.stage}${r.current ? " (current)" : ""}` }));
  }
  return null;
}

/** The filter of a picker: a value or a label that contains the text. */
export const filterChoices = (items: Choice[], text: string): Choice[] => {
  const q = text.trim().toLowerCase();
  return q ? items.filter((i) => i.value.toLowerCase().includes(q) || i.label.toLowerCase().includes(q)) : items;
};
