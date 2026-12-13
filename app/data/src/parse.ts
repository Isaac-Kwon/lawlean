// SPDX-License-Identifier: Apache-2.0
// The two line formats of the export tree (export.md §2, §6).
import { DataSourceError } from "./contract";

const bad = (path: string, what: string) => new DataSourceError("bad_data", `${path}: ${what}`);

export function parseJsonl<T>(text: string, path: string): T[] {
  return text.split("\n").filter(Boolean).map((line, i) => {
    try {
      return JSON.parse(line) as T;
    } catch {
      throw bad(path, `line ${i + 1} is not JSON`);
    }
  });
}

const unescape = (s: string) => s.replace(/\\([tn\\])/g, (_, c) => (c === "t" ? "\t" : c === "n" ? "\n" : "\\"));

/** Rows of one TSV shard as header -> field objects. */
export function parseTsv(text: string, path: string): Record<string, string>[] {
  const lines = text.split("\n");
  if (lines.at(-1) === "") lines.pop();
  const header = lines.shift()?.split("\t");
  if (!header) throw bad(path, "empty TSV");
  return lines.map((line, i) => {
    const fields = line.split("\t");
    if (fields.length !== header.length) throw bad(path, `row ${i + 1} has ${fields.length} fields`);
    return Object.fromEntries(header.map((h, j) => [h, unescape(fields[j]!)]));
  });
}
