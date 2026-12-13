// SPDX-License-Identifier: Apache-2.0
// Small Lean 4 tokenizer for reading (not a parser), with optional <<term>> names for identifiers.

export type TokenKind = "" | "comment" | "string" | "keyword" | "number" | "operator" | "term";
export interface Token {
  kind: TokenKind;
  text: string;
}

const KEYWORDS = new Set(("def theorem lemma structure inductive class instance namespace end open import example where fun λ let " +
  "match with if then else by have show from at abbrev opaque axiom variable section noncomputable deriving " +
  "Prop Type true false True False").split(" "));
const TOKEN = /(\/-[\s\S]*?(?:-\/|$))|(--[^\n]*)|("(?:[^"\\]|\\.)*")|(<<[^<>\n]+>>|«[^»]*»|[\p{L}_][\p{L}\p{N}_'.]*)|(\d+)|(:=|→|↔|∧|∨|¬|∀|∃|⟨|⟩|=>|<;>)/gu;

/** `terms` maps identifiers to the <<term>> to show in their place; comments are left as written. */
export function tokenize(code: string, terms: ReadonlyMap<string, string> = new Map()): Token[] {
  const out: Token[] = [];
  let last = 0;
  for (const m of code.matchAll(TOKEN)) {
    if (m.index > last) out.push({ kind: "", text: code.slice(last, m.index) });
    const text = m[0];
    const term = m[4] ? terms.get(text) : undefined;
    if (term) out.push({ kind: "term", text: term });
    else {
      const kind: TokenKind = m[1] || m[2] ? "comment" : m[3] ? "string" : m[4] ? (KEYWORDS.has(text) ? "keyword" : "")
        : m[5] ? "number" : "operator";
      out.push({ kind, text });
    }
    last = m.index + text.length;
  }
  if (last < code.length) out.push({ kind: "", text: code.slice(last) });
  return out;
}

export const termMap = (conversion: { term: string; ident: string }[]) => new Map(conversion.map((c) => [c.ident, c.term]));
