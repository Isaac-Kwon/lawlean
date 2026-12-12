// Natural-language structure of a unit: clauses (the `clauses` query table), particle roles as a grammatical
// analysis, and where each word of the sentence went in the norm. All offsets are Unicode code points.
import type { ArticleNorms, StatsQuery, StatsResult } from "./contract";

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
}

export const clauseQuery = (article: string): StatsQuery => ({
  sql: 'SELECT uid, clause, start, "end", subject, object, target, verb, modality FROM clauses ' +
    'WHERE uid = ? OR starts_with(uid, ?) ORDER BY uid, clause',
  params: [article, article + "."],
  limit: 2000,
});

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

export function candidates(unitText: string, clause: Clause): Candidate[] {
  const all = [...unitText];
  const inClause = all.slice(clause.start, clause.end);
  const out: Candidate[] = [];
  for (const role of ["subject", "object", "target"] as const) {
    let from = 0;
    for (const text of clause[role]?.split("; ") ?? []) {
      let at = find(inClause, text, from);
      if (at < 0) at = find(inClause, text);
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

/** For the norms whose source clause overlaps this clause: each named word and where the sentence has it. */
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
        const spellings = [phraseOf.get(word), word, word.replace(/_/g, " ")].filter((s): s is string => !!s);
        const at = spellings.map((s) => {
          const here = find(text, s, clause.start);
          return here >= 0 && here < clause.end ? here : find(text, s);
        }).find((i) => i >= 0);
        out.push({ normId: norm.id, slot: norm.slot, field, word, at: at ?? null });
      }
    }
  }
  return out;
}
