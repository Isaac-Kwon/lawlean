// SPDX-License-Identifier: Apache-2.0
// What the search box understands: a unit or law id, a citation ("민법 제14조의2 제1항"), else words.
import type { LawSummary, Unit } from "./contract";
import { fold } from "./symbols";

export const UID_RE = /^[LROJ]\d[0-9A-Za-z_]*(@\d+)?(\.[APISHY]\d+(_\d+)?)*$/;

export interface Citation {
  law: LawSummary;
  /** Uids the words may mean, deepest first; the first that exists is the target. */
  candidates: string[];
}

const CITATION =
  /^(.+?)\s*제?\s*(\d+)\s*조(?:\s*의\s*(\d+))?(?:\s*제?\s*(\d+)\s*항)?(?:\s*제?\s*(\d+)\s*호(?:\s*의\s*(\d+))?)?(?:\s*([가-하])(?:\s*의\s*(\d+))?\s*목)?\s*$/;
const MOK = "가나다라마바사아자차카타파하";

/** The law whose title is the words, else the shortest title that starts with them. */
export function lawByName(name: string, laws: LawSummary[]): LawSummary | null {
  const n = fold(name);
  if (!n) return null;
  const found = laws.filter((l) => fold(l.title).startsWith(n)).sort((a, b) => a.title.length - b.title.length);
  return found.find((l) => fold(l.title) === n) ?? found[0] ?? null;
}

export function parseCitation(q: string, laws: LawSummary[]): Citation | null {
  const m = q.trim().match(CITATION);
  const law = m && lawByName(m[1]!, laws);
  if (!m || !law) return null;
  const branch = (s: string | undefined) => (s ? "_" + s : "");
  let uid = `${law.law_uid}.A${m[2]}${branch(m[3])}`;
  const article = uid;
  const out = [uid];
  if (m[4]) out.push((uid += `.P${m[4]}`));
  if (m[5]) {
    const item = `.I${m[5]}${branch(m[6])}`;
    // A single-paragraph article may or may not have the P segment.
    if (!m[4]) out.push(article + ".P1" + item);
    out.push((uid += item));
  }
  if (m[7]) out.push((uid += `.S${MOK.indexOf(m[7]) + 1}${branch(m[8])}`));
  return { law, candidates: out.reverse() };
}

/** The first candidate among the units of the article. */
export function pickUnit(candidates: string[], units: Pick<Unit, "uid">[]): string | null {
  const have = new Set(units.map((u) => u.uid));
  return candidates.find((c) => have.has(c)) ?? null;
}
