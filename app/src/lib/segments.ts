// Splits a unit's text at reference surfaces and slot spans, so both can be marked at once.
import type { Ref, Slot } from "../data/contract";

export interface Segment {
  text: string;
  ref: Ref | null;
  /** Ids of the slots whose span covers this piece. */
  slots: string[];
}

/** Code point offset -> UTF-16 index. */
function utf16(text: string, codePoints: number): number {
  let i = 0;
  for (let n = 0; n < codePoints && i < text.length; n++) i += text.codePointAt(i)! > 0xffff ? 2 : 1;
  return i;
}

export function segments(text: string, refs: Ref[] = [], slots: Slot[] = []): Segment[] {
  const marks: { start: number; end: number; ref: Ref }[] = [];
  let cursor = 0;
  for (const ref of refs) {
    if (!ref.surface) continue;
    // Edges are sorted by target, not by position: look after the previous hit first, then anywhere free.
    const free = (i: number) => i >= 0 && !marks.some((m) => i < m.end && i + ref.surface.length > m.start);
    let i = text.indexOf(ref.surface, cursor);
    if (!free(i)) {
      i = text.indexOf(ref.surface);
      while (i >= 0 && !free(i)) i = text.indexOf(ref.surface, i + 1);
    }
    if (i < 0) continue;
    cursor = i + ref.surface.length;
    marks.push({ start: i, end: cursor, ref });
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
