// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { DaemonSource } from "../src/daemon";
import type { Job } from "../src/contract";
import { PEEK_EVERY, PEEK_MAX, peekTable, viewSteps } from "../src/peek";
import { startMock } from "./mock-daemon.mjs";

describe("peekTable", () => {
  it("returns null without a peek", () => {
    expect(peekTable(undefined, 0, true)).toBeNull();
  });
  it("enforces the contract limits again and keeps the most recent rows", () => {
    const rows = Array.from({ length: 30 }, (_, i) => [i, "x".repeat(300)]);
    const counts = Object.fromEntries(Array.from({ length: 30 }, (_, i) => [`c${i}`, i]));
    const p = peekTable({ columns: ["a", "b".repeat(80)], rows, counts, t: 100 }, 130, true)!;
    expect(p.rows).toHaveLength(20);
    expect(p.rows[19]![0]).toBe("29");
    expect(p.rows[0]![1]).toHaveLength(120);
    expect(p.columns[1]!).toHaveLength(40);
    expect(p.counts).toHaveLength(20);
    expect(p.age).toBe(30);
    expect(p.stale).toBe(true);
    expect(PEEK_EVERY).toBe(10);
  });
  it("clips the title to 120 and the note to 240 characters, ending in an ellipsis", () => {
    expect(PEEK_MAX.title).toBe(120);
    expect(PEEK_MAX.note).toBe(240);
    const p = peekTable({ title: "t".repeat(500), note: "n".repeat(500), columns: ["a"] }, 0, true)!;
    expect(p.title).toHaveLength(120);
    expect(p.title.endsWith("…")).toBe(true);
    expect(p.note).toHaveLength(240);
    const exact = peekTable({ title: "t".repeat(120), note: "n".repeat(240), columns: ["a"] }, 0, true)!;
    expect(exact.title).toBe("t".repeat(120));
    expect(exact.note).toBe("n".repeat(240));
  });
  it("is stale only while the job is live, and empty when it carries nothing", () => {
    expect(peekTable({ t: 0, columns: ["a"] }, 100, false)!.stale).toBe(false);
    expect(peekTable({ t: 95, columns: ["a"] }, 100, true)!.stale).toBe(false);
    expect(peekTable({ title: "x" }, 0, true)!.empty).toBe(true);
  });
});

describe("viewSteps", () => {
  const view = { schema: "lawlean.view/v1" as const, stage: "s", title: "T", steps: [{ id: "a", title: "Read", title_ko: "읽기", status: "done" as const, counts: { n: 2 } }] };
  it("picks the Korean title when asked and present", () => {
    expect(viewSteps(view, true)[0]!).toMatchObject({ title: "읽기", counts: [{ name: "n", value: 2 }] });
    expect(viewSteps(view, false)[0]!.title).toBe("Read");
    expect(viewSteps(null, true)).toEqual([]);
  });
});

describe("the daemon carries the peek of any stage", () => {
  it("emits peeks on progress, keeps the last one on the finished job, and serves view.json", async () => {
    const mock = await startMock({ step: 10 });
    try {
      const src = new DaemonSource(mock.port);
      const seen: Record<string, number> = {};
      const stop = src.run.subscribe((e) => {
        if (e.type === "progress" && e.progress.peek) seen[e.job_id] = (seen[e.job_id] ?? 0) + 1;
      });
      const a = await src.run.submit({ stage: "01_enumerate" });
      const b = await src.run.submit({ stage: "13_sym_run" });
      const done = async (j: Job) => {
        for (let i = 0; i < 200; i++) {
          const now = (await src.run.jobs()).find((x) => x.job_id === j.job_id);
          if (now?.status === "succeeded") return now;
          await new Promise((r) => setTimeout(r, 20));
        }
        throw new Error("job did not finish");
      };
      const [ja, jb] = [await done(a), await done(b)];
      stop();
      expect(seen[a.job_id]!).toBeGreaterThan(0);
      expect(seen[b.job_id]!).toBeGreaterThan(0);
      expect(ja.progress?.peek?.columns).toEqual(["law", "units"]);
      expect(jb.progress?.peek?.columns).toEqual(["law", "article", "answer"]);
      expect(ja.progress?.peek?.rows).toHaveLength(3);
      const view = await src.run.runView(ja.run_id!);
      expect(viewSteps(view, true).map((s) => s.title)).toEqual(["법령 읽기", "단위 쓰기"]);
      expect(await src.run.runView("no-such-run")).toBeNull();
    } finally {
      mock.close();
    }
  });
});
