// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { loadUnitStatus, sourceNote } from "../src/unitstatus";
import { fixtureSource } from "./helpers";

const src = fixtureSource();

describe("unit status (RV5)", () => {
  it("reads court rows and clause flags of an article and its units", async () => {
    const s = await loadUnitStatus(src, "L011357.A15");
    expect(s.available).toBe(true);
    expect(s.units.get("L011357.A15")!.court[0]).toMatchObject({ kind: "nonconforming", case_no: "2020헌가1", deadline: "2023-12-31", legislative_action: "개정" });
    expect(s.units.get("L011357.A15.P2")!.flag).toMatchObject({ in_force: false, basis: "clause", effective: "2024-01-01" });
    expect(s.units.get("L011357.A15.P1")).toBeUndefined();
  });
  it("a law without a status file is not available; the bundle decisions stand in for the article", async () => {
    const s = await loadUnitStatus(src, "L011468.A14", [{ kind: "unconstitutional", case_no: "2001헌가1" }]);
    expect(s.available).toBe(false);
    expect(s.units.get("L011468.A14")!.court[0]).toMatchObject({ case_no: "2001헌가1", source: "bundle" });
    expect((await loadUnitStatus(src, "L999999.A1")).units.size).toBe(0);
  });
  it("does not mix articles whose uid shares a prefix", async () => {
    const s = await loadUnitStatus(src, "L011357.A1");
    expect(s.units.size).toBe(0);
  });
  it("source notes are plain labels", () => {
    expect(sourceNote("clause")).toContain("부칙");
    expect(sourceNote("x")).toBe("x");
  });
});
