// SPDX-License-Identifier: Apache-2.0
// RV5: per-unit court status (cc_status rows) and clause-level in-force flags (basis "clause") for the reading view.
// Source file (requested from the exporter, see export.md §9): `re/status/<nnn>.jsonl` with `re/status/index.tsv`; per law
// lines `{"row":"cc", target, kind, ...}` (cc_status.jsonl row keys) and `{"row":"flag", uid, in_force, effective, basis, clause?}`.
// Absent data is "not recorded", never "no ruling": a missing row says only that this data set holds none. Review aids, not verdicts.
import type { AnalysisFiles } from "./ego";
import type { Decision } from "./reader";
import { lawOf } from "./uid";

export interface CourtRow {
  kind: string;
  case_no?: string | null;
  decided?: string | null;
  deadline?: string | null;
  legislative_action?: string | null;
  part?: string | null;
  raw?: string | null;
  /** Where the row comes from, for the source note. */
  source: string;
}
export interface UnitFlag {
  in_force: boolean;
  effective?: string | null;
  basis: "clause" | "article" | "law" | string;
  clause?: string | null;
}
export interface UnitStatus {
  court: CourtRow[];
  flag: UnitFlag | null;
}
export interface ArticleStatus {
  /** True when this data set has a status file for the law. */
  available: boolean;
  /** Status per unit uid (only units that have something recorded). */
  units: Map<string, UnitStatus>;
}

const shardPath = (f: string) => f.replace(/^\/?(analyses\/)?/, "");
const SOURCE: Record<string, string> = {
  lawgo_note: "Court note in the article's 조문참고자료 (law.go.kr)",
  bundle: "Reading bundle decision record",
  clause: "Supplementary provision (부칙) clause that names this unit",
  article: "Effective date of the article",
  law: "Effective date of the law",
};
export const sourceNote = (key: string): string => SOURCE[key] ?? key;

const under = (uid: string, article: string) => uid === article || uid.startsWith(article + ".");

/** Court rows and flags of one article and its units. `fallback` (bundle decisions) is used for the article when no file exists. */
export async function loadUnitStatus(src: AnalysisFiles, article: string, fallback: Decision[] = []): Promise<ArticleStatus> {
  const units = new Map<string, UnitStatus>();
  const at = (uid: string): UnitStatus => {
    let u = units.get(uid);
    if (!u) units.set(uid, (u = { court: [], flag: null }));
    return u;
  };
  const law = lawOf(article);
  const index = await src.analysisText("re/status/index.tsv");
  const files = (index?.split("\n").slice(1) ?? []).map((l) => l.split("\t")).filter((r) => r[0] === law && r[1]).map((r) => r[1]!);
  for (const f of files) {
    const text = await src.analysisText(shardPath(f));
    for (const line of text?.split("\n") ?? []) {
      if (!line || !line.includes(article)) continue;
      let r: Record<string, unknown>;
      try { r = JSON.parse(line); } catch { continue; }
      if (r.row === "cc" && typeof r.target === "string" && under(r.target, article)) {
        at(r.target).court.push({
          kind: String(r.kind ?? "other"),
          case_no: r.case_no as string | null, decided: r.decided as string | null, deadline: r.deadline as string | null,
          legislative_action: r.legislative_action as string | null, part: r.part as string | null, raw: r.raw as string | null,
          source: String(r.source ?? "lawgo_note"),
        });
      } else if (r.row === "flag" && typeof r.uid === "string" && under(r.uid, article)) {
        at(r.uid).flag = { in_force: !!r.in_force, effective: r.effective as string | null, basis: String(r.basis ?? "article"), clause: r.clause as string | null };
      }
    }
  }
  if (!files.length) {
    for (const d of fallback) {
      at(article).court.push({ kind: d.kind, case_no: d.case_no, decided: d.decided, legislative_action: d.legislative_action, part: d.part, source: "bundle" });
    }
  }
  return { available: files.length > 0, units };
}

/** English / Korean labels of cc_status kinds. */
export const COURT_KINDS: Record<string, string> = {
  unconstitutional: "Held unconstitutional", nonconforming: "Held nonconforming to the Constitution",
  limited_unconstitutional: "Limited unconstitutionality", limited_constitutional: "Limited constitutionality", other: "Related note",
};
