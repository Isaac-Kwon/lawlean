// SPDX-License-Identifier: Apache-2.0
// Natural-language structure of a unit: clauses (the `clauses` query table), particle roles as a grammatical
// analysis, and where each word of the sentence went in the norm. All offsets are Unicode code points.
import { DataSourceError, type ArticleNorms, type StatsQuery, type StatsResult } from "./contract";

export interface Clause {
  uid: string;
  clause: number;
  start: number;
  end: number;
  subject: string | null;
  object: string | null;
  target: string | null;
  verb: string | null;
  modality: string | null;
  /** Exact positions of the role words, when the data gives them (published clauses). */
  spans?: Candidate[];
}

export const clauseQuery = (article: string): StatsQuery => ({
  sql: 'SELECT uid, clause, start, "end", subject, object, target, verb, modality FROM clauses ' +
    'WHERE uid = ? OR starts_with(uid, ?) ORDER BY uid, clause',
  params: [article, article + "."],
  limit: 2000,
});

/** The data simply has no clause table (or no query tables at all): an absence, not a failure. */
export const noClauseTable = (e: unknown): boolean =>
  e instanceof DataSourceError && (e.code === "unsupported" || /Table with name "?clauses"? does not exist/i.test(e.message));

export const toClauses = (r: StatsResult): Clause[] =>
  r.rows.map((row) => Object.fromEntries(r.columns.map((c, i) => [c.name, row[i]])) as unknown as Clause);

export type Role = "subject" | "object" | "target";

export interface Candidate {
  role: Role;
  /** The noun phrase and, after it, the particle that marks the role. */
  text: string;
  particle: string;
  /** Code point offsets within the unit text; the particle follows `end`. */
  start: number;
  end: number;
}

// Longest first.
const PARTICLES: Record<Role, string[]> = {
  subject: ["께서", "은", "는", "이", "가"],
  object: ["을", "를"],
  target: ["에게서", "에게", "으로", "에", "로"],
};

export const slice = (text: string, start: number, end: number): string => [...text].slice(start, end).join("");

/** Index in code points of `needle` in `hay` (an array of code points) at or after `from`, or -1. */
function find(hay: string[], needle: string, from = 0): number {
  const n = [...needle];
  for (let i = from; i + n.length <= hay.length; i++) if (n.every((c, j) => hay[i + j] === c)) return i;
  return -1;
}

const HANGUL = /[가-힣]/;
// What may follow a word for it to stand on its own: a particle, not the rest of a compound.
const AFTER_WORD = ["은", "는", "이", "가", "을", "를", "의", "에", "와", "과", "로", "으로", "도", "만", "란", "께"];

/** The first position in [from, to) where `ok` holds, else the first at all, else -1. */
function occurrence(hay: string[], needle: string, from: number, to: number, ok: (at: number) => boolean): number {
  let first = -1;
  for (let at = find(hay, needle, from); at >= 0 && at < to; at = find(hay, needle, at + 1)) {
    if (ok(at)) return at;
    if (first < 0) first = at;
  }
  return first;
}

/** The word at `at` is not part of a longer compound. */
const standsAlone = (hay: string[], at: number, needle: string): boolean => {
  const after = hay.slice(at + [...needle].length, at + [...needle].length + 2).join("");
  return !HANGUL.test(hay[at - 1] ?? "") && (!HANGUL.test(after[0] ?? "") || AFTER_WORD.some((p) => after.startsWith(p)));
};

/** The space-delimited word of the text that holds position `at`. */
export function wordAt(unitText: string, at: number): string {
  const all = [...unitText];
  let start = at;
  let end = at;
  while (start > 0 && !/\s/.test(all[start - 1]!)) start--;
  while (end < all.length && !/\s/.test(all[end]!)) end++;
  return all.slice(start, end).join("");
}

export function candidates(unitText: string, clause: Clause): Candidate[] {
  if (clause.spans) return clause.spans;
  const all = [...unitText];
  const inClause = all.slice(clause.start, clause.end);
  const out: Candidate[] = [];
  for (const role of ["subject", "object", "target"] as const) {
    let from = 0;
    for (const text of clause[role]?.split("; ") ?? []) {
      const marked = (i: number) => PARTICLES[role].some((p) => inClause.slice(i + [...text].length).join("").startsWith(p));
      let at = occurrence(inClause, text, from, inClause.length, marked);
      if (at < 0) at = occurrence(inClause, text, 0, inClause.length, marked);
      if (at < 0) continue;
      const end = at + [...text].length;
      from = end;
      const after = inClause.slice(end).join("");
      const particle = PARTICLES[role].find((p) => after.startsWith(p)) ?? "";
      out.push({ role, text, particle, start: clause.start + at, end: clause.start + end });
    }
  }
  return out.sort((a, b) => a.start - b.start);
}

export interface Piece {
  text: string;
  role: Role | null;
}

/** The clause cut at candidate boundaries (each candidate includes its particle). */
export function pieces(unitText: string, clause: Clause, found: Candidate[]): Piece[] {
  const out: Piece[] = [];
  let at = clause.start;
  for (const c of found) {
    if (c.start < at) continue;
    const end = c.end + [...c.particle].length;
    if (c.start > at) out.push({ text: slice(unitText, at, c.start), role: null });
    out.push({ text: slice(unitText, c.start, end), role: c.role });
    at = end;
  }
  if (at < clause.end) out.push({ text: slice(unitText, at, clause.end), role: null });
  return out;
}

export interface Movement {
  normId: string;
  slot: string;
  field: "subject" | "cond" | "act" | "exempt" | "alt" | "obj" | "tgt";
  word: string;
  /** Position in the unit text, null when the word is not written in this unit (added or carried over). */
  at: number | null;
}

const FIELDS = ["subject", "cond", "act", "exempt", "alt", "obj", "tgt"] as const;
/** Role predicates shared by all laws (sym/SPEC.md); they are not words of the statute. */
const CORE_ROLES = new Set(["행위자", "상대방", "대상", "내용"]);

/** Words a field names: predicates of a formula, <<terms>>, or the plain phrase of obj and tgt. */
export function words(field: (typeof FIELDS)[number], value: string): string[] {
  if ((field === "obj" || field === "tgt") && !/[(∃∀]/.test(value)) return [value.replace(/<<|>>/g, "")];
  const found = [...value.matchAll(/<<([^>]+)>>|([\p{L}_][\p{L}\p{N}_]*)\s*\(/gu)].map((m) => m[1] ?? m[2]!);
  return [...new Set(found)].filter((w) => !CORE_ROLES.has(w));
}

/**
 * For the norms read from this clause's unit: each named word and the clause that has it. A word the unit does not
 * write is listed once, at the clause where the norm's source begins.
 */
export function movements(unitText: string, clause: Clause, record: ArticleNorms | null): Movement[] {
  if (!record) return [];
  const text = [...unitText];
  const phraseOf = new Map(record.vocab.map((v) => [v.name, v.phrase]));
  const out: Movement[] = [];
  for (const norm of record.norms) {
    const slot = record.slots.find((s) => s.slot === norm.slot);
    if (!slot || slot.unit !== clause.uid || !slot.span) continue;
    if (slot.span[0] >= clause.end || slot.span[1] <= clause.start) continue;
    for (const field of FIELDS) {
      const value = norm[field];
      if (!value) continue;
      for (const word of words(field, value)) {
        const spellings = [phraseOf.get(word), word, word.replace(/_/g, " ")].filter((x): x is string => !!x);
        let at = -1;
        // Inside the norm's own source clause first, then anywhere in the unit.
        for (const [from, to] of [slot.span, [0, text.length]] as const) {
          for (const x of spellings) if (at < 0) at = occurrence(text, x, from, to, (k) => standsAlone(text, k, x));
        }
        const home = at < 0 ? slot.span[0] : at;
        if (home < clause.start || home >= clause.end) continue;
        out.push({ normId: norm.id, slot: norm.slot, field, word, at: at < 0 ? null : at });
      }
    }
  }
  return out;
}
