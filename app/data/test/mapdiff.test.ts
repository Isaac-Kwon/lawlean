// SPDX-License-Identifier: Apache-2.0
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it } from "vitest";
import { parseLawMap, layoutMap, buildEdges, visibleOf } from "../src/lawmap";
import { diffMaps, edgeKey, lawmapRuns, loadRunMap } from "../src/mapdiff";
import { startMock } from "./mock-daemon.mjs";
import { DaemonSource } from "../src/daemon";

const runs = join(fileURLToPath(new URL("../fixtures/runs", import.meta.url)));
const read = (n: string) => parseLawMap(readFileSync(join(runs, n, "lawmap.json"), "utf8"));

describe("law map diff of two runs", () => {
  const a = read("lawmap-a"), b = read("lawmap-b");
  const d = diffMaps(a, b);
  it("finds the added and the removed edges", () => {
    expect(d.added.map(edgeKey).sort()).toEqual(["L900014|L011357|ref", "L900022|L900010|ref"]);
    expect(d.removed.map(edgeKey)).toEqual(["L900013|L900010|ref"]);
    expect(d.reweighted).toEqual([]);
  });
  it("keeps the edge order of B, then the removed ones, with one status each", () => {
    expect(d.union.edges).toHaveLength(b.edges.length + d.removed.length);
    expect(d.status).toHaveLength(d.union.edges.length);
    expect(d.status.filter((s) => s === 1)).toHaveLength(2);
    expect(d.status.filter((s) => s === 2)).toHaveLength(1);
  });
  it("lists the laws whose review-candidate counts changed, with the sources", () => {
    const by = new Map(d.findings.map((f) => [f.uid, f]));
    expect(by.get("L900013")).toMatchObject({ a: 1, b: 0 });
    expect(by.get("L900022")).toMatchObject({ a: 0, b: 1 });
    expect(by.get("L900010")).toMatchObject({ a: 1, b: 2 });
    expect(by.get("L900013")!.sources[0]!.source).toBe("check_17");
    expect(by.has("L011357")).toBe(false);
  });
  it("has no law added or removed here, and no change between a map and itself", () => {
    expect(d.addedLaws).toEqual([]);
    const same = diffMaps(a, a);
    expect([same.added, same.removed, same.reweighted, same.findings]).toEqual([[], [], [], []]);
    expect(same.status.every((s) => s === 0)).toBe(true);
  });
  it("reports a law that only one map has", () => {
    const fewer = { ...b, nodes: b.nodes.filter((n) => n.uid !== "L900023"), edges: b.edges.filter((e) => e.src !== "L900023" && e.dst !== "L900023") };
    fewer.byUid = new Map(fewer.nodes.map((n) => [n.uid, n]));
    const r = diffMaps(b, fewer);
    expect(r.removedLaws.map((n) => n.uid)).toEqual(["L900023"]);
    expect(r.union.byUid.has("L900023")).toBe(true);
  });
  it("lets the MP3 layout and edge geometry draw the union with the same status order", () => {
    const layout = layoutMap(d.union, { width: 1200, height: 800, minArea: 600, expanded: new Set(), visible: visibleOf({ kinds: null, finding: null }), source: null });
    const set = buildEdges(d.union, layout);
    expect(set.n).toBeGreaterThan(20);
    for (const i of set.index) expect(d.status[i]).toBeDefined();
  });
});

describe("law maps of runs through the daemon", () => {
  it("lists the lawmap runs and reads the map of one", async () => {
    const mock = await startMock({ lawmapRuns: true });
    try {
      const source = new DaemonSource(mock.port);
      const list = await lawmapRuns(source.run);
      expect(list.map((r) => r.run_id)).toEqual(["20261213-000002-lawmap-0002", "20261213-000001-lawmap-0001"]);
      const map = await loadRunMap(source.run, list[1]!.run_id);
      expect(map.nodes).toHaveLength(17);
      await expect(loadRunMap(source.run, "20991231-000000-lawmap-ffff")).rejects.toThrow();
    } finally {
      await mock.close();
    }
  });
});
