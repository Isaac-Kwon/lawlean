// SPDX-License-Identifier: Apache-2.0
// Splits a unit's text at reference and slot spans, so both can be marked at once.
import type { Ref, Slot } from "./contract";

export interface Segment {
  text: string;
  ref: Ref | null;
  /** Ids of the slots whose span covers this piece. */
  slots: string[];
}

/** Code point offset -> UTF-16 index. */
export function utf16(text: string, codePoints: number): number {
  let i = 0;
  for (let n = 0; n < codePoints && i < text.length; n++) i += text.codePointAt(i)! > 0xffff ? 2 : 1;
  return i;
}

export function segments(text: string, refs: Ref[] = [], slots: Slot[] = []): Segment[] {
  const marks: { start: number; end: number; ref: Ref }[] = [];
  for (const ref of refs) {
    if (!ref.span) continue;
    const [start, end] = [utf16(text, ref.span[0]), utf16(text, ref.span[1])];
    // Edges can share a citation (a list of candidates); the first one marks it.
    if (start < end && !marks.some((m) => start < m.end && end > m.start)) marks.push({ start, end, ref });
  }
  const spans = slots.flatMap((s) =>
    s.span ? [{ id: s.slot, start: utf16(text, s.span[0]), end: utf16(text, s.span[1]) }] : []);
  const cuts = [...new Set([0, text.length, ...[...marks, ...spans].flatMap((m) => [m.start, m.end])])]
    .filter((i) => i >= 0 && i <= text.length)
    .sort((a, b) => a - b);
  return cuts.slice(0, -1).map((start, i) => {
    const end = cuts[i + 1]!;
    return {
      text: text.slice(start, end),
      ref: marks.find((m) => m.start <= start && end <= m.end)?.ref ?? null,
      slots: spans.filter((s) => s.start <= start && end <= s.end).map((s) => s.id),
    };
  });
}
