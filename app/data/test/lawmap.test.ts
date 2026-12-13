// SPDX-License-Identifier: Apache-2.0
import { describe, expect, it } from "vitest";
import {
  binLabel, buildEdges, controlPoint, distanceToArc, fitView, foldId, groupId, hitEdge, layoutMap, parseLawMap, pickEdges,
  labelMode, labelWidth, searchLaws, squarify, visibleOf, type LawMap, type MapLayout,
} from "../src/lawmap";
import { fixtureSource } from "./helpers";

async function load(): Promise<LawMap> {
  const text = await fixtureSource().analysisText("map/lawmap.light.json");
  expect(text).not.toBeNull();
  return parseLawMap(text!);
}
import type { MapFilter } from "../src/lawmap";
const all: MapFilter = { kinds: null, finding: null };
const opts = (map: LawMap, expanded: string[] = [], filter = all) => ({
  width: 1600, height: 1000, minArea: 640, expanded: new Set(expanded), visible: visibleOf(filter),
});

describe("squarify", () => {
  it("fills the rectangle with areas in proportion to the values", () => {
    const values = [6, 6, 4, 3, 2, 2, 1];
    const rs = squarify(values, { x: 10, y: 20, w: 600, h: 400 });
    const area = rs.reduce((a, r) => a + r.w * r.h, 0);
    expect(area).toBeCloseTo(600 * 400, 3);
    rs.forEach((r, i) => expect((r.w * r.h) / (600 * 400)).toBeCloseTo(values[i]! / 24, 6));
    for (const r of rs) {
      expect(r.x).toBeGreaterThanOrEqual(10 - 1e-6);
      expect(r.y).toBeGreaterThanOrEqual(20 - 1e-6);
      expect(r.x + r.w).toBeLessThanOrEqual(610 + 1e-6);
      expect(r.y + r.h).toBeLessThanOrEqual(420 + 1e-6);
    }
  });
  it("keeps the boxes of a classic example squarish and apart", () => {
    const rs = squarify([6, 6, 4, 3, 2, 2, 1], { x: 0, y: 0, w: 6, h: 4 });
    for (const r of rs) expect(Math.max(r.w / r.h, r.h / r.w)).toBeLessThan(3);
    for (let i = 0; i < rs.length; i++) {
      for (let j = i + 1; j < rs.length; j++) {
        const a = rs[i]!, b = rs[j]!;
        const ox = Math.min(a.x + a.w, b.x + b.w) - Math.max(a.x, b.x);
        const oy = Math.min(a.y + a.h, b.y + b.h) - Math.max(a.y, b.y);
        expect(ox > 1e-9 && oy > 1e-9).toBe(false);
      }
    }
  });
  it("gives empty boxes for nothing to place", () => {
    expect(squarify([], { x: 0, y: 0, w: 5, h: 5 })).toEqual([]);
    expect(squarify([1, 2], { x: 0, y: 0, w: 0, h: 5 }).every((r) => r.w === 0 && r.h === 0)).toBe(true);
  });
});

describe("the law map of the fixture", () => {
  it("parses the exporter's file", async () => {
    const map = await load();
    expect(map.nodes).toHaveLength(17);
    expect(map.byUid.get("L011468")?.parent).toBe("L011357");
    expect(map.edges.some((e) => e.kind === "deleg" && e.src === "L011357" && e.dst === "L011468")).toBe(true);
    expect(map.bins[0]).toBe(0);
    expect(map.binCounts.reduce((a, b) => a + b, 0)).toBe(17);
    expect(Object.keys(map.findingSources)).toContain("check_17");
  });
  it("labels the bins", async () => {
    const { bins } = await load();
    expect(binLabel(bins, 0)).toBe("0");
    expect(binLabel(bins, bins.length - 1)).toBe(`${bins.at(-1)}+`);
    expect(binLabel([0, 1, 4, 15], 1)).toBe("1–3");
    expect(binLabel([0, 1, 2, 15], 1)).toBe("1");
  });
  it("rejects another schema", () => {
    expect(() => parseLawMap(JSON.stringify({ schema: "x" }))).toThrow(/unsupported/);
  });
  it("lays every law in one cell inside its group inside its domain, folding the smallest", async () => {
    const map = await load();
    const lay = layoutMap(map, opts(map));
    expect(lay.cells.filter((c) => c.type === "domain")).toHaveLength(4);
    expect(lay.folds).toBeGreaterThan(0);
    for (const n of map.nodes) {
      const c = lay.byId.get(lay.cellOf.get(n.uid)!)!;
      const g = lay.byId.get(c.parent!)!;
      const d = lay.byId.get(g.parent!)!;
      expect(c.x).toBeGreaterThanOrEqual(g.x - 1e-6);
      expect(c.x + c.w).toBeLessThanOrEqual(g.x + g.w + 1e-6);
      expect(g.y + g.h).toBeLessThanOrEqual(d.y + d.h + 1e-6);
    }
    const folded = lay.cells.find((c) => c.type === "fold")!;
    expect(folded.label).toBe(`+${folded.count}`);
    expect(folded.members).toHaveLength(folded.count);
    expect(folded.members!.every((u) => lay.cellOf.get(u) === folded.id)).toBe(true);
  });
  it("expands a fold into one box per law", async () => {
    const map = await load();
    const lay = layoutMap(map, opts(map));
    const fold = lay.cells.find((c) => c.type === "fold")!;
    const open = layoutMap(map, opts(map, [fold.id]));
    expect(open.byId.has(fold.id)).toBe(false);
    for (const u of fold.members!) {
      const c = open.byId.get(open.cellOf.get(u)!)!;
      expect(c.type).toBe("law");
      expect(c.x).toBeGreaterThanOrEqual(fold.x - 1e-6);
      expect(c.x + c.w).toBeLessThanOrEqual(fold.x + fold.w + 1e-6);
    }
    expect(open.cells.filter((c) => c.type === "law").length).toBe(lay.cells.filter((c) => c.type === "law").length + fold.count);
  });
  it("hides the laws a filter drops and lays the rest out again", async () => {
    const map = await load();
    const lay = layoutMap(map, opts(map, [], { kinds: new Set(["법률"]), finding: null }));
    expect(lay.cellOf.has("L011468")).toBe(false);
    expect(lay.cellOf.has("L011357")).toBe(true);
    const bySource = layoutMap(map, opts(map, [], { kinds: null, finding: "check_17" }));
    expect([...bySource.cellOf.keys()].sort()).toEqual(["L011357", "L900010", "L900012", "L900013", "L900020", "L900031"]);
  });
  it("draws an edge between two cells and none inside a fold", async () => {
    const map = await load();
    const lay = layoutMap(map, opts(map));
    const set = buildEdges(map, lay);
    expect(set.n).toBeGreaterThan(10);
    for (let k = 0; k < set.n; k++) {
      const e = map.edges[set.index[k]!]!;
      expect(lay.cellOf.get(e.src)).not.toBe(lay.cellOf.get(e.dst));
      expect(set.bin[k]).toBe(map.byUid.get(e.dst)!.in_bin);
    }
  });
  it("keeps the edges of one law, or those into and out of one cluster", async () => {
    const map = await load();
    const lay: MapLayout = layoutMap(map, opts(map, ["fold:g:science_ict/개인정보보호위원회"]));
    const set = buildEdges(map, lay);
    const everything = pickEdges(map, set, lay, null);
    expect(everything).toHaveLength(set.n);
    const one = pickEdges(map, set, lay, { type: "law", uid: "L900010" });
    expect(one.length).toBeGreaterThan(3);
    for (const k of one) {
      const e = map.edges[set.index[k]!]!;
      expect([e.src, e.dst]).toContain("L900010");
    }
    const gid = groupId("justice", "법무부");
    const cluster = pickEdges(map, set, lay, { type: "cluster", id: gid });
    expect(cluster.length).toBeGreaterThan(0);
    for (const k of cluster) {
      const e = map.edges[set.index[k]!]!;
      const inside = (u: string) => lay.clusters.get(u)![0] === gid;
      expect(inside(e.src)).not.toBe(inside(e.dst));
    }
    expect(foldId(gid)).toBe(`fold:${gid}`);
  });
  it("finds the arc under a point and names its edge", async () => {
    const map = await load();
    const lay = layoutMap(map, opts(map));
    const set = buildEdges(map, lay);
    const picked = pickEdges(map, set, lay, null);
    const k = picked[3]!;
    const [cx, cy] = controlPoint(set.x1[k]!, set.y1[k]!, set.x2[k]!, set.y2[k]!);
    const mx = 0.25 * set.x1[k]! + 0.5 * cx + 0.25 * set.x2[k]!;
    const my = 0.25 * set.y1[k]! + 0.5 * cy + 0.25 * set.y2[k]!;
    expect(distanceToArc(mx, my, set.x1[k]!, set.y1[k]!, set.x2[k]!, set.y2[k]!)).toBeLessThan(0.5);
    const hit = hitEdge(set, picked, mx, my, 2);
    expect(hit).toBeGreaterThanOrEqual(0);
    expect(hitEdge(set, picked, -500, -500, 3)).toBe(-1);
  });
  it("bends the two directions of a pair to different sides", () => {
    const a = controlPoint(0, 0, 100, 0);
    const b = controlPoint(100, 0, 0, 0);
    expect(a[1]).toBeGreaterThan(0);
    expect(b[1]).toBeLessThan(0);
  });
  it("searches by title or id, spaces ignored", async () => {
    const map = await load();
    expect(searchLaws(map, "개인정보보호법").map((n) => n.uid)).toEqual(["L011357", "L011468"]);
    expect(searchLaws(map, "개인정보 보호법")[0]!.uid).toBe("L011357");
    expect(searchLaws(map, "l9000").length).toBeGreaterThan(5);
    expect(searchLaws(map, "")).toEqual([]);
  });
  it("fits a box into a viewport", () => {
    const v = fitView({ x: 100, y: 50, w: 200, h: 100 }, 800, 600, 0);
    expect(v.k).toBe(4);
    expect(100 * v.k + v.tx).toBeCloseTo(0);
    expect(50 * v.k + v.ty).toBeCloseTo(100);
  });
});

describe("label collision rule", () => {
  const fold = (w: number, label = "+419", h = 30) => ({ type: "fold" as const, w, h, label });
  it("shows a fold label whole when it fits, as the number alone when only that fits, and not at all otherwise", () => {
    expect(labelMode(fold(80), 1)).toBe("full");
    expect(labelMode(fold(30), 1)).toBe("short");
    expect(labelMode(fold(14), 1)).toBe("none");
    expect(labelMode(fold(14), 3)).toBe("full");
  });
  it("hides every label in a box that is too low, and counts a longer label with the review-candidate count", () => {
    expect(labelMode(fold(200, "+4", 10), 1)).toBe("none");
    expect(labelMode(fold(45, "+419 · 12"), 1)).toBe("short");
    expect(labelMode({ type: "law", w: 60, h: 20, label: "개인정보 보호법" }, 1)).toBe("full");
    expect(labelMode({ type: "law", w: 30, h: 20, label: "개인정보 보호법" }, 1)).toBe("none");
    expect(labelWidth("가나")).toBeGreaterThan(labelWidth("ab"));
  });
});
