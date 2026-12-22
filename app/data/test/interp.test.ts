// SPDX-License-Identifier: Apache-2.0
import { existsSync, readFileSync } from "node:fs";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { gzipSync } from "node:zlib";
import { describe, expect, it } from "vitest";
import { DaemonSource } from "../src/daemon";
import {
  blobRel, capText, formatBytes, isBatchPath, isLeanPath, lawsOf, parseIndex, parseStages, repoUrl, textKind, tracksOf,
} from "../src/interp";
import { StaticSource, type Fetch } from "../src/static";
import { aliasesByTitle, keysFor } from "../src/interp";
import { BASE, fileFetch, fixtureSource } from "./helpers";

const DATA = "http://data.test/interp/data/";
const root = join(import.meta.dirname, "..", "fixtures", "interp");
const json = (path: string) => JSON.parse(readFileSync(join(root, path), "utf8")) as unknown;

/** The two trees of the fixture; `packed` serves every file of interp/ as `.gz` and says so in export.json. */
function served(packed: boolean): Fetch {
  return async (url) => {
    const rel = url.replace("http://data.test/", "");
    const [tree, ...rest] = rel.split("/").slice(1);
    const path = rest.join("/");
    const file = join(root, tree!, ...decodeURIComponent(path).replace(/\.gz$/, "").split("/"));
    if (!existsSync(file) || (packed && path.startsWith("interp/") && !path.endsWith(".gz")) || (!packed && path.endsWith(".gz"))) {
      return new Response("", { status: 404 });
    }
    let body = await readFile(file);
    if (packed && path.startsWith("interp/")) body = gzipSync(body);
    if (packed && path === "export.json") body = Buffer.from(JSON.stringify({ ...JSON.parse(body.toString()), encoding: "gzip" }));
    return new Response(new Uint8Array(body));
  };
}

describe("interp parsing", () => {
  it("reads the index and lists laws with their tracks", () => {
    const index = parseIndex(json("data/interp/index.json"))!;
    expect(index.tracks).toEqual(["harness", "batch", "haiku", "free"]);
    expect(index.studies).toEqual(["modal_label"]);
    expect(lawsOf(index)).toEqual([
      { law: "L000001", tracks: [{ track: "haiku", entries: 1 }] },
      { law: "civil", tracks: [{ track: "free", entries: 1 }] },
    ]);
    expect(tracksOf(index, "civil").map((x) => x.track)).toEqual(["free"]);
    expect(tracksOf(index, "nothing")).toEqual([]);
    expect(index.lean_split?.url).toBe("../lean/");
    expect(index.aliases?.civil).toBe("L011357");
    expect(Object.keys(index.aliases!).sort()).toEqual(["civil", "civil_procedure", "commercial", "constitution", "criminal", "criminal_procedure"]);
  });

  it("rejects other documents and skips malformed entries", () => {
    expect(parseIndex({ schema: "lawlean.export/v2" })).toBeNull();
    expect(parseIndex(null)).toBeNull();
    expect(parseStages({ schema: "x" })).toBeNull();
    const st = parseStages({ schema: "lawlean.interp-export-stages/v1", entries: [{ stage: "a", files: [{ path: "p", sha256: "zz" }] }, 3, { nostage: 1 }] })!;
    expect(st.entries).toHaveLength(1);
    expect(st.entries[0]!.files).toEqual([]);
    expect(st.entries[0]!.diff).toBeNull();
  });

  it("parses stage entries, files and split parts of the fixture", () => {
    const entries = parseStages(json("data/interp/laws/L000001/haiku/stages.json"))!.entries;
    expect(entries).toHaveLength(1);
    const e = entries[0]!;
    expect(e).toMatchObject({ stage: "sym_run", producer: "haiku", model: "claude-haiku-5-5", status: "synthesised" });
    expect(e.counts.files).toBe(e.files.length);
    const answers = e.files.find((f) => f.path === "answers.jsonl")!;
    expect(answers.split!.by).toBe("law");
    expect(answers.split!.parts.length).toBeGreaterThan(1);
    expect(answers.split!.parts[0]!.law).toBe("L000001");
  });

  it("applies the path rules", () => {
    expect(isLeanPath("lean/L000001.lean")).toBe(true);
    expect(isLeanPath("lean/L000001.json")).toBe(false);
    expect(isBatchPath("batches/b1.jsonl")).toBe(true);
    expect(isBatchPath("sym_run/x/batches/b1.jsonl")).toBe(true);
    expect(isBatchPath("batches")).toBe(false);
    expect(blobRel("haiku", "ab" + "c".repeat(62))).toBe(`blobs/haiku/ab/ab${"c".repeat(62)}`);
    expect(repoUrl("free", "ab" + "0".repeat(62), "x.lean")).toMatch(/lawlean-lean\/tree\/main\/interp\/blobs\/free\/ab\//);
    expect(repoUrl("haiku", "ab" + "0".repeat(62), "batches/b.jsonl")).toMatch(/lawlean-data\/tree\/main\/interp\/blobs\/haiku\/ab\//);
    expect(textKind("a/b.LEAN")).toBe("lean");
    expect(textKind("a/b.md")).toBe("md");
    expect(textKind("a/b")).toBe("text");
  });

  it("caps text at a line end and formats sizes", () => {
    const text = Array.from({ length: 100 }, (_, i) => `line ${i}`).join("\n");
    const c = capText(text, 50);
    expect(c.truncated).toBe(true);
    expect(c.shown.endsWith("line 6")).toBe(true);
    expect(capText("short", 50)).toEqual({ shown: "short", truncated: false, total: 5 });
    expect(formatBytes(512)).toBe("512 B");
    expect(formatBytes(2048)).toBe("2.0 KB");
    expect(formatBytes(3 * 1024 ** 2)).toBe("3.0 MB");
  });
});

describe.each([[false], [true]])("StaticSource interp (packed: %s)", (packed) => {
  const source = () => new StaticSource(DATA, served(packed));

  it("reads index, provenance, laws, stages and studies", async () => {
    const s = source();
    expect((await s.interpIndex())!.tracks).toContain("haiku");
    expect((await s.interpProvenance())!.run_ids!.free).toHaveLength(1);
    expect((await s.interpLaws()).map((l) => l.law)).toEqual(["L000001", "civil"]);
    const free = await s.interpStages("civil", "free");
    expect(free).toHaveLength(1);
    expect(free[0]!.files.map((f) => f.path).sort()).toEqual(["NOTES.md", "coverage.tsv", "lean/Civil.lean"].sort());
    expect(free[0]!.manifest!.size).toBeGreaterThan(0);
    expect(await s.interpStages("civil", "haiku")).toEqual([]);
    expect(await s.interpStages("../x", "free")).toEqual([]);
    expect(await s.interpStudies()).toEqual(["modal_label"]);
    expect((await s.interpStudy("modal_label"))[0]!.producer).toBe("fable-agent");
    expect(await s.interpStudy("unknown")).toEqual([]);
  });

  it("reads non-Lean blobs from the data tree and Lean blobs from the Lean tree", async () => {
    const s = source();
    const entry = (await s.interpStages("civil", "free"))[0]!;
    const notes = entry.files.find((f) => f.path === "NOTES.md")!;
    const md = await s.interpBlob("free", notes);
    expect(md).toMatchObject({ kind: "text" });
    expect((md as { text: string }).text).toContain("Free conversion");
    const lean = entry.files.find((f) => f.path.endsWith(".lean"))!;
    const code = await s.interpBlob("free", lean);
    expect((code as { text: string }).text).toContain("def civil_a1");
    const study = (await s.interpStudy("modal_label"))[0]!.files.find((f) => f.path === "labels.jsonl")!;
    expect((await s.interpBlob("studies", study) as { text: string }).text).toContain("L000001.A1");
  });

  it("reads one part of a split file and flags batches as repository-only without fetching them", async () => {
    const seen: string[] = [];
    const inner = served(packed);
    const s = new StaticSource(DATA, (url) => (seen.push(url), inner(url)));
    const entry = (await s.interpStages("L000001", "haiku"))[0]!;
    const answers = entry.files.find((f) => f.path === "answers.jsonl")!;
    const part = answers.split!.parts[0]!;
    const got = await s.interpBlob("haiku", { path: "answers.jsonl", sha256: part.sha256 });
    expect((got as { text: string }).text.split("\n").filter(Boolean)).toHaveLength(part.lines);
    const batch = entry.files.find((f) => f.path === "batches/b1.jsonl")!;
    const skipped = await s.interpBlob("haiku", batch);
    expect(skipped).toEqual({ kind: "repo_only", url: expect.stringContaining(`lawlean-data/tree/main/interp/blobs/haiku/${batch.sha256.slice(0, 2)}/${batch.sha256}`) });
    expect(seen.some((u) => u.includes(batch.sha256))).toBe(false);
  });

  it("answers missing blobs and a missing Lean tree without throwing", async () => {
    const s = source();
    expect(await s.interpBlob("free", { path: "x.md", sha256: "0".repeat(64) })).toMatchObject({ kind: "missing" });
    expect(await s.interpBlob("free", { path: "x.md", sha256: "nope" })).toMatchObject({ kind: "missing" });
    const noLean = new StaticSource(DATA, (url) => (url.includes("/lean/") ? Promise.resolve(new Response("", { status: 404 })) : served(packed)(url)));
    const lean = (await noLean.interpStages("civil", "free"))[0]!.files.find((f) => f.path.endsWith(".lean"))!;
    expect(await noLean.interpBlob("free", lean)).toMatchObject({ kind: "missing", message: expect.stringContaining("Lean") });
  });
});

describe("law pages merge the tracks filed under slugs", () => {
  /** The main fixtures (laws.tsv with L011357 titled 민법) plus the interp fixture, its `aliases` kept or removed. */
  function mixed(withAliases: boolean): StaticSource {
    const fetchMixed: Fetch = async (url) => {
      const rel = url.slice(BASE.length);
      if (rel.startsWith("interp/")) {
        let text = readFileSync(join(root, "data", ...rel.split("/")), "utf8");
        if (rel === "interp/index.json" && !withAliases) {
          const doc = JSON.parse(text) as Record<string, unknown>;
          delete doc.aliases;
          text = JSON.stringify(doc);
        }
        return new Response(text);
      }
      const res = await fileFetch(url);
      return rel === "index/laws.tsv" ? new Response((await res.text()).replace("개인정보 보호법\t법률", "민법\t법률")) : res;
    };
    return new StaticSource(BASE, fetchMixed);
  }

  it.each([[true], [false]])("L011357 gets the civil code's outputs (aliases in the index: %s)", async (withAliases) => {
    const s = mixed(withAliases);
    expect((await s.interpAliases()).civil).toBe("L011357");
    const tracks = await s.interpLawTracks("L011357");
    expect(tracks.map((t) => t.track)).toEqual(["free"]);
    expect(tracks[0]!.entries.map((e) => e.key)).toEqual(["civil"]);
    expect(tracks[0]!.entries[0]!.stage).toBe("f6_noharness");
    // a law that has its own key and no alias keeps only its own tracks
    expect((await s.interpLawTracks("L000001")).map((t) => t.track)).toEqual(["haiku"]);
    expect(await s.interpLawTracks("L011468")).toEqual([]);
  });

  it("shows a law's tracks filed under its uid (older export) and under its slug (one key per law) together", async () => {
    const entry = (run: string, date: string) => ({
      stage: "sym_run", run_id: run, producer: "haiku", model: "m", date, status: "ok", placed_by: "x",
      counts: { files: 0, bytes: 0, lines: 0 }, diff: null, files: [], manifest: null,
    });
    const stages = (track: string, entries: unknown[]) => JSON.stringify({ schema: "lawlean.interp-export-stages/v1", track, entries });
    const docs: Record<string, string> = {
      "interp/index.json": JSON.stringify({ schema: "lawlean.interp-export-index/v1", tracks: ["harness", "batch", "haiku", "free"], studies: [],
        laws: { "L011357/haiku": 1, "civil/haiku": 1, "civil/batch": 1 }, aliases: { civil: "L011357" }, blobs: 0 }),
      "interp/laws/L011357/haiku/stages.json": stages("haiku", [entry("old-uid-run", "2026-12-12T00:00:00")]),
      "interp/laws/civil/haiku/stages.json": stages("haiku", [entry("new-slug-run", "2026-12-20T00:00:00")]),
      "interp/laws/civil/batch/stages.json": stages("batch", [entry("batch-run", "2026-12-15T00:00:00")]),
    };
    const fetchDocs: Fetch = async (url) => {
      const rel = url.slice(BASE.length);
      if (rel.startsWith("interp/")) return rel in docs ? new Response(docs[rel]) : new Response("", { status: 404 });
      return fileFetch(url);
    };
    const tracks = await new StaticSource(BASE, fetchDocs).interpLawTracks("L011357");
    expect(tracks.map((t) => t.track)).toEqual(["batch", "haiku"]);
    const haiku = tracks.find((t) => t.track === "haiku")!;
    expect(haiku.entries.map((e) => [e.run_id, e.key])).toEqual([["old-uid-run", "L011357"], ["new-slug-run", "civil"]]);
  });

  it("merges own and aliased entries of one track, in date order", () => {
    expect(keysFor("L1", { civil: "L1", criminal: "L2", a: "L1" })).toEqual(["L1", "a", "civil"]);
    expect(keysFor("L1", {})).toEqual(["L1"]);
  });

  it("finds codes by title and drops ambiguous ones", () => {
    const laws = [
      { law_uid: "L1", title: "민법", kind: "법률" }, { law_uid: "L2", title: "민법", kind: "군정법령" },
      { law_uid: "L3", title: "대한민국헌법", kind: "헌법" }, { law_uid: "L4", title: "형법", kind: "법률" }, { law_uid: "L5", title: "형법", kind: "법률" },
    ];
    expect(aliasesByTitle(laws)).toEqual({ civil: "L1", constitution: "L3" });
  });

  it("has no aliases for a data set without interp", async () => {
    expect(await fixtureSource().interpAliases()).toEqual({});
    expect(await fixtureSource().interpLawTracks("L011357")).toEqual([]);
  });
});

describe("data sets without interp", () => {
  it("gives empty results, not errors", async () => {
    const s = fixtureSource();
    expect(await s.interpIndex()).toBeNull();
    expect(await s.interpProvenance()).toBeNull();
    expect(await s.interpLaws()).toEqual([]);
    expect(await s.interpStages("L011357", "free")).toEqual([]);
    expect(await s.interpStudies()).toEqual([]);
    expect(await s.interpStudy("modal_label")).toEqual([]);
  });

  it("is empty in the daemon source", async () => {
    const d = new DaemonSource(1, () => Promise.reject(new Error("must not be called")));
    expect(await d.interpIndex()).toBeNull();
    expect(await d.interpLaws()).toEqual([]);
    expect(await d.interpAliases()).toEqual({});
    expect(await d.interpLawTracks("L011357")).toEqual([]);
    expect(await d.interpStudies()).toEqual([]);
    expect(await d.interpBlob()).toMatchObject({ kind: "missing" });
  });
});

// Optional: LAWLEAN_INTERP_DATA = a local copy of the data repository's interp/ directory (the real exporter output).
const REAL = process.env.LAWLEAN_INTERP_DATA;
describe.skipIf(!REAL)("real exporter output", () => {
  it("parses a haiku law and a free law", () => {
    const read = (p: string) => JSON.parse(readFileSync(join(REAL!, p), "utf8")) as unknown;
    const index = parseIndex(read("index.json"))!;
    expect(lawsOf(index).length).toBeGreaterThan(1000);
    const haiku = parseStages(read("laws/L000001/haiku/stages.json"))!;
    expect(haiku.entries.length).toBeGreaterThan(0);
    expect(haiku.entries.every((e) => e.files.length > 0)).toBe(true);
    const free = lawsOf(index).find((l) => l.tracks.some((t) => t.track === "free"))!;
    const entries = parseStages(read(`laws/${free.law}/free/stages.json`))!.entries;
    expect(entries.length).toBeGreaterThan(0);
    for (const study of index.studies) expect(parseStages(read(`studies/${study}/stages.json`))!.entries.length).toBeGreaterThan(0);
  });

  it("reads blobs through StaticSource, Lean ones from the sibling Lean tree", async () => {
    const workspace = join(REAL!, "..", "..");
    const fetchReal: Fetch = async (url) => {
      const file = join(workspace, decodeURIComponent(url.replace("http://data.test/", "")));
      return existsSync(file) ? new Response(new Uint8Array(await readFile(file))) : new Response("", { status: 404 });
    };
    const s = new StaticSource("http://data.test/lawlean-data/", fetchReal);
    const entry = (await s.interpStages("L000001", "haiku"))[0]!;
    const lean = entry.files.find((f) => f.path.endsWith(".lean"))!;
    const code = await s.interpBlob("haiku", lean);
    expect(code.kind).toBe("text");
    const json = entry.files.find((f) => f.path.endsWith(".json") && !f.split)!;
    expect((await s.interpBlob("haiku", json)).kind).toBe("text");
    const free = (await s.interpLaws()).find((l) => l.tracks.some((x) => x.track === "free"))!;
    const fe = (await s.interpStages(free.law, "free"))[0]!;
    expect((await s.interpBlob("free", fe.files[0]!)).kind).toMatch(/text|repo_only/);
  });
});
