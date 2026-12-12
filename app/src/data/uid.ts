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
