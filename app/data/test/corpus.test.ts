// SPDX-License-Identifier: Apache-2.0
// The locator against the pipeline parser's hashes on a real export tree and the pinned corpus. Skipped unless
// both are named: LAWLEAN_EXPORT=<tree> LAWLEAN_CORPUS=<legalize-kr clone> npm test -- corpus
import { readFileSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { parseSource, unitHash } from "../src/lawtext";
import { parseJsonl, parseTsv } from "../src/parse";

const tree = process.env.LAWLEAN_EXPORT;
const corpus = process.env.LAWLEAN_CORPUS;

describe.skipIf(!tree || !corpus)("corpus agreement", () => {
  it("finds every exported unit with the same text", { timeout: 600_000 }, async () => {
    const read = (path: string) => readFileSync(join(tree!, path), "utf8");
    const exp = JSON.parse(read("export.json")) as { indexes: { laws: string[] } };
    const rows = exp.indexes.laws.flatMap((p) => parseTsv(read(p), p));
    let units = 0;
    let dates = 0;
    const differing: string[] = [];
    for (const row of rows) {
      const meta = JSON.parse(read(`laws/${row.law_uid}/meta.json`)) as { source: { file: string }; files: { units: string[] } };
      const src = parseSource(readFileSync(join(corpus!, meta.source.file), "utf8"), row.law_uid!);
      if (src.promulgated !== (row.promulgated || row.issued || null) || src.effective !== (row.effective || null)) dates++;
      for (const u of meta.files.units.flatMap((p) => parseJsonl<{ uid: string; hash: string }>(read(p), p))) {
        units++;
        const hashes = await Promise.all((src.units.get(u.uid) ?? []).map((c) => unitHash(c.kind, c.title, c.text)));
        if (!hashes.includes(u.hash)) differing.push(u.uid);
      }
    }
    console.log(`${rows.length} laws, ${units} units: ${differing.length} units differ, ${dates} laws with other dates`);
    expect({ differing: differing.slice(0, 20), dates }).toEqual({ differing: [], dates: 0 });
  });
});
