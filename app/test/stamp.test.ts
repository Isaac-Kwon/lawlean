import { describe, expect, it } from "vitest";
import type { DatasetInfo } from "../src/data/contract";
import { utc, version } from "../src/data/stamp";

const info = { source_runs: [], counts: { laws: 1 } } as unknown as DatasetInfo;
const data = { hash: "a".repeat(40), time: "2026-12-13T00:16:57+01:00", key: '[[],{"laws":1}]' };
const code = { hash: "b".repeat(40), time: "2026-12-12T10:00:00Z" };

describe("version line", () => {
  it("names the data commit while the data is what the page was built with", () => {
    expect(version({ data, code }, info, code.hash, false)).toEqual({ kind: "data", hash: data.hash, time: "2026-12-12 23:16 UTC" });
  });
  it("falls back to the code commit for other data, the desktop app and an unknown time", () => {
    const fallback = { kind: "code", hash: code.hash, time: "2026-12-12 10:00 UTC" };
    expect(version({ data: { ...data, key: "other" }, code }, info, code.hash, false)).toEqual(fallback);
    expect(version({ data, code }, info, code.hash, true)).toEqual(fallback);
    expect(version({ data: null, code }, info, "c".repeat(40), false).time).toBeNull();
    expect(utc("nonsense")).toBeNull();
  });
});
