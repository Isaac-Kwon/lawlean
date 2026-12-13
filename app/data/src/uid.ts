// SPDX-License-Identifier: Apache-2.0
// Unit ids ("L011357.A15.P1.I1") and their natural order (export.md §3).

export const lawOf = (uid: string): string => uid.split(".")[0] ?? uid;

/** The article uid containing `uid`, or null for a law uid. */
export function articleOf(uid: string): string | null {
  const [doc, seg] = uid.split(".");
  return doc && seg?.startsWith("A") ? `${doc}.${seg}` : null;
}

/** `uid` is `ancestor` or lies below it. */
export const within = (uid: string, ancestor: string): boolean => uid === ancestor || uid.startsWith(ancestor + ".");

function segment(s: string): [number, number, number] {
  const [num, branch] = s.slice(1).split("_");
  return ["APISHY".indexOf(s[0] ?? ""), Number(num), Number(branch ?? 0)];
}

export function compareUid(a: string, b: string): number {
  const [da, ...sa] = a.split(".");
  const [db, ...sb] = b.split(".");
  if (da !== db) return da! < db! ? -1 : 1;
  for (let i = 0; i < Math.min(sa.length, sb.length); i++) {
    const x = segment(sa[i]!);
    const y = segment(sb[i]!);
    for (let j = 0; j < 3; j++) if (x[j] !== y[j]) return x[j]! - y[j]!;
  }
  return sa.length - sb.length;
}

const CIRCLED = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳";
const MOK = "가나다라마바사아자차카타파하";

/** The mark a statute prints before a paragraph, item or sub-item. */
export function unitMark(uid: string): string {
  const m = (uid.split(".").pop() ?? "").match(/^([PIS])(\d+)(?:_(\d+))?$/);
  if (!m) return "";
  const n = Number(m[2]);
  const branch = m[3] ? "의" + m[3] : "";
  if (m[1] === "P") return (CIRCLED[n - 1] ?? `(${n})`) + branch;
  if (m[1] === "I") return `${n}${branch}.`;
  return `${MOK[n - 1] ?? n}${branch}.`;
}

/** "개인정보 보호법 제15조제1항" without the law title -> "제15조제1항". */
export function shortLabel(label: string, lawTitle: string): string {
  return label.startsWith(lawTitle + " ") ? label.slice(lawTitle.length + 1) : label;
}

/** "L1.A15_2.P1.I3" -> "제15조의2제1항제3호"; "" for a law uid. */
export function unitLabel(uid: string): string {
  return uid.split(".").slice(1).map((s) => {
    const [n, b] = s.slice(1).split("_");
    const branch = b ? "의" + b : "";
    if (s[0] === "A") return `제${n}조${branch}`;
    if (s[0] === "P") return `제${n}항${branch}`;
    if (s[0] === "I") return `제${n}호${branch}`;
    if (s[0] === "S") return `${MOK[Number(n) - 1] ?? n}${branch}목`;
    return s;
  }).join("");
}

/** A [start, end) code point range of a text. */
export const slicePoints = (text: string, [start, end]: [number, number]): string => [...text].slice(start, end).join("");

/** The law on law.go.kr: the analysed version of a statute by its serial number, else the law by name. */
export function lawGoKr(law: { law_uid: string; title: string; mst: number | null }): string {
  if (law.law_uid.startsWith("L") && law.mst) return `https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=${law.mst}`;
  const kind = law.law_uid.startsWith("R") ? "행정규칙" : law.law_uid.startsWith("O") ? "자치법규" : "법령";
  return `https://www.law.go.kr/${kind}/${encodeURIComponent(law.title.replaceAll(" ", ""))}`;
}
