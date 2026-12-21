// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import {
  applySubstitutions, delegationChain, loadObligations, loadReading, loadTitles, merged, obligationPrecision, sheetCsv, sheetMarkdown,
  summariseImpact, termPieces, loadImpact, whyText,
} from "../src/reader";
import { fixtureSource } from "./helpers";

const src = fixtureSource();

describe("reading bundle", () => {
  it("reads the bundle with the law header folded in", async () => {
    const r = await loadReading(src, "L011357.A15");
    expect(r.missing).toBe(false);
    const b = merged(r);
    expect(b.in_force).toBe(true);
    expect(b.effective?.effective).toBe("2023-09-15");
    expect(b.mutatis![0]!.substitutions![0]).toMatchObject({ from: "제3조", to: "제15조", rule_based: true });
    expect(b.terms!.used!.map((x) => x.term)).toEqual(["개인정보", "정보주체"]);
    expect(b.terms!.used![0]!.defined_in).toBe("L011357.A2.I1");
    expect(b.decisions![0]!.case_no).toBe("2020헌가1");
    expect(whyText(b.terms!.used![1]!.why)).toContain("delegation");
  });
  it("an article without parts reads as empty; a law without a file is missing", async () => {
    const r = await loadReading(src, "L011357.A99");
    expect(r.missing).toBe(false);
    expect(merged(r).mutatis).toBeUndefined();
    expect((await loadReading(src, "L999999.A1")).missing).toBe(true);
  });
  it("reads titles", async () => {
    expect((await loadTitles(src)).get("L011468")).toBe("시행령");
  });
});

describe("pure helpers", () => {
  it("marks every rule-based substitution", () => {
    const p = applySubstitutions("제3조에 따라 제3조", [{ from: "제3조", to: "제15조" }]);
    expect(p.filter((x) => x.sub).map((x) => x.text)).toEqual(["제15조", "제15조"]);
    expect(p.map((x) => x.text).join("")).toBe("제15조에 따라 제15조");
    expect(applySubstitutions("abc", undefined)).toEqual([{ text: "abc" }]);
  });
  it("splits at terms, longest first", () => {
    const p = termPieces("개인정보처리자는 개인정보를", ["개인정보", "개인정보처리자"]);
    expect(p.filter((x) => x.term !== undefined).map((x) => x.text)).toEqual(["개인정보처리자", "개인정보"]);
  });
  it("lists the delegation chain from the statute down", async () => {
    const b = merged(await loadReading(src, "L011357.A15"));
    const chain = delegationChain(b, "L011357.A15");
    expect(chain.map((s) => s.level)).toEqual(["statute", "decree", "decree", "admrule", "ordinance"]);
    expect(chain.find((s) => s.level === "decree" && s.id.includes("."))!.id).toBe("L011468.A14");
    const up = delegationChain(merged(await loadReading(src, "L011357.A22")), "L011357.A22");
    expect(up[0]).toMatchObject({ level: "upper", id: "L900010.A3" });
  });
});

describe("impact summary", () => {
  it("separates citations, lower articles and lower rules", async () => {
    const s = summariseImpact(await loadImpact(src, "L011357.A15"));
    expect(s.reverseRefs.map((e) => e.article)).toEqual(["L011357.A22", "L900010.A5"]);
    expect(s.lowerArticles.map((e) => e.article)).toEqual(["L011468.A14"]);
    expect(s.lower.map((x) => x.level)).toEqual(["law", "admrule", "ordinance"]);
    expect(s.counts[0]).toEqual({ depth: 1, all: 3, later: 0 });
    expect(summariseImpact(null).reverseRefs).toEqual([]);
  });
});

describe("obligation sheet", () => {
  it("reads actors and exports Markdown and CSV", async () => {
    const sh = (await loadObligations(src, "L011357"))!;
    expect(sh.actors!.map((a) => a.actor)).toEqual(["개인정보처리자", "(unknown)"]);
    expect(sh.actors![0]!.items[0]!.unit).toBe("L011357.A15.P1");
    const titles = await loadTitles(src);
    const md = sheetMarkdown(sh, { titles, precision: "x" });
    expect(md).toContain("Review aid, not legal advice");
    expect(md).toContain("## 개인정보처리자");
    expect(md).toContain("30일 이내");
    expect(md).toContain("(?)");
    const csv = sheetCsv(sh, { titles, actor: "(unknown)" });
    expect(csv.startsWith("﻿law,actor")).toBe(true);
    expect(csv.trim().split("\r\n")).toHaveLength(2);
    expect(csv).toContain("지체 없이");
    expect(await loadObligations(src, "L011468")).toBeNull();
  });
  it("reads the precision text of the manifest when present", () => {
    expect(obligationPrecision(null)).toBeNull();
    const m = JSON.stringify({ families: { reader_obligations: { precision_label: { text: "t" }, precision: { lane: { correct: 21, partly: 7, wrong: 2, judged: 30 } } } } });
    expect(obligationPrecision(m)).toEqual({ text: "t", counts: { correct: 21, partly: 7, wrong: 2, judged: 30 } });
  });
});
