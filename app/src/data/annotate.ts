// What the article text view writes on each word: the sentence role (from the published clauses, references,
// defined terms and notes) and the Lean counterpart (from the article's norms and their symbols). All offsets
// here are UTF-16. Only what the data says is called exact; a word that merely resembles a symbol is a guess.
import { utf16 } from "../lib/segments";
import type { ArticleNorms, Norm, Ref, SymbolInfo } from "./contract";
import type { ClauseRecord, LawRecord } from "./records";

export type RoleKind =
  | "reference" | "deontic" | "condition" | "subject" | "object" | "target" | "act" | "proviso" | "term"
  | "deeming" | "period" | "open_texture";

/** In the order that decides the colour of a word with several roles. */
export const ROLE_ORDER: RoleKind[] = [
  "reference", "deontic", "condition", "subject", "object", "target", "act", "proviso", "term", "deeming", "period",
  "open_texture",
];

export interface RoleMark {
  role: RoleKind;
  /** The modality of a deontic ending, or the term. */
  detail?: string;
  start: number;
  end: number;
}

/**
 * "phrase": the analysis itself quotes these words as the symbol's phrase (exact). The others are guesses from
 * the spelling: "name" the words equal the symbol's name, "part" / "gloss" a word of the symbol's own source unit
 * occurs in its name / explanation.
 */
export type Match = "phrase" | "name" | "part" | "gloss";
export const isExact = (m: Match): boolean => m === "phrase";

export interface SymbolMark {
  symbol: SymbolInfo;
  match: Match;
  start: number;
  end: number;
}

export interface Word {
  start: number;
  end: number;
  text: string;
  /** In ROLE_ORDER; `first` where the marked words begin, so a label is written once. */
  roles: (RoleMark & { first: boolean })[];
  symbols: (SymbolMark & { first: boolean })[];
  /** Norms whose source clause holds this word (exact, but for the clause, not the word). */
  norms: Norm[];
  /** Norms whose source clause begins at this word. */
  starts: Norm[];
}

export interface Annotation {
  words: Word[];
  /** Symbols the analysis takes from this unit whose words were not found in it. */
  unlocated: SymbolInfo[];
}

export interface Marks {
  clauses: ClauseRecord[];
  refs: Ref[];
  /** Defined terms used or defined in each unit. */
  terms: ReadonlyMap<string, string[]>;
  notes: LawRecord[];
  record: ArticleNorms | null;
}

const NOTE_ROLES: Partial<Record<string, RoleKind>> = {
  deeming: "deeming", presumption: "deeming", period: "period", open_texture: "open_texture",
};
const HANGUL = /[가-힣]/;
// What may follow a word for it to stand on its own: a particle, not the rest of a compound.
const PARTICLE = /^(은|는|이(?!용)|가|을|를|의|에|와|과|로|으로|도|만|란|께|\(|[^가-힣]|$)/;
const TAIL = /(에게서|에게|에서|으로|에는|하여|하는|한|할|은|는|이|가|을|를|의|에|와|과|로|도|만)$/;
/** Too common to point at one symbol. */
const COMMON = new Set(["경우", "필요", "위하", "관련", "따른", "대한", "대하", "해당", "사항", "각", "다음", "어느", "하나", "정보", "때에"]);

/** The text without white space, and where each of its characters was. */
function squeeze(text: string): { s: string; at: number[] } {
  let s = "";
  const at: number[] = [];
  for (let i = 0; i < text.length; i++) {
    if (/\s/.test(text[i]!)) continue;
    s += text[i];
    at.push(i);
  }
  return { s, at };
}

/** "목적/1" and "개선_권고" as the words they would be written with. */
export const spelled = (name: string): string => name.replace(/\/\d+$/, "").replace(/<<|>>|[\s_]/g, "");

const overlaps = (w: { start: number; end: number }, m: { start: number; end: number }) => w.start < m.end && w.end > m.start;

function split(text: string): Word[] {
  return [...text.matchAll(/\S+/g)].map((m) => ({
    start: m.index, end: m.index + m[0].length, text: m[0], roles: [], symbols: [], norms: [], starts: [],
  }));
}

function roleMarks(uid: string, text: string, words: Word[], marks: Marks): RoleMark[] {
  const at = (n: number) => utf16(text, n);
  const out: RoleMark[] = [];
  const add = (role: RoleKind, span: [number, number]) => out.push({ role, start: at(span[0]), end: at(span[1]) });
  for (const c of marks.clauses) {
    if (c.uid !== uid) continue;
    for (const r of c.roles ?? []) if (r.role === "subject" || r.role === "object" || r.role === "target") add(r.role, r.span);
    if (c.proviso) {
      const first = words.find((w) => w.end > at(c.span[0]));
      if (first) out.push({ role: "proviso", start: first.start, end: first.end });
    }
    if (!c.predicate) continue;
    // A condition clause: its predicate and what closes it ("…해당하는 경우에는").
    if (c.kind === "condition") {
      add("condition", [c.predicate[0], c.span[1]]);
      continue;
    }
    add("act", c.predicate);
    if (c.modality === "declarative") continue;
    // The ending after the predicate carries the modality ("…수집할 | 수 있으며").
    const span = { start: at(c.predicate[0]), end: at(c.predicate[1]) };
    const predicate = words.filter((w) => overlaps(w, span)).at(-1);
    if (!predicate) continue;
    const end = at(c.span[1]);
    const from = predicate.end < end ? predicate.end + 1 : predicate.start;
    out.push({ role: "deontic", detail: c.modality, start: from, end: Math.max(end, predicate.end) });
  }
  for (const r of marks.refs) if (r.src === uid && r.span) add("reference", r.span);
  for (const n of marks.notes) {
    const role = NOTE_ROLES[n.kind];
    if (role && n.unit === uid && n.span) add(role, n.span);
  }
  return out;
}

/** Spans where one of `names` is written as a word of its own (white space ignored), longest names first. */
function written<T>(text: string, words: Word[], names: [string, T][]): { start: number; end: number; of: T }[] {
  const { s, at } = squeeze(text);
  const starts = new Set(words.flatMap((w) => [w.start, w.start + (/^[「『(“‘"']/.test(w.text) ? 1 : 0)]));
  const out: { start: number; end: number; of: T }[] = [];
  for (const [name, of] of [...names].sort((a, b) => b[0].length - a[0].length)) {
    if (name.length < 2) continue;
    for (let i = s.indexOf(name); i >= 0; i = s.indexOf(name, i + 1)) {
      const start = at[i]!;
      const end = at[i + name.length - 1]! + 1;
      if (!starts.has(start) || out.some((m) => overlaps(m, { start, end }))) continue;
      const rest = text.slice(end).split(/\s/)[0]!;
      if (rest && HANGUL.test(rest[0]!) && !PARTICLE.test(rest)) continue;
      out.push({ start, end, of });
    }
  }
  return out;
}

function symbolMarks(uid: string, text: string, words: Word[], vocab: SymbolInfo[]): SymbolMark[] {
  const out: SymbolMark[] = [];
  const taken = (m: { start: number; end: number }) => out.some((o) => overlaps(o, m));
  const { s, at } = squeeze(text);
  for (const symbol of vocab) {
    if (symbol.src !== uid || !symbol.phrase) continue;
    const phrase = squeeze(symbol.phrase).s;
    const i = phrase ? s.indexOf(phrase) : -1;
    if (i >= 0) out.push({ symbol, match: "phrase", start: at[i]!, end: at[i + phrase.length - 1]! + 1 });
  }
  for (const m of written(text, words, vocab.map((v): [string, SymbolInfo] => [spelled(v.name), v]))) {
    if (!taken(m)) out.push({ symbol: m.of, match: "name", start: m.start, end: m.end });
  }
  for (const symbol of vocab) {
    if (symbol.src !== uid || out.some((o) => o.symbol === symbol)) continue;
    for (const [match, hay, least] of [["part", spelled(symbol.name), 2], ["gloss", symbol.gloss ?? "", 3]] as const) {
      let found = false;
      for (const word of words) {
        const stem = word.text.replace(/[^가-힣]+$/, "").replace(TAIL, "");
        if (stem.length < least || COMMON.has(stem) || !hay.includes(stem) || taken(word)) continue;
        out.push({ symbol, match, start: word.start, end: word.start + stem.length });
        found = true;
      }
      if (found) break;
    }
  }
  return out;
}

export function annotate(uid: string, text: string, marks: Marks): Annotation {
  const words = split(text);
  const roles = roleMarks(uid, text, words, marks);
  for (const m of written(text, words, (marks.terms.get(uid) ?? []).map((t): [string, string] => [spelled(t), t]))) {
    roles.push({ role: "term", detail: m.of, start: m.start, end: m.end });
  }
  const vocab = marks.record?.vocab ?? [];
  const symbols = symbolMarks(uid, text, words, vocab);
  for (const role of ROLE_ORDER) {
    for (const m of roles.filter((r) => r.role === role)) {
      words.filter((w) => overlaps(w, m)).forEach((w, i) => {
        if (!w.roles.some((r) => r.role === role)) w.roles.push({ ...m, first: i === 0 });
      });
    }
  }
  for (const m of symbols) {
    words.filter((w) => overlaps(w, m)).forEach((w, i) => w.symbols.push({ ...m, first: i === 0 }));
  }
  for (const slot of marks.record?.slots ?? []) {
    if (slot.unit !== uid || !slot.span) continue;
    const span = { start: utf16(text, slot.span[0]), end: utf16(text, slot.span[1]) };
    const norms = marks.record!.norms.filter((n) => n.slot === slot.slot);
    words.filter((w) => overlaps(w, span)).forEach((w, i) => {
      w.norms.push(...norms);
      if (i === 0) w.starts.push(...norms);
    });
  }
  const located = new Set(symbols.map((m) => m.symbol));
  return { words, unlocated: vocab.filter((v) => v.src === uid && !located.has(v)) };
}

// ---- Lean lines -------------------------------------------------------------------------------------------

export interface LeanSpot {
  file: string;
  /** 1-based. */
  line: number;
  text: string;
  /** The norm and field that use the symbol; absent for the symbol's own declaration. */
  decl?: string;
  field?: string;
}

export type Conversion = { term: string; ident: string }[];

/** The identifier the pure Lean files use for a symbol. */
export const identOf = (name: string, conversion: Conversion): string | undefined =>
  conversion.find((c) => c.term === `<<${name}>>`)?.ident;

const escape = (s: string) => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
/** The spellings of a symbol in Lean code: its identifier (pure) and «name» (human). */
const spellings = (name: string, conversion: Conversion) =>
  [identOf(name, conversion), `«${name}»`].filter((x): x is string => !!x);
const holds = (names: string[]) => new RegExp(`(?<![\\p{L}\\p{N}_«.])(${names.map(escape).join("|")})(?![\\p{L}\\p{N}_»'])`, "u");

/** Where the symbol is declared in the Lean files. */
export function declaredAt(name: string, conversion: Conversion, files: { file: string; lines: string[] }[]): LeanSpot | null {
  const names = spellings(name, conversion).map(escape).join("|");
  const declares = new RegExp(`^(?:noncomputable )?(?:opaque|def|abbrev|structure|axiom) (?:${names})(?=[\\s:(]|$)`, "u");
  for (const { file, lines } of files) {
    const i = lines.findIndex((l) => declares.test(l));
    if (i >= 0) return { file, line: i + 1, text: lines[i]!.trim() };
  }
  return null;
}

/**
 * The lines of the norm declarations that use the symbol, with the norm field they are in. An open-textured symbol
 * has no identifier: the code quotes its `phrase`.
 */
export function usedAt(
  name: string, conversion: Conversion, decls: { norm_id?: string; file: string; startLine: number; code: string }[],
  phrase?: string,
): LeanSpot[] {
  const named = holds(spellings(name, conversion));
  const uses = { test: (code: string) => named.test(code) || (!!phrase && code.includes(`"${phrase}"`)) };
  return decls.flatMap((d) => d.code.split("\n").flatMap((line, i) => {
    const code = line.trim();
    if (code.startsWith("--") || code.startsWith("/-") || !uses.test(code)) return [];
    const field = /^(\w+) :=/.exec(code)?.[1];
    return [{ file: d.file, line: d.startLine + i, text: code, decl: d.norm_id, ...(field ? { field } : {}) }];
  }));
}
