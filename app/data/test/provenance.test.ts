// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { lawSummary, recordOrigin, symbolOrigin, trace } from "../src/provenance";
import { StaticSource } from "../src/static";
import { BASE, fileFetch, fixtureSource } from "./helpers";

const ACT = "L011357";
/** The same data as an export made before provenance existed. */
const oldSource = () => new StaticSource(BASE, async (url) => {
  const res = await fileFetch(url);
  if (!url.endsWith("export.json")) return res;
  const { provenance: _, ...rest } = await res.json();
  return new Response(JSON.stringify(rest));
});

describe("origins", () => {
  it("never fills in a model the data does not name", () => {
    expect(recordOrigin({ model: "" })).toEqual({ method: "unknown" });
    expect(recordOrigin({ model: "", method: "model" })).toEqual({ method: "model", detail: "" });
    expect(recordOrigin({ model: "m" })).toEqual({ method: "model", detail: "m" });
    expect(recordOrigin({ model: "manual" })).toEqual({ method: "file" });
    expect(symbolOrigin({ group: ACT, name: "a", kind: "prim", arity: 1, src: `${ACT}.A2` }, null, null))
      .toEqual({ method: "unknown" });
  });

  it("builds a chain and says which steps have no record", async () => {
    const source = fixtureSource();
    const record = (await source.norms(`${ACT}.A15`))!;
    const chain = await trace(source, { type: "sym", kind: "norm", record, item: record.norms[0]! });
    expect(chain.map((s) => s.id)).toEqual(["corpus", "parse", "slots", "sym_model", "sym_check", "gate", "rules", "export"]);
    const step = (id: string) => chain.find((s) => s.id === id)!;
    expect(step("gate").method).toBeNull();
    expect(step("sym_model").facts).toContainEqual(["batch", "example_batch"]);
    expect(step("sym_model").facts).toContainEqual(["message", null]);
    expect(step("gate").facts).toContainEqual(["result", "not checked"]);
  });

  it("reports the code and the content of a Lean declaration", async () => {
    const source = fixtureSource();
    const [lean, record] = await Promise.all([source.lean(`${ACT}.A15`, "pure"), source.norms(`${ACT}.A15`)]);
    const chain = await trace(source, { type: "lean", decl: lean!.decls[0]!, variant: "pure", record });
    expect(chain.map((s) => s.id)).toContain("lean_compile");
    expect(chain.find((s) => s.id === "lean")!.facts).toContainEqual(["automatic repairs", { example_repair: 1 }]);
  });

  it("counts a law's parts by origin", async () => {
    const source = fixtureSource();
    const rows = lawSummary(await source.lawParts(ACT), await source.provenance());
    expect(rows).toContainEqual({ part: "Norms", origin: { method: "model", detail: "example" }, count: 3 });
    expect(rows).toContainEqual({ part: "Lean declarations (code)", origin: { method: "rule" }, count: 3 });
    expect(rows).toContainEqual({ part: "Rule-made records (for comparison)", origin: { method: "rule" }, count: 1 });
  });

  it("loads a data set without provenance, with nothing recorded", async () => {
    const source = oldSource();
    expect(await source.provenance()).toBeNull();
    const a = (await source.article(`${ACT}.A15`))!;
    const chain = await trace(source, { type: "ref", edge: a.cites[0]! });
    expect(chain.every((s) => s.method === null)).toBe(true);
    const rows = lawSummary(await source.lawParts(ACT), null);
    expect(rows.find((r) => r.part === "References")!.origin).toEqual({ method: "unknown" });
  });
});
