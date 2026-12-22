// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { byStage, chainMarkdown, impactIndex, impactOf, inputsOf, loadTaxView, quantityOf, rateText, tableOf, TAX_NOTICE, won, wonKo } from "../src/tax";
import { fixtureSource } from "./helpers";

const src = fixtureSource();

describe("tax chain view", () => {
  it("loads the view and groups the spine by stage in order", async () => {
    const v = (await loadTaxView(src))!;
    expect(v.schema).toBe("lawlean.tax-view/v1");
    const stages = byStage(v).map((g) => g.stage);
    expect(stages[0]).toBe("income");
    expect(stages.indexOf("base")).toBeLessThan(stages.indexOf("tax"));
    expect(v.notice).toBe(TAX_NOTICE);
  });
  it("a missing file or another schema reads as no view", async () => {
    expect(await loadTaxView({ analysisText: async () => null })).toBeNull();
    expect(await loadTaxView({ analysisText: async () => '{"schema":"x"}' })).toBeNull();
  });
  it("shows how a quantity is computed with article links and delegated amounts", async () => {
    const v = (await loadTaxView(src))!;
    const base = quantityOf(v, "aggregate_taxable_income")!;
    expect(base.computed_by[0]!.unit).toMatch(/^L\d+\.A\d+/);
    expect(inputsOf(base).length).toBeGreaterThan(3);
    const withDeleg = v.spine.find((q) => q.delegated.length)!;
    expect(withDeleg.delegated[0]!.to_units.length).toBeGreaterThanOrEqual(0);
    expect(withDeleg.delegated[0]!.phrase).toContain("대통령령");
  });
  it("rate tables keep exact amounts and rates from the extraction", async () => {
    const v = (await loadTaxView(src))!;
    const t = tableOf(v, quantityOf(v, "aggregate_computed_tax")!.tables[0]!)!;
    expect(t.unit).toBe("L001565.A55.P1");
    expect(t.rows.length).toBeGreaterThan(4);
    for (const r of t.rows.slice(1)) expect(Number.isInteger(r.threshold) && Number.isInteger(r.base)).toBe(true);
    expect(t.rows[0]!.upper).toBe(t.rows[1]!.lower);
  });
  it("drafter impact lists direct and downstream quantities of an article", async () => {
    const v = (await loadTaxView(src))!;
    const i = impactOf(v, "L001565.A14.P2")!;
    expect(i.article).toBe("L001565.A14");
    expect(i.direct.map((d) => d.node)).toContain("aggregate_taxable_income");
    expect(i.direct[0]!.korean).not.toBe(i.direct[0]!.node);
    expect(impactOf(v, "L999.A1")).toBeNull();
    const idx = impactIndex(v);
    expect(idx[0]!.downstream).toBeGreaterThanOrEqual(idx[idx.length - 1]!.downstream);
  });
  it("formats amounts and rates exactly", () => {
    expect(won(14750000)).toBe("14,750,000");
    expect(wonKo(1475e4)).toBe("1,475만원");
    expect(wonKo(1e8 + 5e4)).toBe("1억 5만원");
    expect(rateText(6, 100)).toBe("6/100 (6%)");
    expect(rateText(3, 20)).toBe("3/20 (15%)");
    expect(rateText(1, 3)).toBe("1/3 (~33.333333%)");
    expect(rateText(null, 100)).toBe("");
  });
  it("the Markdown export carries the notice and no advice wording", async () => {
    const v = (await loadTaxView(src))!;
    const md = chainMarkdown(v);
    expect(md).toContain("not tax advice");
    expect(md.toLowerCase()).not.toMatch(/you should|we recommend/);
  });
});
