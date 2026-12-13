// SPDX-License-Identifier: Apache-2.0
// Statistics queries over the public tables of export.md §7. The same SQL runs in the daemon (DuckDB) and in the
// browser (DuckDB-WASM), so only functions both builds have are used.
import type { SqlValue, StatsQuery } from "./contract";

export interface StatsFilter {
  /** An article matches when its text has every one of these (each may sit in any of its units). */
  include: string[];
  /** ... and none of these. */
  exclude: string[];
  /** Keep articles with at least one norm of these kinds; empty for no restriction. */
  normKinds: string[];
  /** Law categories (laws.kind); empty for all. */
  lawKinds: string[];
}

export const NORM_KINDS = ["obligation", "prohibition", "permission", "power", "exemption"];

/** Phrases separated by commas or line breaks; phrases may contain spaces. */
export const phrases = (s: string): string[] => s.split(/[,\n]/).map((p) => p.trim()).filter(Boolean);

const marks = (n: number) => Array(n).fill("?").join(", ");

/** The `sel` table of matching articles, with its parameters. */
export function selection(f: StatsFilter): { sql: string; params: SqlValue[] } {
  const where = ["u.kind = 'article'", "NOT u.deleted"];
  const params: SqlValue[] = [];
  if (f.lawKinds.length) {
    where.push(`l.kind IN (${marks(f.lawKinds.length)})`);
    params.push(...f.lawKinds);
  }
  for (const [op, list] of [["IN", f.include], ["NOT IN", f.exclude]] as const) {
    for (const phrase of list) {
      where.push(`u.uid ${op} (SELECT article FROM units WHERE contains(text, ?) AND article IS NOT NULL)`);
      params.push(phrase);
    }
  }
  if (f.normKinds.length) {
    where.push(`u.uid IN (SELECT article FROM sym_norms WHERE kind IN (${marks(f.normKinds.length)}))`);
    params.push(...f.normKinds);
  }
  return {
    sql: "WITH sel AS (SELECT u.uid AS article, u.law_uid, u.title, l.title AS law_title, l.kind FROM units u " +
      `JOIN laws l ON l.law_uid = u.law_uid WHERE ${where.join(" AND ")})`,
    params,
  };
}

const AGGREGATES = {
  totals: "SELECT count(*) AS articles, count(DISTINCT law_uid) AS laws FROM sel",
  byKind: "SELECT kind, count(*) AS articles, count(DISTINCT law_uid) AS laws FROM sel GROUP BY kind ORDER BY articles DESC, kind",
  byLaw: "SELECT law_uid, law_title, count(*) AS articles FROM sel GROUP BY law_uid, law_title ORDER BY articles DESC, law_uid",
  byNorm: "SELECT n.kind, count(*) AS norms, count(DISTINCT n.article) AS articles FROM sym_norms n " +
    "JOIN sel ON sel.article = n.article GROUP BY n.kind ORDER BY norms DESC, n.kind",
  matches: "SELECT article, law_title, title FROM sel ORDER BY law_uid, article",
} as const;

export type Aggregate = keyof typeof AGGREGATES;

const LIMITS: Record<Aggregate, number> = { totals: 1, byKind: 100, byLaw: 30, byNorm: 50, matches: 200 };

export function statsQueries(f: StatsFilter): Record<Aggregate, StatsQuery> {
  const { sql, params } = selection(f);
  return Object.fromEntries(Object.entries(AGGREGATES).map(([name, body]) =>
    [name, { sql: `${sql} ${body}`, params, limit: LIMITS[name as Aggregate] }])) as Record<Aggregate, StatsQuery>;
}
