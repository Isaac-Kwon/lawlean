// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import type { Ref } from "../src/contract";
import { segments } from "../src/segments";
import { unitLabel, unitMark } from "../src/uid";

const ref = (span: [number, number], dst: string): Ref => ({ src: "L1.A1", kind: "ref", surface: "", span, via: "internal", dst });

describe("segments", () => {
  it("splits text at reference spans, in any edge order", () => {
    const parts = segments("제1항 및 제2항에 따라", [ref([6, 9], "L1.A1.P2"), ref([0, 3], "L1.A1.P1")]);
    expect(parts.filter((p) => p.ref).map((p) => [p.text, p.ref!.dst])).toEqual([["제1항", "L1.A1.P1"], ["제2항", "L1.A1.P2"]]);
    expect(parts.map((p) => p.text).join("")).toBe("제1항 및 제2항에 따라");
  });
  it("marks overlapping slot spans in code points", () => {
    const parts = segments("𠀀가나다", [], [
      { slot: "N1", unit: "u", span: [1, 3] },
      { slot: "N2", unit: "u", span: [2, 4] },
      { slot: "N3", unit: "u", span: null },
    ]);
    expect(parts.map((p) => [p.text, p.slots])).toEqual([["𠀀", []], ["가", ["N1"]], ["나", ["N1", "N2"]], ["다", ["N2"]]]);
  });
});

describe("unit labels", () => {
  it("writes Korean labels and marks", () => {
    expect(unitLabel("L1.A15_2.P1.I3.S2")).toBe("제15조의2제1항제3호나목");
    expect(unitLabel("L1")).toBe("");
    expect([unitMark("L1.A1.P2"), unitMark("L1.A1.P1.I1_2"), unitMark("L1.A1.P1.I1.S3"), unitMark("L1.A1")]).toEqual(["②", "1의2.", "다.", ""]);
  });
});
