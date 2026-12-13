// SPDX-License-Identifier: Apache-2.0
// Analyses that need only the public query tables, so they work on the web and in the desktop app alike.
// What they list are review candidates.
import type { SqlValue, StatsQuery } from "./contract";

/** Open-texture phrases of scripts/03_analyses.py. */
export const OPEN_TEXTURE = [
  "정당한 사유", "정당한 이유", "부득이한", "상당한", "현저히", "현저한", "적절한", "합리적", "필요한 경우", "필요하다고 인정",
  "공익", "중대한", "선량한 풍속", "사회질서", "신의", "지체 없이", "즉시", "명백히", "충분한",
];

export const hubLaws: StatsQuery = {
  sql: "SELECT e.dst_law AS law_uid, l.title AS law_title, count(*) AS refs, count(DISTINCT e.src_law) AS citing_laws " +
    "FROM edges e LEFT JOIN laws l ON l.law_uid = e.dst_law WHERE e.dst_law IS NOT NULL AND e.dst_law <> e.src_law " +
    "GROUP BY e.dst_law, l.title ORDER BY refs DESC, law_uid",
  limit: 100,
};

export const openDelegations: StatsQuery = {
  sql: "SELECT src, surface FROM edges WHERE kind = 'delegation' AND dst IS NULL AND dst_law IS NULL ORDER BY src, surface",
  limit: 300,
};

export const sharedTerms: StatsQuery = {
  sql: "SELECT term, count(DISTINCT law_uid) AS laws, min(defined_in) AS example FROM terms WHERE form = 'main' " +
    "GROUP BY term HAVING count(DISTINCT law_uid) > 1 ORDER BY laws DESC, term",
  limit: 300,
};

export const notYetInForce = (asOf: string): StatsQuery => ({
  sql: "SELECT law_uid, title AS law_title, promulgated, effective FROM laws WHERE effective > CAST(? AS DATE) " +
    "ORDER BY effective, law_uid",
  params: [asOf],
  limit: 500,
});

export const openTexture: StatsQuery = {
  sql: OPEN_TEXTURE.map(() => "SELECT CAST(? AS VARCHAR) AS phrase, count(*) AS units FROM units WHERE contains(text, ?)")
    .join(" UNION ALL ") + " ORDER BY units DESC, phrase",
  params: OPEN_TEXTURE.flatMap((p) => [p, p]),
  limit: OPEN_TEXTURE.length,
};

export interface ClosureFilter {
  start: string;
  direction: "cites" | "citedBy";
  depth: number;
  include: string[];
  exclude: string[];
}

/** Articles reachable from one article over references, breadth first, filtered by phrases. */
export function closureQuery(f: ClosureFilter): StatsQuery {
  const [from, to] = f.direction === "cites" ? ["src", "dst"] : ["dst", "src"];
  const article = (c: string) => `split_part(${c}, '.', 1) || '.' || split_part(${c}, '.', 2)`;
  const params: SqlValue[] = [f.start, Math.min(Math.max(Math.trunc(f.depth) || 1, 1), 6)];
  let where = "f.depth > 0";
  for (const [op, list] of [["IN", f.include], ["NOT IN", f.exclude]] as const) {
    for (const phrase of list) {
      where += ` AND f.article ${op} (SELECT article FROM units WHERE contains(text, ?) AND article IS NOT NULL)`;
      params.push(phrase);
    }
  }
  return {
    sql: `WITH RECURSIVE g AS (SELECT DISTINCT ${article(from)} AS a, ${article(to)} AS b FROM edges ` +
      "WHERE contains(src, '.A') AND contains(dst, '.A')), " +
      "reach(article, depth) AS (SELECT CAST(? AS VARCHAR), 0 UNION " +
      "SELECT g.b, r.depth + 1 FROM reach r JOIN g ON g.a = r.article WHERE r.depth < CAST(? AS INTEGER)), " +
      "found AS (SELECT article, min(depth) AS depth FROM reach GROUP BY article) " +
      "SELECT f.article, f.depth, l.title AS law_title, u.title FROM found f JOIN units u ON u.uid = f.article " +
      `JOIN laws l ON l.law_uid = u.law_uid WHERE ${where} ORDER BY f.depth, f.article`,
    params,
    limit: 500,
  };
}
