// SPDX-License-Identifier: Apache-2.0
// Matching symbol names against formulas and words.

const IDENT = "\\p{L}\\p{N}_";

/** `name` occurs in `text` as a whole identifier. */
export function usesName(text: string, name: string): boolean {
  const escaped = name.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return new RegExp(`(?<![${IDENT}])${escaped}(?![${IDENT}])`, "u").test(text);
}

/** Comparison key for word search: spaces, underscores and the <<>> marks are ignored. */
export const fold = (s: string): string => s.replace(/<<|>>|[\s_]/g, "").toLowerCase();
