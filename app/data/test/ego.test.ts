// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import {
  absolute, articleEgo, burdenRadius, forceLayout, lawEgo, loadBundle, loadBurden, loadImpact, radialLayout,
} from "../src/ego";
import { parseLawMap } from "../src/lawmap";
import { fixtureSource } from "./helpers";

const src = fixtureSource();
const mapOf = async () => parseLawMap((await src.analysisText("map/lawmap.light.json"))!);

describe("analyses files of the fixture", () => {
  it("reads the burden of a law from the PA1 table", async () => {
    const b = await loadBurden(src, "L011357");
    expect(b).not.toBeNull();
    expect(b!.laws).toBeGreaterThan(0);
    expect(b!.d1 + b!.d2 + b!.d3).toBeLessThanOrEqual(b!.laws);
    expect(await loadBurden(src, "L999999")).toBeNull();
  });
  it("reads the impact record with relative ids made absolute", async () => {
    const r = await loadImpact(src, "L011357.A15");
    expect(r!.a!.map((x) => x[0])).toContain("L011357.A22");
    expect(r!.a!.find((x) => x[0] === "L011468.A14")![4]).toEqual(["L011357.A15.P3"]);
    expect(r!.lw!.map((x) => x[1])).toEqual(["law", "admrule", "ordinance"]);
    expect(await loadImpact(src, "L011357.A99")).toBeNull();
  });
  it("reads the bundle: 준용 targets and the delegation chain", async () => {
    const b = await loadBundle(src, "L011357.A15");
    expect(b!.mutatis![0]!.targets!.map((t) => t.uid)).toEqual(["L900010.A3", "L011357.A17"]);
    expect(b!.delegation!.admrule![0]!.dst).toBe("R33600");
    expect(b!.delegation!.ordinance![0]!.unit).toBe("L011357.A15.P6");
  });
  it("resolves ~ and ^", () => {
    expect(absolute({ x: ["~.P1", "^.A3", "L1.A2"], uid: "~" }, "L9.A5")).toEqual({ x: ["L9.A5.P1", "L9.A3", "L1.A2"], uid: "~" });
  });
  it("returns null for a data set without analyses", async () => {
    const none = { analysisText: async () => null };
    expect(await loadBurden(none, "L1")).toBeNull();
    expect(await loadImpact(none, "L1.A1")).toBeNull();
  });
});

describe("ego of a law", () => {
  it("shows what it cites, who cites it, its delegation and its basis", async () => {
    const map = await mapOf();
    const g = lawEgo(map, "L011357")!;
    const rel = (id: string) => g.nodes.find((n) => n.id === id)?.rel;
    expect(g.center).toBe("L011357");
    expect(rel("L900010")).toBe("cites");
    expect(rel("L011468")).toBe("delegates");
    expect(rel("L900001")).toBe("cited_by");
    const basis = g.edges.find((e) => e.rel === "basis_of" && e.to === "L011357");
    expect(basis?.from).toBe("L011468");
    // arrows point the way the reference goes
    const cites = g.edges.find((e) => e.rel === "cites" && e.to === "L900010")!;
    expect(cites.from).toBe("L011357");
    const citedBy = g.edges.find((e) => e.rel === "cited_by" && e.from === "L900001")!;
    expect(citedBy.to).toBe("L011357");
  });
  it("limits each relation and counts what it leaves out", async () => {
    const map = await mapOf();
    const g = lawEgo(map, "L900010", { top: 2 })!;
    const more = g.nodes.filter((n) => n.type === "more");
    expect(more.length).toBeGreaterThan(0);
    expect(g.omitted).toBe(more.reduce((a, n) => a + Number(n.label.slice(1)), 0));
  });
  it("adds a second ring on request", async () => {
    const map = await mapOf();
    const one = lawEgo(map, "L011468", { depth: 1 })!;
    const two = lawEgo(map, "L011468", { depth: 2 })!;
    expect(one.nodes.every((n) => n.ring <= 1)).toBe(true);
    expect(two.nodes.some((n) => n.ring === 2)).toBe(true);
  });
  it("is null for a law not on the map", async () => {
    expect(lawEgo(await mapOf(), "L000000")).toBeNull();
  });
});

describe("ego of an article", () => {
  const titleOf = (l: string) => ({ L011357: "개인정보 보호법", L011468: "개인정보 보호법 시행령", L900010: "시험 법령 03" })[l] ?? l;
  it("joins the citations of the article with its impact record and bundle", async () => {
    const g = articleEgo({
      uid: "L011357.A15", titleOf,
      cites: [{ dst: "L011357.A15.P1.I1", kind: "ref" }, { dst: "L900010.A9", kind: "ref" }, { dst_law: "L011468", kind: "delegation" }],
      citedBy: [{ src: "L011357.A22.P1.I1", kind: "ref" }],
      impact: await loadImpact(src, "L011357.A15"), bundle: await loadBundle(src, "L011357.A15"),
    });
    const by = (rel: string) => g.nodes.filter((n) => n.rel === rel && n.type !== "center").map((n) => n.id).sort();
    expect(by("cites")).toEqual(["L900010.A9"]);
    expect(by("delegates")).toEqual(["L011468"]);
    expect(by("mutatis")).toEqual(["L011357.A17", "L900010.A3"]);
    expect(by("cited_by")).toEqual(["L011357.A22", "L900010.A5"]);
    expect(by("basis_of")).toEqual(["L011468.A14"]);
    expect(by("admrule")).toEqual(["R33600"]);
    expect(by("ordinance")).toEqual(["O2212719"]);
    expect(g.nodes.find((n) => n.id === "L900010.A5")!.label).toBe("시험 법령 03 제5조");
    expect(g.nodes.find((n) => n.id === "L011357.A22")!.label).toBe("제22조");
  });
  it("shows bodies named in the impact record, leniently", () => {
    const g = articleEgo({ uid: "L1.A1", titleOf, cites: [], citedBy: [], bundle: null,
      impact: { u: "L1.A1", b: ["위원회", ["심의회", 3], { name: "협의회" }, {}] } });
    expect(g.nodes.filter((n) => n.type === "body").map((n) => n.label).sort()).toEqual(["심의회", "위원회", "협의회"]);
  });
});

describe("layouts", () => {
  it("places the centre at the origin and the neighbours on a ring, deterministically", async () => {
    const map = await mapOf();
    const a = lawEgo(map, "L900010", { depth: 2 })!;
    const b = lawEgo(map, "L900010", { depth: 2 })!;
    radialLayout(a);
    radialLayout(b);
    expect(a.nodes).toEqual(b.nodes);
    const c = a.nodes.find((n) => n.id === a.center)!;
    expect([c.x, c.y]).toEqual([0, 0]);
    const { r1, step } = radialLayout(a);
    expect(r1).toBeGreaterThanOrEqual(170);
    for (const n of a.nodes.filter((x) => x.ring === 1)) expect(Math.hypot(n.x, n.y)).toBeCloseTo(r1, 3);
    for (const n of a.nodes.filter((x) => x.ring === 2)) expect(Math.hypot(n.x, n.y)).toBeCloseTo(r1 + step, 3);
  });
  it("keeps the force layout deterministic, finite and apart", async () => {
    const map = await mapOf();
    const a = lawEgo(map, "L900010", { depth: 2 })!;
    const b = lawEgo(map, "L900010", { depth: 2 })!;
    forceLayout(a);
    forceLayout(b);
    expect(a.nodes.map((n) => [n.x, n.y])).toEqual(b.nodes.map((n) => [n.x, n.y]));
    for (const n of a.nodes) expect(Number.isFinite(n.x) && Number.isFinite(n.y)).toBe(true);
    expect([a.nodes[0]!.x, a.nodes[0]!.y]).toEqual([0, 0]);
    let closest = Infinity;
    for (let i = 0; i < a.nodes.length; i++) for (let j = i + 1; j < a.nodes.length; j++) closest = Math.min(closest, Math.hypot(a.nodes[i]!.x - a.nodes[j]!.x, a.nodes[i]!.y - a.nodes[j]!.y));
    expect(closest).toBeGreaterThan(12);
  });
  it("grows the burden radius with the articles it reaches, between two limits", () => {
    const at = (articles: number) => burdenRadius({ laws: 1, articles, depth: 1, d1: 1, d2: 0, d3: 0, weighted: 1 }, 170, 420);
    expect(at(0)).toBeCloseTo(170 * 0.55);
    expect(at(1000)).toBeGreaterThan(at(10));
    expect(at(1e9)).toBeCloseTo(420);
  });
});
