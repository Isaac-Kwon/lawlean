// SPDX-License-Identifier: Apache-2.0
// Law maps of local runs (MP4): reading the `lawmap.json` of a run through the daemon's file route, and the difference
// of two such maps. Pure logic over `LawMap`; no DOM. The union map lets the MP3 layout and edge geometry draw a diff.
import type { RunControl, RunSummary } from "./contract";
import { parseLawMap, type LawMap, type MapEdge, type MapNode } from "./lawmap";

/** Larger than any law map document (the file is read whole). */
const MAX_BYTES = 512 * 1024 * 1024;
export const LAWMAP_STAGE = "lawmap";
export const LAWMAP_FILE = "lawmap.json";

/** Runs of the lawmap stage that succeeded, newest first. */
export async function lawmapRuns(control: Pick<RunControl, "runs">): Promise<RunSummary[]> {
  return (await control.runs({ stage: LAWMAP_STAGE, status: "succeeded", limit: 100 })).filter((r) => r.stage === LAWMAP_STAGE && r.status === "succeeded");
}

/** The law map of a run: its `lawmap.json` read from the daemon. */
export async function loadRunMap(control: Pick<RunControl, "runFile">, runId: string): Promise<LawMap> {
  const file = await control.runFile(runId, LAWMAP_FILE, MAX_BYTES);
  if (file.truncated) throw new Error(`the law map of run ${runId} is larger than ${MAX_BYTES} bytes`);
  return parseLawMap(file.text);
}

export const edgeKey = (e: Pick<MapEdge, "src" | "dst" | "kind">): string => `${e.src}|${e.dst}|${e.kind}`;

/** 0 = in both, 1 = only in B (added), 2 = only in A (removed), 3 = in both with another count. */
export type EdgeStatus = 0 | 1 | 2 | 3;

export interface FindingChange {
  uid: string;
  title: string;
  a: number;
  b: number;
  /** Per finding source with a different count. */
  sources: { source: string; a: number; b: number }[];
}

export interface MapDiff {
  /** Laws of both maps (the data of B where a law is in both); edges of B, then those only in A. */
  union: LawMap;
  /** Per edge of `union.edges`. */
  status: EdgeStatus[];
  added: MapEdge[];
  removed: MapEdge[];
  /** Edges in both whose count changed, as [A, B]. */
  reweighted: [MapEdge, MapEdge][];
  addedLaws: MapNode[];
  removedLaws: MapNode[];
  findings: FindingChange[];
}

const total = (n: MapNode | undefined): number => Object.values(n?.findings ?? {}).reduce((s, f) => s + f.total, 0);

/** What changed from map A to map B: edges added, removed or counted differently, laws that appear or go, and laws
 *  whose review-candidate counts differ (a review candidate is not an error: the counts change with the input). */
export function diffMaps(a: LawMap, b: LawMap): MapDiff {
  const inA = new Map(a.edges.map((e) => [edgeKey(e), e]));
  const inB = new Map(b.edges.map((e) => [edgeKey(e), e]));
  const added: MapEdge[] = [], removed: MapEdge[] = [], reweighted: [MapEdge, MapEdge][] = [];
  const edges: MapEdge[] = [];
  const status: EdgeStatus[] = [];
  for (const e of b.edges) {
    const old = inA.get(edgeKey(e));
    edges.push(e);
    if (!old) { added.push(e); status.push(1); }
    else if (old.weight !== e.weight) { reweighted.push([old, e]); status.push(3); }
    else status.push(0);
  }
  for (const e of a.edges) {
    if (inB.has(edgeKey(e))) continue;
    removed.push(e);
    edges.push(e);
    status.push(2);
  }
  const addedLaws = b.nodes.filter((n) => !a.byUid.has(n.uid));
  const removedLaws = a.nodes.filter((n) => !b.byUid.has(n.uid));
  const nodes = [...b.nodes, ...removedLaws];
  const findings: FindingChange[] = [];
  for (const n of nodes) {
    const x = a.byUid.get(n.uid), y = b.byUid.get(n.uid);
    const names = new Set([...Object.keys(x?.findings ?? {}), ...Object.keys(y?.findings ?? {})]);
    const sources = [...names].map((s) => ({ source: s, a: x?.findings[s]?.total ?? 0, b: y?.findings[s]?.total ?? 0 })).filter((s) => s.a !== s.b);
    if (sources.length) findings.push({ uid: n.uid, title: n.title, a: total(x), b: total(y), sources });
  }
  findings.sort((p, q) => Math.abs(q.b - q.a) - Math.abs(p.b - p.a) || (p.uid < q.uid ? -1 : 1));
  const union: LawMap = {
    ...b, nodes, byUid: new Map(nodes.map((n) => [n.uid, n])), edges,
    domains: [...b.domains, ...a.domains.filter((d) => !b.domains.some((x) => x.id === d.id))],
    findingSources: { ...a.findingSources, ...b.findingSources },
  };
  return { union, status, added, removed, reweighted, addedLaws, removedLaws, findings };
}
