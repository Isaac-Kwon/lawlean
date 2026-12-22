// SPDX-License-Identifier: Apache-2.0
// The analyses fixture tree is written by scripts/make-analyses-fixtures.py (not by hand). This test checks that its
// manifest describes the files on disk, so a partial regeneration (one file rewritten, the manifest left) is caught.
import { createHash } from "node:crypto";
import { readFileSync, readdirSync } from "node:fs";
import { join, resolve } from "node:path";
import { describe, expect, it } from "vitest";

const ROOT = resolve(__dirname, "../fixtures/export/analyses");
const manifest = JSON.parse(readFileSync(join(ROOT, "manifest.json"), "utf8")) as {
  files: { path: string; family: string; bytes: number; sha256: string }[];
  by_family: Record<string, { bytes: number; files: number }>;
  total: { bytes?: number; files?: number };
};

function walk(dir: string, rel = ""): string[] {
  return readdirSync(join(dir, rel), { withFileTypes: true }).flatMap((e) =>
    e.isDirectory() ? walk(dir, `${rel}${e.name}/`) : [`${rel}${e.name}`]);
}

describe("analyses fixtures vs manifest.json", () => {
  it("lists every file of the tree and no other", () => {
    expect(manifest.files.map((f) => f.path).sort()).toEqual(walk(ROOT).filter((p) => p !== "manifest.json").sort());
  });
  it("records the byte count and sha256 of each file", () => {
    for (const f of manifest.files) {
      const body = readFileSync(join(ROOT, f.path));
      expect({ path: f.path, bytes: body.length, sha256: createHash("sha256").update(body).digest("hex") })
        .toEqual({ path: f.path, bytes: f.bytes, sha256: f.sha256 });
    }
  });
  it("sums the per-family counts from the file list", () => {
    for (const [fam, v] of Object.entries(manifest.by_family)) {
      const fs = manifest.files.filter((f) => f.family === fam);
      expect({ fam, files: fs.length, bytes: fs.reduce((a, f) => a + f.bytes, 0) }).toEqual({ fam, files: v.files, bytes: v.bytes });
    }
    expect(manifest.files.length).toBe(manifest.total.files ?? manifest.files.length);
  });
  it("includes the court status family, rebuilt by the generator", () => {
    expect(manifest.by_family.re_status?.files).toBe(2);
  });
});
