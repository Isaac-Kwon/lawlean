// SPDX-License-Identifier: Apache-2.0
// Pure parsing and path rules for the interpretation outputs (`interp/` of the data repository, interp-export.md).
import type { InterpEntry, InterpFile, InterpIndex, InterpLaw, InterpPart, InterpProvenance, InterpStages, InterpTrack } from "./contract";

const isObj = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null && !Array.isArray(v);
const num = (v: unknown): number => (typeof v === "number" && Number.isFinite(v) ? v : 0);
const str = (v: unknown): string => (typeof v === "string" ? v : "");
const HEX = /^[0-9a-f]{64}$/;

/** Repositories that hold the files; the viewer links to a file there when the site does not carry it. */
export const DATA_REPO_TREE = "https://github.com/Isaac-Kwon/lawlean-data/tree/main/";
export const LEAN_REPO_TREE = "https://github.com/Isaac-Kwon/lawlean-lean/tree/main/";

/** A path component of raw message batches (build_site.py PAGES_SKIP_DIR); the Pages site leaves such files out. */
export const BATCH_DIR = "batches";

/** Shown first in a file viewer; the rest on request. */
export const TEXT_CAP = 200_000;

export function parseIndex(json: unknown): InterpIndex | null {
  if (!isObj(json) || !str(json.schema).startsWith("lawlean.interp-export-index/")) return null;
  const laws: Record<string, number> = {};
  if (isObj(json.laws)) for (const [k, v] of Object.entries(json.laws)) laws[k] = num(v);
  const list = (v: unknown): string[] => (Array.isArray(v) ? v.filter((x): x is string => typeof x === "string") : []);
  const split = isObj(json.lean_split) && str(json.lean_split.url) ? { url: str(json.lean_split.url), blobs: num(json.lean_split.blobs) } : undefined;
  const aliases: Record<string, string> = {};
  if (isObj(json.aliases)) for (const [k, v] of Object.entries(json.aliases)) if (typeof v === "string" && v) aliases[k] = v;
  return { schema: str(json.schema), tracks: list(json.tracks), studies: list(json.studies), laws, blobs: num(json.blobs), ...(Object.keys(aliases).length ? { aliases } : {}), ...(split ? { lean_split: split } : {}) };
}

export function parseProvenance(json: unknown): InterpProvenance | null {
  return isObj(json) ? (json as InterpProvenance) : null;
}

function parsePart(v: unknown): InterpPart | null {
  if (!isObj(v) || !HEX.test(str(v.sha256))) return null;
  return { blob: str(v.blob), sha256: str(v.sha256), size: num(v.size), lines: num(v.lines), ...(str(v.law) ? { law: str(v.law) } : {}) };
}

function parseFile(v: unknown): InterpFile | null {
  if (!isObj(v) || !str(v.path) || !HEX.test(str(v.sha256))) return null;
  const file: InterpFile = { path: str(v.path), sha256: str(v.sha256), size: num(v.size), lines: num(v.lines) };
  if (isObj(v.split) && Array.isArray(v.split.parts)) {
    const parts = v.split.parts.map(parsePart).filter((p): p is InterpPart => p !== null);
    file.split = { by: str(v.split.by), parts, ...(typeof v.split.whole_sha256 === "string" ? { whole_sha256: v.split.whole_sha256 } : {}), ...(typeof v.split.whole_size === "number" ? { whole_size: v.split.whole_size } : {}) };
  }
  return file;
}

function parseEntry(v: unknown): InterpEntry | null {
  if (!isObj(v) || !str(v.stage)) return null;
  const c = isObj(v.counts) ? v.counts : {};
  const d = isObj(v.diff) ? v.diff : null;
  const m = isObj(v.manifest) && HEX.test(str(v.manifest.sha256)) ? { sha256: str(v.manifest.sha256), size: num(v.manifest.size) } : null;
  return {
    stage: str(v.stage), run_id: str(v.run_id), producer: str(v.producer), model: str(v.model), date: str(v.date),
    status: str(v.status), placed_by: str(v.placed_by),
    counts: { bytes: num(c.bytes), files: num(c.files), lines: num(c.lines) },
    diff: d ? { added: num(d.added), removed: num(d.removed), changed: num(d.changed), unchanged: num(d.unchanged), lines_added: num(d.lines_added), lines_removed: num(d.lines_removed) } : null,
    files: (Array.isArray(v.files) ? v.files : []).map(parseFile).filter((f): f is InterpFile => f !== null),
    manifest: m,
  };
}

/** `stages.json` of a law track or a study stage. Entries stay in file order (chronological). */
export function parseStages(json: unknown): InterpStages | null {
  if (!isObj(json) || !str(json.schema).startsWith("lawlean.interp-export-stages/") || !Array.isArray(json.entries)) return null;
  return {
    ...(str(json.section) ? { section: str(json.section) } : {}),
    ...(str(json.stage) ? { stage: str(json.stage) } : {}),
    entries: json.entries.map(parseEntry).filter((e): e is InterpEntry => e !== null),
  };
}

/** Laws of the index with the tracks present, each in the order of `index.tracks` (unknown tracks last), laws sorted. */
export function lawsOf(index: InterpIndex): InterpLaw[] {
  const byLaw = new Map<string, InterpLaw["tracks"]>();
  for (const [key, entries] of Object.entries(index.laws)) {
    const cut = key.lastIndexOf("/");
    if (cut <= 0) continue;
    const law = key.slice(0, cut);
    const track = key.slice(cut + 1);
    (byLaw.get(law) ?? byLaw.set(law, []).get(law)!).push({ track, entries });
  }
  const rank = (t: InterpTrack) => {
    const i = index.tracks.indexOf(t);
    return i < 0 ? index.tracks.length : i;
  };
  return [...byLaw]
    .map(([law, tracks]) => ({ law, tracks: tracks.sort((a, b) => rank(a.track) - rank(b.track) || (a.track < b.track ? -1 : 1)) }))
    .sort((a, b) => (a.law < b.law ? -1 : a.law > b.law ? 1 : 0));
}

/** Tracks that have outputs for a law, in index order. */
export const tracksOf = (index: InterpIndex, law: string): InterpLaw["tracks"] => lawsOf(index).find((l) => l.law === law)?.tracks ?? [];

/** Whether a stored file is Lean: those blobs are in the Lean tree. */
export const isLeanPath = (path: string): boolean => path.endsWith(".lean");

/** Whether the Pages site leaves the file out (raw message batches stay in the repository). */
export const isBatchPath = (path: string): boolean => path.split("/").slice(0, -1).includes(BATCH_DIR);

/** Path of a blob relative to `interp/`. The study section is its own domain. */
export const blobRel = (track: InterpTrack | "studies", sha256: string): string => `blobs/${track}/${sha256.slice(0, 2)}/${sha256}`;

/** Link to a stored file in its repository. */
export function repoUrl(track: InterpTrack | "studies", sha256: string, path: string): string {
  return (isLeanPath(path) ? LEAN_REPO_TREE : DATA_REPO_TREE) + "interp/" + blobRel(track, sha256);
}

export type TextKind = "lean" | "json" | "jsonl" | "tsv" | "md" | "text";

export function textKind(path: string): TextKind {
  const ext = path.split("/").pop()!.split(".").pop()!.toLowerCase();
  return ext === "lean" ? "lean" : ext === "json" ? "json" : ext === "jsonl" ? "jsonl" : ext === "tsv" ? "tsv" : ext === "md" ? "md" : "text";
}

/** The first `cap` characters, cut at a line end where there is one. */
export function capText(text: string, cap = TEXT_CAP): { shown: string; truncated: boolean; total: number } {
  if (text.length <= cap) return { shown: text, truncated: false, total: text.length };
  const cut = text.lastIndexOf("\n", cap);
  return { shown: text.slice(0, cut > cap / 2 ? cut : cap), truncated: true, total: text.length };
}

export function formatBytes(n: number): string {
  if (n < 1024) return `${n} B`;
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`;
  if (n < 1024 ** 3) return `${(n / 1024 ** 2).toFixed(1)} MB`;
  return `${(n / 1024 ** 3).toFixed(2)} GB`;
}

/**
 * The six codes and the constitution under their slugs (lawlean/codes/units.py ASCII), with the titles of their laws. Used
 * only when the index has no `aliases` (exports before they were written); the uid is found by title in the law index.
 */
export const CODE_TITLES: Readonly<Record<string, readonly string[]>> = {
  constitution: ["대한민국헌법", "헌법"], civil: ["민법"], commercial: ["상법"], criminal: ["형법"],
  civil_procedure: ["민사소송법"], criminal_procedure: ["형사소송법"],
};

/** Slug to uid by exact title; a title that is not unique among laws of the kinds 법률/헌법 is left out. */
export function aliasesByTitle(laws: { law_uid: string; title: string; kind: string }[]): Record<string, string> {
  const out: Record<string, string> = {};
  for (const [slug, titles] of Object.entries(CODE_TITLES)) {
    for (const title of titles) {
      const hit = laws.filter((l) => l.title === title && (l.kind === "법률" || l.kind === "헌법"));
      if (hit.length === 1) {
        out[slug] = hit[0]!.law_uid;
        break;
      }
    }
  }
  return out;
}

/** Index keys whose outputs belong on the page of `uid`: the uid, then the slugs that are aliases of it. */
export const keysFor = (uid: string, aliases: Record<string, string>): string[] => [uid, ...Object.keys(aliases).filter((s) => aliases[s] === uid && s !== uid).sort()];
