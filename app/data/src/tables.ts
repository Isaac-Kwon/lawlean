// SPDX-License-Identifier: Apache-2.0
// Run outputs (CSV, JSONL, JSON) as one table shape, for the analysis view.
import type { StatsResult } from "./contract";

export function parseCsv(text: string): string[][] {
  const rows: string[][] = [];
  let row: string[] = [];
  let cell = "";
  let quoted = false;
  for (let i = 0; i < text.length; i++) {
    const c = text[i]!;
    if (quoted) {
      if (c === '"' && text[i + 1] === '"') cell += text[++i];
      else if (c === '"') quoted = false;
      else cell += c;
    } else if (c === '"' && !cell) quoted = true;
    else if (c === ",") {
      row.push(cell);
      cell = "";
    } else if (c === "\n") {
      row.push(cell.replace(/\r$/, ""));
      rows.push(row);
      row = [];
      cell = "";
    } else cell += c;
  }
  if (cell || row.length) rows.push([...row, cell]);
  return rows;
}

const table = (names: string[], rows: unknown[][], truncated: boolean): StatsResult =>
  ({ columns: names.map((name) => ({ name, type: "VARCHAR" })), rows, truncated, elapsed_ms: 0 });

const cell = (v: unknown) => (v !== null && typeof v === "object" ? JSON.stringify(v) : (v ?? null));

function objects(list: Record<string, unknown>[], truncated: boolean): StatsResult {
  const names = [...new Set(list.flatMap((o) => Object.keys(o)))];
  return table(names, list.map((o) => names.map((n) => cell(o[n]))), truncated);
}

/** null when the file is not a table this view understands. A cut file loses its last, partial line. */
export function parseTable(path: string, text: string, truncated: boolean): StatsResult | null {
  const whole = truncated ? text.slice(0, text.lastIndexOf("\n") + 1) : text;
  try {
    if (path.endsWith(".csv")) {
      const [head, ...rows] = parseCsv(whole.replace(/^﻿/, ""));
      return head ? table(head, rows, truncated) : null;
    }
    if (path.endsWith(".jsonl")) return objects(whole.split("\n").filter(Boolean).map((l) => JSON.parse(l) as Record<string, unknown>), truncated);
    if (path.endsWith(".json") && !truncated) {
      const doc = JSON.parse(whole) as unknown;
      // conflicts.json and similar: the one array of objects in the document.
      const list = Array.isArray(doc) ? doc : Object.values(doc as object).find(Array.isArray);
      return list?.every((x) => x !== null && typeof x === "object") ? objects(list as Record<string, unknown>[], false) : null;
    }
  } catch {
    return null;
  }
  return null;
}

/** Rows with a cell containing the text. */
export const filterRows = (r: StatsResult, text: string, limit: number): StatsResult => {
  const q = text.toLowerCase();
  const rows = q ? r.rows.filter((row) => row.some((v) => String(v ?? "").toLowerCase().includes(q))) : r.rows;
  return { ...r, rows: rows.slice(0, limit), truncated: r.truncated || rows.length > limit };
};
