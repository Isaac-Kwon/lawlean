// SPDX-License-Identifier: Apache-2.0
// The "progress state view" of a job: a live excerpt (peek) of the step in progress, and the steps of a run's
// view.json. Pure functions; the limits are those of the daemon contract (daemon-api.md section 4).
import type { Peek, RunView } from "./contract";

/** The sender sends at most one peek in this many seconds. */
export const PEEK_EVERY = 10;
export const PEEK_MAX = { rows: 20, columns: 20, counts: 20, cell: 120, name: 40, title: 120, note: 240 } as const;

export interface PeekTable {
  title: string;
  step: string;
  note: string;
  /** Seconds since the peek was made; null when it carries no time. */
  age: number | null;
  /** Older than two sending intervals: the job may be between peeks or stuck. */
  stale: boolean;
  columns: string[];
  rows: string[][];
  counts: { name: string; value: number }[];
  /** There is nothing to show (no columns, rows or counts). */
  empty: boolean;
}

const clip = (s: string, n: number): string => (s.length > n ? s.slice(0, n - 1) + "…" : s);
const cell = (v: unknown): string => (v === null || v === undefined ? "" : clip(typeof v === "string" ? v : String(v), PEEK_MAX.cell));

/** Normalises a peek for display, enforcing the contract limits again (a client must not trust the sender). */
export function peekTable(peek: Peek | undefined | null, nowSec: number, live: boolean): PeekTable | null {
  if (!peek || typeof peek !== "object") return null;
  const columns = (peek.columns ?? []).slice(0, PEEK_MAX.columns).map((c) => clip(String(c), PEEK_MAX.name));
  const rows = (peek.rows ?? []).slice(-PEEK_MAX.rows).map((r) => (Array.isArray(r) ? r : []).slice(0, PEEK_MAX.columns).map(cell));
  const counts = Object.entries(peek.counts ?? {})
    .filter(([, v]) => typeof v === "number" && Number.isFinite(v))
    .slice(0, PEEK_MAX.counts)
    .map(([name, value]) => ({ name: clip(name, PEEK_MAX.name), value }));
  const age = typeof peek.t === "number" ? Math.max(0, Math.round(nowSec - peek.t)) : null;
  return {
    title: clip(peek.title ?? "", PEEK_MAX.title), step: peek.step ?? "", note: clip(peek.note ?? "", PEEK_MAX.note),
    age, stale: live && age !== null && age > 2 * PEEK_EVERY,
    columns, rows, counts, empty: !columns.length && !rows.length && !counts.length,
  };
}

export interface StepRow {
  id: string;
  title: string;
  status: string;
  counts: { name: string; value: number }[];
  note: string;
}

/** The steps of a run's view.json in the order they ran; Korean titles when asked and present. */
export function viewSteps(view: RunView | null | undefined, ko: boolean): StepRow[] {
  if (!view || view.schema !== "lawlean.view/v1" || !Array.isArray(view.steps)) return [];
  return view.steps.map((s) => ({
    id: s.id, title: (ko && s.title_ko) || s.title, status: s.status,
    counts: Object.entries(s.counts ?? {}).map(([name, value]) => ({ name, value })), note: s.note ?? "",
  }));
}
