// SPDX-License-Identifier: Apache-2.0
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import type { RunManifest, RunSummary, StageInfo } from "../src/contract";
import {
  choicesOf, collect, filterChoices, filterCommands, find, jobRequest, parseCliSchema, pick, pipelineSteps, presetParams,
} from "../src/cliform";

// The schema document as the lawlean checkout publishes it (generated from the registry, never hand-written).
const file = join(fileURLToPath(new URL("../../..", import.meta.url)), "website", "docs", "assets", "cli-schema.json");
const schema = parseCliSchema(readFileSync(file, "utf8"));
const cmd = (id: string) => find(schema, id)!;

const stage = (id: string, props: string[], rc: StageInfo["resource_class"] = "cpu", inputs: string[] = [], outputs: string[] = []): StageInfo => ({
  id, version: 1, title: id, status: "current", inputs: inputs.map((artifact) => ({ artifact, required: true })),
  outputs: outputs.map((artifact) => ({ artifact, path: artifact })), params: { type: "object", properties: Object.fromEntries(props.map((p) => [p, {}])) },
  parallel_unit: "none", resource_class: rc,
});

describe("the schema", () => {
  it("is the lawlean.cli-schema/v1 document with Korean text for every command", () => {
    expect(schema.commands.length).toBeGreaterThan(100);
    expect(schema.commands.filter((c) => !c.summary_ko)).toEqual([]);
    expect(() => parseCliSchema({ schema: "x" })).toThrow();
  });
  it("picks Korean when asked and present", () => {
    const c = cmd("collection.enumerate");
    expect(pick(c.summary, c.summary_ko, "ko")).toBe(c.summary_ko);
    expect(pick("a", undefined, "ko")).toBe("a");
  });
  it("filters commands by id, summary and option name", () => {
    expect(filterCommands(schema, "enumerate").map((c) => c.id)).toContain("collection.enumerate");
    expect(filterCommands(schema, "budget_usd").map((c) => c.id)).toContain("llm.sym-run");
    expect(filterCommands(schema, "")).toHaveLength(schema.commands.length);
  });
});

describe("collect", () => {
  it("types numbers, splits lists, keeps switches and reports every bad field", () => {
    const run = cmd("llm.sym-run");
    const ok = collect(run, { workers: "3", budget_usd: "1.5", law: "L1, L2\nL3", sync: true, backend: "" });
    expect(ok.problems).toEqual({});
    expect(ok.values).toMatchObject({ workers: 3, budget_usd: 1.5, law: ["L1", "L2", "L3"], sync: true });
    const bad = collect(run, { workers: "2.5", budget_usd: "lots", law: "@laws.txt" });
    expect(bad.problems.workers?.key).toBe("integer");
    expect(bad.problems.budget_usd).toEqual({ key: "number", detail: "lots" });
    expect(bad.problems.law?.key).toBe("file_list");
  });
  it("requires required options and checks enum values", () => {
    const sa = cmd("analysis.sym-analyze");
    expect(Object.keys(collect(sa, {}).problems).sort()).toEqual(["out", "run"]);
    const lean = cmd("lean.sym-lean-batch");
    expect(collect(lean, { run: "r", cmd: "nope" }).problems.cmd?.key).toBe("choose");
  });
});

describe("jobRequest", () => {
  const manifest = async (id: string): Promise<RunManifest> => ({ run_id: id, stage: { id: "01_enumerate" }, status: "succeeded", outputs: [{ artifact: "units", path: "u" }] });
  it("splits parameters, scope, preset and base run like groups.job_bodies", async () => {
    const s = stage("13_sym_run", ["model", "workers"], "llm");
    const req = await jobRequest(s, { model: "m", workers: 2, law: ["L1"], article: ["L1.A2"], preset: "p", base_run: "r0", yes: true, sync: true }, manifest);
    expect(req).toEqual({ stage: "13_sym_run", params: { model: "m", workers: 2 }, priority: 0, base_run: "r0", preset: "p", scope: { laws: ["L1"], articles: ["L1.A2"] } });
  });
  it("keeps law as a parameter when the stage declares it", async () => {
    const req = await jobRequest(stage("x", ["law"]), { law: ["L1"] }, manifest);
    expect(req.params).toEqual({ law: ["L1"] });
    expect(req.scope).toBeUndefined();
  });
  it("needs yes for a model stage", async () => {
    await expect(jobRequest(stage("m", [], "llm"), {}, manifest)).rejects.toThrow(/costs? money/);
  });
  it("maps input runs to the artifacts the stage reads, and refuses a run it takes nothing from", async () => {
    const s = stage("03_analyses", [], "cpu", ["units", "edges"]);
    expect((await jobRequest(s, { input_run: ["r1"] }, manifest)).inputs).toEqual({ units: "r1" });
    await expect(jobRequest(stage("y", [], "cpu", ["edges"]), { input_run: ["r1"] }, manifest)).rejects.toThrow(/takes nothing/);
  });
  it("lists the stage parameters a preset keeps", () => {
    expect(presetParams(stage("s", ["a"]), { a: 1, job: true })).toEqual({ a: 1 });
  });
});

describe("pipelines", () => {
  it("lists the steps with their arguments, from the chosen one", () => {
    const steps = pipelineSteps(cmd("pipeline.rules"));
    expect(steps[0]).toEqual({ stage: "01_enumerate", params: {} });
    expect(steps[1]).toEqual({ stage: "01b_enumerate_ext", params: { corpus: "admrule" } });
    expect(pipelineSteps(cmd("pipeline.rules"), "03g_implicit_terms").map((s) => s.stage)).toEqual(["03g_implicit_terms", "06_conflicts"]);
    expect(pipelineSteps(cmd("pipeline.llm"), "04_llm_batch:ir")[0]).toEqual({ stage: "04_llm_batch", params: { task: "ir" } });
    expect(() => pipelineSteps(cmd("pipeline.rules"), "nope")).toThrow();
  });
});

describe("choicesOf", () => {
  const runs: RunSummary[] = [
    { run_id: "r1", stage: "01_enumerate", status: "succeeded", origin: "executed", created_at: "", current: true },
    { run_id: "r2", stage: "01_enumerate", status: "failed", origin: "executed", created_at: "" },
    { run_id: "r3", stage: "02_build_graph", status: "succeeded", origin: "executed", created_at: "" },
  ] as RunSummary[];
  const ctx = (c: string) => ({
    cmd: cmd(c), runs, presets: [{ name: "fast", stage: "01_enumerate" }, { name: "x", stage: "other" }],
    stages: [stage("01_enumerate", [], "cpu", [], ["laws", "units"]), stage("02_build_graph", [], "cpu", [], ["edges"])],
    laws: [{ uid: "L011357", title: "개인정보 보호법" }],
  });
  it("lists the fixed list, laws and presets of the stage", () => {
    const sym = cmd("llm.sym-run");
    expect(choicesOf(sym.options.find((o) => o.name === "scope")!, ctx("llm.sym-run"))!.length).toBeGreaterThan(1);
    expect(choicesOf(sym.options.find((o) => o.name === "law")!, ctx("llm.sym-run"))).toEqual([{ value: "L011357", label: "개인정보 보호법" }]);
    const en = cmd("collection.enumerate");
    expect(choicesOf(en.options.find((o) => o.name === "preset")!, ctx("collection.enumerate"))).toEqual([{ value: "fast", label: "01_enumerate" }]);
  });
  it("lists succeeded runs, narrowed by the artifact the stage writes", () => {
    const o = cmd("graph.lawmap").options.find((x) => x.name === "analyses_run")!;
    const all = choicesOf({ ...o, provider_args: {} }, ctx("graph.lawmap"))!;
    expect(all.map((c) => c.value)).toEqual(["r1", "r3"]);
    expect(choicesOf({ ...o, provider_args: { artifact: "edges" } }, ctx("graph.lawmap"))!.map((c) => c.value)).toEqual(["r3"]);
    expect(choicesOf({ ...o, provider_args: { stage: "01_enumerate" } }, ctx("graph.lawmap"))!.map((c) => c.value)).toEqual(["r1"]);
  });
  it("returns null for providers read from local state, and filters", () => {
    const m = cmd("llm.sym-run").options.find((o) => o.name === "model")!;
    expect(choicesOf(m, ctx("llm.sym-run"))).toBeNull();
    expect(filterChoices([{ value: "a1", label: "Law" }, { value: "b", label: "x" }], "law")).toHaveLength(1);
  });
});
