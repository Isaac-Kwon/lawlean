// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import type { StatsResult } from "../src/contract";
import { rowsAbout, toConflicts } from "../src/notes";
import { lawByName, parseCitation, pickUnit, UID_RE } from "../src/search";
import { fixtureSource } from "./helpers";

const laws = (await fixtureSource().listLaws()).items;

describe("search", () => {
  it("finds a law by its title, spaces ignored, preferring the exact one", () => {
    expect(lawByName("개인정보보호법", laws)?.law_uid).toBe("L011357");
    expect(lawByName("개인정보 보호법 시행", laws)?.law_uid).toBe("L011468");
    expect(lawByName("없는 법", laws)).toBeNull();
  });
  it("reads citations", () => {
    expect(parseCitation("개인정보 보호법 제15조", laws)?.candidates).toEqual(["L011357.A15"]);
    expect(parseCitation("개인정보보호법 15조의2 제1항", laws)?.candidates).toEqual(["L011357.A15_2.P1", "L011357.A15_2"]);
    expect(parseCitation("개인정보 보호법 제2조제1호가목", laws)?.candidates[0]).toBe("L011357.A2.I1.S1");
    expect(parseCitation("개인정보", laws)).toBeNull();
    expect(pickUnit(["L1.A2.P1", "L1.A2"], [{ uid: "L1.A2" }])).toBe("L1.A2");
  });
  it("tells ids from words", () => {
    expect(UID_RE.test("L011357.A15.P1")).toBe(true);
    expect(UID_RE.test("Law")).toBe(false);
  });
});

describe("notes", () => {
  const table: StatsResult = {
    columns: [{ name: "id", type: "VARCHAR" }, { name: "src", type: "VARCHAR" }],
    rows: [["C1", "L1.A2.P1"], ["C2", "L1.A20"], ["C3", '["L2.A1","L1.A2"]']], truncated: false, elapsed_ms: 0,
  };
  it("keeps the rows that name the unit or something below it", () => {
    expect(rowsAbout(table, "L1.A2").rows.map((r) => r[0])).toEqual(["C1", "C3"]);
    expect(rowsAbout(table, "L2").rows.map((r) => r[0])).toEqual(["C3"]);
  });
  it("reads conflict items as records", () => {
    expect(toConflicts(table)[0]).toMatchObject({ id: "C1", src: "L1.A2.P1" });
  });
});
