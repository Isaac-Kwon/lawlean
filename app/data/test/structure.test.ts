// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import { parseLawMap, type LawMap } from "../src/lawmap";
import { bodyRefs, bodyStar, delegationFlows, flowsFromLawTable, levelOf, matrixBin, matrixPairs, ministryMatrix, parseBodies, sankey } from "../src/structure";
import { fixtureSource } from "./helpers";

async function load(): Promise<LawMap> {
  return parseLawMap((await fixtureSource().analysisText("map/lawmap.light.json"))!);
}

describe("ministry matrix", () => {
  it("orders ministries by domain and counts law pairs between them", async () => {
    const map = await load();
    const m = ministryMatrix(map);
    const rank = new Map(map.domains.map((d, i) => [d.id, i]));
    for (let i = 1; i < m.groups.length; i++) expect(rank.get(m.groups[i - 1]!.domain)!).toBeLessThanOrEqual(rank.get(m.groups[i]!.domain)!);
    const refs = map.edges.filter((e) => e.kind === "ref").length;
    expect([...m.cells.values()].reduce((a, c) => a + c.pairs, 0)).toBe(refs);
    expect(m.groups.reduce((a, g) => a + g.laws, 0)).toBe(map.nodes.length);
  });
  it("lists the law pairs behind a cell", async () => {
    const map = await load();
    const m = ministryMatrix(map);
    const [k, c] = [...m.cells.entries()][0]!;
    const n = m.groups.length;
    const pairs = matrixPairs(map, m, Math.floor(k / n), k % n);
    expect(pairs).toHaveLength(c.pairs);
    expect(matrixBin(m, c.pairs)).toBeGreaterThanOrEqual(0);
  });
  it("counts more cells when delegation edges are added", async () => {
    const map = await load();
    const a = [...ministryMatrix(map).cells.values()].reduce((s, c) => s + c.pairs, 0);
    const b = [...ministryMatrix(map, ["ref", "deleg"]).cells.values()].reduce((s, c) => s + c.pairs, 0);
    expect(b).toBeGreaterThan(a);
  });
});

describe("delegation flow", () => {
  it("names the level of a law kind", () => {
    expect(levelOf("법률")).toBe("statute");
    expect(levelOf("대통령령")).toBe("decree");
    expect(levelOf("총리령")).toBe("decree");
    expect(levelOf("국토교통부령")).toBe("rule");
  });
  it("sums delegations between levels, for all domains or one", async () => {
    const map = await load();
    const all = delegationFlows(map, null);
    expect(all.reduce((a, f) => a + f.pairs, 0)).toBe(map.edges.filter((e) => e.kind === "deleg").length);
    expect(all.find((f) => f.from === "statute" && f.to === "decree")!.pairs).toBeGreaterThan(0);
    const land = delegationFlows(map, "land_transport");
    expect(land.find((f) => f.to === "rule")!.pairs).toBe(1);
  });
  it("lays out a sankey whose bands fit inside their nodes", () => {
    const s = sankey([{ id: "a", column: 0 }, { id: "b", column: 1 }, { id: "c", column: 1 }],
      [{ from: "a", to: "b", value: 3 }, { from: "a", to: "c", value: 1 }], 200);
    const a = s.nodes.find((n) => n.id === "a")!;
    expect(a.h).toBeGreaterThan(0);
    expect(s.links.reduce((x, l) => x + l.h, 0)).toBeCloseTo(a.h, 6);
    for (const l of s.links) {
      const t = s.nodes.find((n) => n.id === l.to)!;
      expect(l.y1).toBeGreaterThanOrEqual(t.y - 1e-9);
      expect(l.y1 + l.h).toBeLessThanOrEqual(t.y + t.h + 1e-9);
    }
  });
});

describe("body registry", () => {
  it("reads the registry and its edges from the fixture", async () => {
    const src = fixtureSource();
    const rows = parseBodies((await src.analysisText("pa/bodies/bodies.tsv"))!, (await src.analysisText("pa/bodies/body_edges.tsv"))!);
    expect(rows).toHaveLength(3);
    const b1 = rows.find((r) => r.id === "B00001")!;
    expect(bodyRefs(b1)).toBe(6);
    expect(b1.refs.get("L900012")).toBe(3);
    expect(rows.find((r) => r.id === "B00003")!.generic).toBe(true);
  });
  it("puts the creator above and the naming laws on a ring, the most citing first", async () => {
    const src = fixtureSource();
    const rows = parseBodies((await src.analysisText("pa/bodies/bodies.tsv"))!, (await src.analysisText("pa/bodies/body_edges.tsv"))!);
    const { nodes, omitted } = bodyStar(rows.find((r) => r.id === "B00001")!, (l) => l, 2);
    expect(omitted).toBe(1);
    expect(nodes.find((n) => n.role === "creator")!.y).toBeLessThan(0);
    expect(nodes.filter((n) => n.role === "referrer").map((n) => n.id)).toEqual(["L900012", "L900014"]);
    expect(nodes.some((n) => n.role === "more")).toBe(true);
  });
});

describe("delegation levels from the per-law table", () => {
  it("counts delegations by the level of the delegating law and of the target, with administrative rules and ordinances", async () => {
    const src = fixtureSource();
    const map = await load();
    const text = await src.analysisText("map/delegation_levels.by_law.tsv");
    expect(text).not.toBeNull();
    const { flows, rest } = flowsFromLawTable(map, text!, null);
    expect(flows.find((f) => f.from === "statute" && f.to === "decree")!.value).toBe(1);
    expect(flows.find((f) => f.to === "admrule")!.value).toBe(1);
    expect(flows.find((f) => f.to === "ordinance")!.value).toBe(1);
    expect(rest).toBe(0);
    expect(flowsFromLawTable(map, text!, "justice").flows).toEqual([]);
  });
});
