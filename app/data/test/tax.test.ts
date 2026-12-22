// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { byStage, chainMarkdown, impactIndex, impactOf, inputsOf, loadTaxView, quantityOf, rateText, snippet, tableOf, TAX_NOTICE, textUnits, unitTexts, won, wonKo } from "../src/tax";
import type { UnitNode } from "../src/contract";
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

function unit(uid: string, text: string, title = "", textStatus: "ok" | "differs" = "ok", children: UnitNode[] = []): UnitNode {
  return { uid, text, title, textStatus, children } as unknown as UnitNode;
}

describe("statute text comes from the corpus by unit uid", () => {
  it("the exported file has no text fields, so the view reads them by uid", async () => {
    const v = (await loadTaxView(src))!;
    // the shared fixture predates TX6 and still carries text; an exported file does not
    const strip = (o: unknown): unknown => Array.isArray(o) ? o.map(strip) : o && typeof o === "object" ? Object.fromEntries(Object.entries(o).filter(([k]) => !["text", "context", "heading"].includes(k)).map(([k, x]) => [k, strip(x)])) : o;
    const bare = strip(v) as typeof v;
    const uids = textUnits(bare);
    expect(uids).toContain(v.spine.flatMap((q) => q.computed_by)[0]!.unit);
    expect(uids).toContain(bare.tables[0]!.unit);
    expect(new Set(uids).size).toBe(uids.length);
  });
  it("reads each article once and finds the unit inside it; text that differs from the pin is left out", async () => {
    const calls: string[] = [];
    const arts: Record<string, UnitNode> = {
      "L001565.A55": unit("L001565.A55", "", "세율", "ok", [unit("L001565.A55.P1", "거주자의  종합소득\n과세표준에", "세율"), unit("L001565.A55.P2", "다른 본문", "", "differs")]),
    };
    const fake = { article: async (uid: string) => { calls.push(uid); return arts[uid] ? { article: arts[uid]! } : null; } };
    const m = await unitTexts(fake, ["L001565.A55.P1", "L001565.A55.P2", "L001565.A55.P1", "L999999.A1.P1"]);
    expect(calls.sort()).toEqual(["L001565.A55", "L999999.A1"]);
    expect(m.get("L001565.A55.P1")).toEqual({ text: "거주자의  종합소득\n과세표준에", title: "세율" });
    expect(m.has("L001565.A55.P2")).toBe(false);
    expect(m.has("L999999.A1.P1")).toBe(false);
  });
  it("a source that fails leaves the texts out, not the view", async () => {
    const m = await unitTexts({ article: async () => { throw new Error("offline"); } }, ["L001565.A55.P1"]);
    expect(m.size).toBe(0);
  });
  it("a list line collapses whitespace and cuts by code points", () => {
    expect(snippet("가  나\n다")).toBe("가 나 다");
    expect(snippet("가나다라마", 4)).toBe("가나다…");
  });
});
