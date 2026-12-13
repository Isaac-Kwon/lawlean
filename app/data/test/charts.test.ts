// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { heatBin, heatBins, niceTicks, parseRules, parseStyle, parseTrend, styleValue, TREND_METRICS } from "../src/charts";
import { fixtureSource } from "./helpers";

describe("complexity trend", () => {
  it("splits the years by in-force status and keeps them in order", async () => {
    const text = (await fixtureSource().analysisText("pa/complexity/trend_by_year.tsv"))!;
    const t = parseTrend(text, "max_sentence_len_mean");
    expect(t.in_force.map((p) => p.year)).toEqual([2018, 2019, 2020, 2021, 2022, 2023]);
    expect(t.not_yet_in_force.length).toBeGreaterThan(0);
    expect(t.not_yet_in_force.length).toBeLessThan(t.in_force.length);
    expect(t.in_force[0]!.laws).toBeGreaterThan(0);
    for (const m of TREND_METRICS) expect(parseTrend(text, m.column).in_force.length, m.column).toBeGreaterThan(0);
  });
  it("rounds axis ticks around the range", () => {
    const t = niceTicks(62, 98);
    expect(t[0]!).toBeLessThanOrEqual(62);
    expect(t.at(-1)!).toBeGreaterThanOrEqual(98);
    expect(t.length).toBeGreaterThanOrEqual(3);
  });
});

describe("style-rule heatmap", () => {
  it("counts laws with a hit and hits per law for each ministry and rule", async () => {
    const src = fixtureSource();
    const { rules, rows } = parseStyle((await src.analysisText("pa/style/law_metrics.style.tsv"))!, true);
    expect(rules).toHaveLength(13);
    expect(rows.reduce((a, r) => a + r.laws, 0)).toBe(17);
    for (const r of rows) for (const k of rules) {
      expect(styleValue(r, k, "share")).toBeLessThanOrEqual(1);
      expect(styleValue(r, k, "per_law")).toBeGreaterThanOrEqual(styleValue(r, k, "share"));
    }
    const names = parseRules((await src.analysisText("pa/style/rule_counts.tsv"))!);
    expect(names.map((r) => r.id)).toEqual(rules);
  });
  it("leaves out laws that are not yet in force unless asked", async () => {
    const text = (await fixtureSource().analysisText("pa/style/law_metrics.style.tsv"))!;
    const a = parseStyle(text, false).rows.reduce((s, r) => s + r.laws, 0);
    const b = parseStyle(text, true).rows.reduce((s, r) => s + r.laws, 0);
    expect(a).toBeLessThanOrEqual(b);
  });
  it("bins zero apart and the rest by quartile", () => {
    const cuts = heatBins([0, 0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]);
    expect(heatBin(cuts, 0)).toBe(0);
    expect(heatBin(cuts, 0.05)).toBe(1);
    expect(heatBin(cuts, 0.8)).toBe(4);
    expect(heatBin(heatBins([0, 0]), 0)).toBe(0);
  });
});
