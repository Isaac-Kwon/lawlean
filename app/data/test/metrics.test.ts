// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { binMetric, binOf, binRange, foldMetric, METRICS, metricPath, parseMetric, topLaws } from "../src/metrics";
import { fixtureSource } from "./helpers";

describe("law metrics", () => {
  it("reads every offered metric that the fixture holds, one value per law, keyed by the first column", async () => {
    const src = fixtureSource();
    for (const id of ["burden_weighted", "max_sentence_len_mean", "style_total", "blanket_share"]) {
      const def = METRICS.find((m) => m.id === id)!;
      const text = await src.analysisText(metricPath(def));
      expect(text, id).not.toBeNull();
      const values = parseMetric(text!, def);
      expect(values.size, id).toBeGreaterThan(5);
      expect([...values.keys()][0]).toMatch(/^L\d+$/);
    }
  });
  it("does not offer the penalty family, which waits on review", () => {
    expect(METRICS.some((m) => m.family === "penalty")).toBe(false);
  });
  it("bins into five ordered bins that cover every law", async () => {
    const def = METRICS.find((m) => m.id === "max_sentence_len_mean")!;
    const values = parseMetric((await fixtureSource().analysisText(metricPath(def)))!, def);
    for (const scale of ["seq", "div"] as const) {
      const b = binMetric(values, scale);
      expect(b.counts.reduce((a, c) => a + c, 0)).toBe(values.size);
      expect(binOf(b, b.min)).toBe(0);
      expect(binOf(b, b.max)).toBe(4);
      let last = -1;
      for (const v of [...values.values()].sort((x, y) => x - y)) {
        const k = binOf(b, v);
        expect(k).toBeGreaterThanOrEqual(last);
        last = k;
      }
      expect(binRange(b, 0, 1)).toContain("–");
    }
  });
  it("keeps the median in the middle bin of the diverging scale", () => {
    const values = new Map(Array.from({ length: 101 }, (_, i) => [`L${i}`, i] as [string, number]));
    const b = binMetric(values, "div");
    expect(binOf(b, b.median)).toBe(2);
    expect(binOf(b, 0)).toBe(0);
    expect(binOf(b, 100)).toBe(4);
  });
  it("keeps ties in order when many laws share a value", () => {
    const values = new Map([["a", 0], ["b", 0], ["c", 0], ["d", 0], ["e", 7], ["f", 9]]);
    const b = binMetric(values, "seq");
    expect(binOf(b, 0)).toBe(0);
    expect(binOf(b, 9)).toBeGreaterThan(binOf(b, 0));
    expect(topLaws(values, 2).map(([u]) => u)).toEqual(["f", "e"]);
  });
});

describe("fold cells", () => {
  it("takes the median bin of the laws inside and counts those without a value", () => {
    const values = new Map(Array.from({ length: 100 }, (_, i) => [`L${i}`, i] as [string, number]));
    const b = binMetric(values, "seq");
    const low = foldMetric(["L1", "L2", "L3", "L99", "X1"], values, b);
    expect(low.bin).toBe(0);
    expect(low.withValue).toBe(4);
    expect(low.without).toBe(1);
    expect(foldMetric(["L95", "L96", "L97"], values, b).bin).toBe(4);
    expect(foldMetric(["X1", "X2"], values, b)).toEqual({ bin: null, withValue: 0, without: 2 });
  });
});
