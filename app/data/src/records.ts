// SPDX-License-Identifier: Apache-2.0
// The per-law analysis records of export/v2: clauses.jsonl, notes.jsonl, findings.jsonl (export.md §5). They carry
// positions and codes, never statute text; words are cut from the corpus text here.
import type { UnitNode } from "./contract";
import type { Candidate, Clause, Role } from "./grammar";
import { slicePoints } from "./uid";

type Span = [number, number];

export interface ClauseRecord {
  uid: string;
  n: number;
  span: Span;
  kind: string;
  modality: string;
  proviso: boolean;
  conj?: string;
  predicate?: Span;
  roles?: { role: string; span: Span; head: number }[];
}

/** A line of notes.jsonl or findings.jsonl; what else it holds depends on `kind`. */
export interface LawRecord {
  kind: string;
  unit: string;
  span?: Span;
  refs?: string[];
  targets?: { target: string; kind: string; conf_pct: number }[];
  substitutions?: [Span, Span][];
  [field: string]: unknown;
}

/** `quote` is the text at `span`, "" when the unit's text is not the analysed version. */
export type Quoted = LawRecord & { quote: string };

export const NOTE_KINDS = ["mutatis", "deeming", "presumption", "period", "transitional", "cc_decision", "open_texture",
  "candidate_definition", "sanction"];
export const FINDING_KINDS = ["conflict", "term_conflict", "broken_ref", "drift", "ultra_vires", "delegation_gap",
  "unanchored_subordinate", "unsanctioned_duty"];

export const KIND_TITLES: Record<string, string> = {
  mutatis: "Mutatis mutandis", deeming: "Deeming", presumption: "Presumption", period: "Periods",
  transitional: "Transitional rules", cc_decision: "Constitutional Court", open_texture: "Open texture",
  candidate_definition: "Candidate definitions in other laws", sanction: "Sanctions", conflict: "Conflict candidates",
  term_conflict: "Same term, different definition", broken_ref: "Broken references", drift: "Amendment drift",
  ultra_vires: "Delegation without a basis", delegation_gap: "Delegations not implemented",
  unanchored_subordinate: "Subordinate rules without a delegating phrase", unsanctioned_duty: "Duties without a sanction",
};

/** Fields shown apart from the plain "name: value" list. */
const APART = new Set(["kind", "unit", "span", "refs", "targets", "substitutions", "quote"]);
export const fields = (r: Quoted): [string, string][] =>
  Object.entries(r).filter(([k, v]) => !APART.has(k) && v !== null && v !== "")
    .map(([k, v]) => [k, Array.isArray(v) ? v.join(", ") : String(v)]);

const ROLES: Role[] = ["subject", "object", "target"];
// The same particles as the text-based analysis (grammar.ts), longest first.
const PARTICLES: Record<Role, string[]> = {
  subject: ["께서", "은", "는", "이", "가"], object: ["을", "를"], target: ["에게서", "에게", "으로", "에", "로"],
};

/** Published clauses in the shape of the sentence view, for the units whose text is the analysed one. */
export function toClauses(records: ClauseRecord[], units: Pick<UnitNode, "uid" | "text" | "textStatus">[]): Clause[] {
  const texts = new Map(units.filter((u) => u.textStatus === "ok").map((u) => [u.uid, u.text]));
  return records.flatMap((r) => {
    const text = texts.get(r.uid);
    if (text === undefined) return [];
    const spans: Candidate[] = (r.roles ?? []).flatMap((x) => {
      const role = ROLES.find((n) => n === x.role);
      if (!role) return [];
      const [start, end] = x.span;
      const after = slicePoints(text, [end, end + 3]);
      return [{ role, text: slicePoints(text, x.span), particle: PARTICLES[role].find((p) => after.startsWith(p)) ?? "", start, end }];
    }).sort((a, b) => a.start - b.start);
    const named = (role: Role) => spans.filter((c) => c.role === role).map((c) => c.text).join("; ") || null;
    return [{
      uid: r.uid, clause: r.n, start: r.span[0], end: r.span[1], spans,
      subject: named("subject"), object: named("object"), target: named("target"),
      verb: r.predicate ? slicePoints(text, r.predicate) : null, modality: r.modality,
    }];
  });
}
