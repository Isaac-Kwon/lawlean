// SPDX-License-Identifier: Apache-2.0
import { afterAll, beforeAll, describe, expect, it } from "vitest";
import { startMock } from "./mock-daemon.mjs";
import type { RunEvent } from "../src/contract";
import { DaemonSource } from "../src/daemon";
import { defaults, scopeOf } from "../src/jobs";

let mock: Awaited<ReturnType<typeof startMock>>;
let source: DaemonSource;

beforeAll(async () => {
  mock = await startMock({ step: 5 });
  source = new DaemonSource(mock.port);
});
afterAll(() => mock.close());

const until = (events: RunEvent[], done: (e: RunEvent) => boolean) =>
  new Promise<void>((resolve, reject) => {
    const stop = source.run.subscribe((e) => {
      events.push(e);
      if (done(e)) {
        stop();
        resolve();
      }
    });
    source.run.submit({ stage: "01_enumerate", params: { only: ["L011357"] } }).catch(reject);
  });

describe("DaemonSource", () => {
  it("reads the export tree from the daemon", async () => {
    expect((await source.listLaws({ hasSym: true })).total).toBe(1);
    // text comes from the source/ files of the daemon's dataset, not from the public forks
    expect((await source.article("L011357.A15"))!).toMatchObject({ textStatus: "ok", article: { uid: "L011357.A15" } });
    expect((await source.frequentSymbols(3)).length).toBeGreaterThan(0);
  });

  it("sends the client headers and a query", async () => {
    const result = await source.stats({ sql: "SELECT 1" });
    expect(result.columns.map((c) => c.name)).toEqual(["kind", "n"]);
    const sent = mock.requests.filter((r) => r.url === "/v1/query").at(-1)!;
    expect(sent.headers["lawlean-client"]).toBe("gui");
    expect(sent.headers["content-type"]).toBe("application/json");
  });

  it("maps job events in order and keeps one idempotency key per submit", async () => {
    const events: RunEvent[] = [];
    await until(events, (e) => e.type === "run");
    expect(events.map((e) => e.type)).toContain("progress");
    expect(events.map((e) => e.type)).toContain("log");
    expect((await source.run.jobs())[0]!.status).toBe("succeeded");
    expect(mock.requests.find((r) => r.method === "POST" && r.url === "/v1/jobs")!.headers["idempotency-key"]).toBeTruthy();
  });

  it("says a lost answer leaves the outcome unknown and repeats a submit with its key", async () => {
    const sent: [string, string][] = [];
    let lose = true;
    const lossy = new DaemonSource(1, (url, init) => {
      sent.push([url, new Headers(init?.headers).get("idempotency-key")!]);
      if (lose) return Promise.reject(new Error("socket hang up"));
      return Promise.resolve(new Response(JSON.stringify({ job_id: "j1", plan_id: "p1", steps: [] }), { status: 201 }));
    });
    const steps = [{ id: "s1", stage: "01_enumerate" }];
    const calls = [() => lossy.run.submit({ stage: "01_enumerate" }), () => lossy.run.submitPlan(steps)];
    for (const call of calls) {
      sent.length = 0;
      lose = true;
      await expect(call()).rejects.toMatchObject({ code: "network", message: expect.stringContaining("outcome unknown") });
      lose = false;
      await call();
      await call(); // answered: the same request is now a new submission
      expect(sent[1]![1]).toBe(sent[0]![1]);
      expect(sent[2]![1]).not.toBe(sent[1]![1]);
    }
  });

  it("adopts a run and manages presets", async () => {
    const [run] = await source.run.runs();
    await source.run.adopt(run!.stage, run!.run_id);
    expect((await source.run.runs()).find((r) => r.run_id === run!.run_id)!.current).toBe(true);
    await source.run.savePreset({ name: "pilot", stage: "01_enumerate", params: {} });
    expect((await source.run.presets()).map((p) => p.name)).toEqual(["pilot"]);
    await source.run.deletePreset("pilot");
    expect(await source.run.presets()).toEqual([]);
  });

  it("reads a run's outputs, cut at the size asked for", async () => {
    const [run] = await source.run.runs();
    const manifest = await source.run.manifest(run!.run_id);
    expect(manifest.outputs.map((o) => o.path)).toContain("analysis/");
    expect((await source.run.runFile(run!.run_id, "analysis/hub_laws.csv")).truncated).toBe(false);
    expect(await source.run.runFile(run!.run_id, "analysis/hub_laws.csv", 6)).toEqual({ text: "law_ui", truncated: true });
  });

  it("reads an empty output as empty, not as an error", async () => {
    const [run] = await source.run.runs();
    expect(await source.run.runFile(run!.run_id, "legal/cc_decisions.jsonl")).toEqual({ text: "", truncated: false });
  });

  it("turns daemon errors into DataSourceError", async () => {
    await expect(source.run.submit({ stage: "nope" })).rejects.toMatchObject({ code: "bad_data" });
    await expect(new DaemonSource(1).run.jobs()).rejects.toMatchObject({ code: "network" });
  });
});

describe("job form", () => {
  it("fills defaults and reads a scope", async () => {
    const [first] = await source.run.stages();
    expect(JSON.parse(defaults(first))).toEqual({ only: [] });
    expect(scopeOf(" ", "")).toBeUndefined();
    expect(scopeOf("L1, L2", "")).toEqual({ laws: ["L1", "L2"] });
  });
});
