// SPDX-License-Identifier: Apache-2.0
// Run outputs that the export does not carry (conflict candidates, legal checks, rule analyses). Desktop only:
// they are read from the local daemon's runs.
import { DataSourceError, type RunControl, type StatsResult } from "./contract";
import { parseTable } from "./tables";
import { within } from "./uid";

export interface NoteSource {
  stage: string;
  path: string;
  title: string;
}

/** A run lists a directory, not its files (run.md §3.2), so the files a stage writes are named here. */
export const NOTE_SOURCES: NoteSource[] = [
  { stage: "06_conflicts", path: "conflicts/conflicts.json", title: "Conflict candidates" },
  { stage: "03d_legal_checks", path: "legal/mutatis.jsonl", title: "Mutatis mutandis" },
  { stage: "03d_legal_checks", path: "legal/deeming.jsonl", title: "Deeming and presumption" },
  { stage: "03d_legal_checks", path: "legal/periods.jsonl", title: "Periods" },
  { stage: "03d_legal_checks", path: "legal/transitional.jsonl", title: "Transitional rules" },
  { stage: "03d_legal_checks", path: "legal/cc_decisions.jsonl", title: "Constitutional Court" },
  { stage: "03d_legal_checks", path: "legal/ultra_vires.csv", title: "Delegation without a basis" },
  { stage: "03d_legal_checks", path: "legal/term_scope_conflicts.csv", title: "Same term, different definition" },
  { stage: "03e_temporal", path: "temporal/drift.csv", title: "Amendment drift" },
  { stage: "03c_open_texture", path: "open_texture/registry.jsonl", title: "Open texture" },
  { stage: "03g_implicit_terms", path: "implicit_terms.jsonl", title: "Candidate definitions in other laws" },
  { stage: "03b_ext_analyses", path: "analysis_ext/stale_refs_lower.csv", title: "Outdated references in subordinate rules" },
  { stage: "03f_unit_cycles", path: "analysis/article_cycles.csv", title: "Reference cycles" },
  { stage: "03_analyses", path: "analysis/broken_refs.csv", title: "Broken references" },
  { stage: "03_analyses", path: "analysis/delegation_gaps.csv", title: "Delegations not implemented" },
  { stage: "03_analyses", path: "analysis/unanchored_subordinate.csv", title: "Subordinate rules without a delegating phrase" },
  { stage: "03_analyses", path: "analysis/unsanctioned_duties.csv", title: "Duties without a sanction" },
  { stage: "03_analyses", path: "analysis/sanction_map.csv", title: "Sanctions" },
];

/** Other files of those directories, offered under "Run outputs". */
export const OTHER_OUTPUTS = [
  ...["hub_laws", "open_texture", "pending_changes", "pilot_candidates", "term_conflicts"].map((n) => `analysis/${n}.csv`),
  "analysis/summary.md", "analysis_ext/summary.md", "legal/summary.md", "open_texture/by_phrase.csv",
  "conflicts/report.csv", "conflicts/report.md", "conflicts/candidates.jsonl",
  "decomp/clauses.jsonl", "decomp/residual.tsv", "decomp/report.md",
];

const MAX_BYTES = 64_000_000;

export interface NoteFile {
  run_id: string;
  table: StatsResult;
}

const cache = new Map<string, Promise<StatsResult | null>>();

/** The file from the adopted run of the stage, else from the newest succeeded run that has it; null if none has. */
export async function latestFile(control: RunControl, stage: string, path: string): Promise<NoteFile | null> {
  const runs = await control.runs({ stage, status: "succeeded", limit: 20 });
  for (const { run_id } of [...runs.filter((r) => r.current), ...runs.filter((r) => !r.current)]) {
    const key = `${run_id}/${path}`;
    let hit = cache.get(key);
    if (!hit) {
      hit = control.runFile(run_id, path, MAX_BYTES).then(
        // An empty file is a run with no findings, not a missing file.
        (f) => (f.text.trim() ? parseTable(path, f.text, f.truncated) : { columns: [], rows: [], truncated: false, elapsed_ms: 0 }),
        (e) => {
          if (e instanceof DataSourceError && e.code === "not_found") return null;
          throw e;
        },
      );
      cache.set(key, hit);
      // A missing or failed file is asked for again next time.
      void hit.then((t) => t ?? cache.delete(key), () => cache.delete(key));
    }
    const table = await hit;
    if (table) return { run_id, table };
  }
  return null;
}

const UIDS = /[LROJ]\d[0-9A-Za-z_]*(?:@\d+)?(?:\.[APISHY]\d+(?:_\d+)?)*/g;

/** Rows that name the unit or law `scope`, or anything below it, in any cell. */
export function rowsAbout(table: StatsResult, scope: string): StatsResult {
  const rows = table.rows.filter((row) => row.some((v) => String(v ?? "").match(UIDS)?.some((u) => within(u, scope))));
  return { ...table, rows };
}

export type Conflict = Record<"id" | "bucket" | "kind" | "a" | "a_law" | "b" | "b_law" | "why" | "rule_resolution" |
  "rule_winner" | "llm_verdict" | "resolution" | "winner" | "counterexample" | "reasoning" | "precedents" | "confidence", string>;

export const toConflicts = (table: StatsResult): Conflict[] =>
  table.rows.map((row) =>
    Object.fromEntries(table.columns.map((c, i) => [c.name, String(row[i] ?? "")])) as Conflict);
