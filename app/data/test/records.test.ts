// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import type { UnitNode } from "../src/contract";
import { candidates } from "../src/grammar";
import { fields, toClauses } from "../src/records";
import { fixtureSource } from "./helpers";

const source = fixtureSource();
const flatten = (u: UnitNode): UnitNode[] => [u, ...u.children.flatMap(flatten)];

describe("published records", () => {
  it("reads clauses with words cut from the statute text", async () => {
    const units = flatten((await source.article("L011357.A15"))!.article);
    const clauses = toClauses((await source.clauses("L011357.A15"))!, units);
    expect(clauses[0]).toMatchObject({ uid: "L011357.A15.P1", subject: "개인정보처리자", object: "개인정보", verb: "수집", modality: "may" });
    const found = candidates(units.find((u) => u.uid === "L011357.A15.P1")!.text, clauses[0]!);
    expect(found.map((c) => [c.role, c.particle])).toEqual([["subject", "는"], ["target", "에"], ["object", "를"]]);
    // no text, no clause
    expect(toClauses((await source.clauses("L011357.A15"))!, units.map((u) => ({ ...u, textStatus: "differs" as const })))).toEqual([]);
    expect(await source.clauses("L011468.A17")).toBeNull();
  });

  it("reads notes and review candidates with the words at their spans", async () => {
    const { notes, findings } = await source.records("L011357");
    expect(notes.find((n) => n.kind === "open_texture")).toMatchObject({ quote: "합리적으로 관련된", category: "evaluative" });
    expect(notes.find((n) => n.kind === "transitional")!.quote).toBe("");
    expect(fields(notes.find((n) => n.kind === "period")!)).toEqual([["amount", "10"], ["period_unit", "day"]]);
    expect(findings.map((f) => f.kind)).toContain("conflict");
    expect(await source.records("L011468")).toEqual({ notes: [], findings: [] });
  });

  it("reads the progress counts", async () => {
    expect(await source.lawCounts("L011357")).toMatchObject({ sym_planned: 3, sym_ok: 2, sym_failed: 1, clauses: 3 });
    expect((await source.lawCounts("L011468")).sym_planned).toBeUndefined();
  });
});
