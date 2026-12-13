// SPDX-License-Identifier: Apache-2.0
// Locates units by their numbers in a statute Markdown file of the corpus. A port of the pipeline's parser
// (lawlean/corpus/parse.py): the export carries a hash of each unit's normalized text, so this must produce the
// same string, character for character. Self-contained, so that node can run it directly.

export interface SourceUnit {
  uid: string;
  kind: "article" | "paragraph" | "item" | "subitem";
  title: string;
  text: string;
  tags: string[];
  /** Division headings of an article, {} without divisions, null below articles. */
  path: Record<string, string> | null;
}

export interface SourceLaw {
  /** 공포일자 (발령일자 for administrative rules), YYYY-MM-DD. */
  promulgated: string | null;
  effective: string | null;
  divisions: { level: string; label: string; name: string }[];
  /** A number can occur twice in a source file, so every unit with the uid is kept. */
  units: Map<string, SourceUnit[]>;
}

// What Python's str.strip and \s treat as space (differs from JavaScript's \s).
const WS = "\\t-\\r\\x1c-\\x20\\x85\\xa0\\u1680\\u2000-\\u200a\\u2028\\u2029\\u202f\\u205f\\u3000";
const EDGES = new RegExp(`^[${WS}]+|(?<![${WS}])[${WS}]+$`, "g");
const RUNS = new RegExp(`[${WS}]+`, "g");
const strip = (s: string): string => s.replace(EDGES, "");

const CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳㉑㉒㉓㉔㉕㉖㉗㉘㉙㉚㉛㉜㉝㉞㉟㊱㊲㊳㊴㊵㊶㊷㊸㊹㊺㊻㊼㊽㊾㊿";
const MOK = "가나다라마바사아자차카타파하";
const LEVELS = "편장절관";

const re = (source: string) => new RegExp(source.replaceAll("\\s", `[${WS}]`).replaceAll("\\d", "\\p{Nd}"), "u");
const DIVISION = re("^#{1,4}\\s+제(\\d+)(?:의(\\d+))?(편|장|절|관)\\s*(.*)$");
const ARTICLE = re("^#####\\s+제(\\d+)조(?:의(\\d+))?\\s*(?:\\((.*)\\))?\\s*(.*)$");
const ADDENDA = re("^#{1,4}\\s+부칙\\s*$");
const PARA = re(`^\\s{0,4}(?:\\*\\*)?(?:([${CIRCLED}])|<(\\d+)>)(?:\\*\\*)?\\s*(.*)$`);
const ITEM = re("^ {1,3}(\\d+)(?:의(\\d+))?\\\\?\\.\\s*(.*)$");
const SUBITEM = re(`^ {2,5}([${MOK}])(?:의(\\d+))?\\\\?\\.\\s*(.*)$`);
const TAG = /<(개정|신설|전문개정|본조신설|제목개정|종전[^>]*?|단서 생략)[^>]*>/g;
const LINES = /\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]/;

const num = (s: string | undefined): number => Number((s ?? "0").normalize("NFKC"));

function clean(raw: string): { text: string; tags: string[] } {
  const tags = raw.match(TAG) ?? [];
  const text = strip(raw.replace(TAG, "").replaceAll("\\.", ".")).replace(RUNS, " ");
  return { text, tags: [...tags] };
}

export function isoDate(value: string | undefined): string | null {
  const m = /^(\d{4})\D?(\d{1,2})\D?(\d{1,2})\.?$/.exec((value ?? "").trim());
  if (!m) return null;
  const [y, mo, d] = [Number(m[1]), Number(m[2]), Number(m[3])];
  const date = new Date(Date.UTC(y, mo - 1, d));
  if (date.getUTCMonth() !== mo - 1 || date.getUTCDate() !== d) return null;
  return `${m[1]}-${String(mo).padStart(2, "0")}-${String(d).padStart(2, "0")}`;
}

/** Top-level `key: value` lines of the frontmatter; only dates and flags are read. */
function frontmatter(block: string): Map<string, string> {
  const out = new Map<string, string>();
  for (const line of block.split(LINES)) {
    const m = /^([^\s#:-][^:]*):[ \t]*(.*?)[ \t]*$/.exec(line);
    if (m) out.set(m[1]!, m[2]!.replace(/^(['"])(.*)\1$/, "$2"));
  }
  return out;
}

/** A date as written: admrule-kr and ordinance-kr keep a replaced pre-1970 date in `<key>원문`. */
const written = (meta: Map<string, string>, key: string) => isoDate(meta.get(key + "원문")) ?? isoDate(meta.get(key));

interface Open {
  unit: SourceUnit;
  raw: string;
}

export function parseSource(markdown: string, lawUid: string): SourceLaw {
  const src = markdown.replace(/\r\n?/g, "\n");
  let meta = new Map<string, string>();
  let body = src;
  if (src.startsWith("---")) {
    const end = src.indexOf("\n---", 3);
    if (end !== -1) {
      meta = frontmatter(src.slice(3, end));
      body = src.slice(end + 4);
    }
  }

  const divisions: SourceLaw["divisions"] = [];
  let path: Record<string, string> = {};
  const all: Open[] = [];
  let art: Open | null = null;
  let para: Open | null = null;
  let item: Open | null = null;
  let sub: Open | null = null;
  let titleSeen = false;

  const open = (parent: string, kind: SourceUnit["kind"], segment: string, first: string,
    extra: Partial<SourceUnit> = {}): Open => {
    const node = { unit: { uid: `${parent}.${segment}`, kind, title: "", text: "", tags: [], path: null, ...extra }, raw: "" };
    append(node, first);
    all.push(node);
    return node;
  };
  const append = (node: Open, line: string) => {
    node.raw = node.raw ? strip(node.raw + "\n" + line) : strip(line);
  };
  const branched = (letter: string, n: number, branch: number) => letter + n + (branch ? `_${branch}` : "");

  for (const line of body.split(LINES)) {
    if (!strip(line)) continue;
    if (ADDENDA.test(line)) break;
    let m = DIVISION.exec(line);
    if (m) {
      const level = m[3]!;
      const label = `제${m[1]}` + (m[2] ? `의${m[2]}` : "") + level;
      const name = clean(m[4]!).text;
      path = Object.fromEntries(Object.entries(path).filter(([k]) => LEVELS.indexOf(k) < LEVELS.indexOf(level)));
      path[level] = strip(`${label} ${name}`);
      divisions.push({ level, label, name });
      art = para = item = sub = null;
      continue;
    }
    if (line.startsWith("# ") && !titleSeen) {
      titleSeen = true;
      continue;
    }
    m = ARTICLE.exec(line);
    if (m) {
      const { text: title, tags } = clean(m[3] ?? "");
      art = open(lawUid, "article", branched("A", num(m[1]), num(m[2])), "", { title, tags, path: { ...path } });
      para = item = sub = null;
      continue;
    }
    if (!art) continue;
    m = PARA.exec(line);
    if (m) {
      const n = m[1] ? CIRCLED.indexOf(m[1]) + 1 : num(m[2]);
      para = open(art.unit.uid, "paragraph", `P${n}`, m[3]!);
      item = sub = null;
      continue;
    }
    m = ITEM.exec(line);
    if (m) {
      item = open((para ?? art).unit.uid, "item", branched("I", num(m[1]), num(m[2])), m[3]!);
      sub = null;
      continue;
    }
    m = SUBITEM.exec(line);
    if (m && item) {
      sub = open(item.unit.uid, "subitem", branched("S", MOK.indexOf(m[1]!) + 1, num(m[2])), m[3]!);
      continue;
    }
    append((sub ?? item ?? para ?? art), line);
  }

  const units = new Map<string, SourceUnit[]>();
  for (const { unit, raw } of all) {
    const { text, tags } = clean(raw);
    unit.text = text;
    unit.tags = [...unit.tags, ...tags];
    const same = units.get(unit.uid);
    if (same) same.push(unit);
    else units.set(unit.uid, [unit]);
  }
  return {
    promulgated: written(meta, meta.has("공포일자") ? "공포일자" : "발령일자"),
    effective: written(meta, "시행일자"),
    divisions,
    units,
  };
}

/** The `hash` of export units.jsonl (export.md §5). */
export async function unitHash(kind: SourceUnit["kind"], title: string, text: string): Promise<string> {
  const content = kind === "article" ? `${title}\n${text}` : text;
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(content));
  return [...new Uint8Array(digest).slice(0, 8)].map((b) => b.toString(16).padStart(2, "0")).join("");
}
