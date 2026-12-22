# No-harness follow-ups: post-pass checklist, findings join, shared vocabulary (FN2, FN6, FN8)

Design source: F6_APPLY_NOHARNESS (items A-F, tasks FN2, FN6, FN8). All three are subcommands of `scripts/codes_free.py`
(CLI `lawlean-cli analysis codes-free-postpass | codes-free-join | codes-free-vocab`), each makes a run directory with a
manifest. They read a no-harness run (one Lean file with `NOTES.md`, or a Lake project with `NOTES_<Module>.md`) and never
change it. Everything they report is a review candidate, not an error: a redundant paragraph may be emphasis, a missing
relation may be a choice, a stale name may be a deliberate pointer.

## FN2 post-pass checklist (`codes-free-postpass`)

Static (no compile; the compile result is FN5's `check.json`). A module is one Lean file; its notes are `NOTES.md` or
`NOTES_<Stem>.md`. Output: `postpass.jsonl` (one row per finding: level module/article, item, severity review/info,
key, file, line, detail), `postpass.md`, `postpass_summary.json`.

| item | meaning |
|---|---|
| `no_reading_namespace`, `reading_unrelated` | A: no `Reading` definitions; a `Reading` definition that no theorem mentions |
| `no_satisfiable` | B: no satisfiable-like theorem |
| `no_redundancy_report` | C: no `follows_from` theorem and the notes do not say none was found |
| `sorry`, `axiom`, `no_consequence` | E: `sorry` token, axiom declaration, no theorem beyond readings and the model |
| `naive_without_collapse` | F: a `naive` definition without a collapse or fails theorem |
| `no_notes`, `notes_count_differs`, `notes_claims_no_sorry` | notes missing, or stating counts (theorems, lines, alternative readings) or a no-`sorry` claim that the Lean file contradicts (largest number in the first 40 lines; a line may state sub-counts) |
| `notes_name_unresolved`, `notes_name_elsewhere` | a Lean name in backticks that no module declares (stale), or that only another module declares |
| `notes_article_not_in_module` | the notes discuss an article the module has no declaration or comment for (review when it is in the reading section) |
| `lean_article_no_notes` | the module names an article in its declarations that the notes never mention |
| `alternative_unproved`, `alternative_prose_only` | an alternative names a `Reading` definition and no theorem relates it, or names no Lean definition |
| `coverage_gap` | with `--units`: units of the listing the FN3 matcher does not mark covered |

## FN6 findings join (`codes-free-join`)

Signals of the no-harness side: FN5 relations (`reading_relation`, `redundancy`, `naive_reading`) and NOTES review
candidates and questions (`free_candidate`, `free_question`). Of the harness side: IR `candidate:` lines of f6-interpret
runs (gap, tension, drafting), their non-xref check issues, `codes_judge` verdict errors and `review_candidate` flags, and
optionally the harness-side issues of an `f6_compare` pass 2. A unit is an article or a paragraph (`A12.P3`; a candidate's
paragraph is read from the references in its text). Classes: `agree_unit` (same paragraph flagged by both),
`agree_article` (both flag the article, elsewhere or without a paragraph), `free_only`, `harness_only`, `conflict`
(a redundancy theorem for a paragraph that the harness lists a `gap` on). Output: `join.jsonl`, `join_report.md`,
`join_summary.json`, `signals.jsonl` and `findings.jsonl`: rows `id, code, unit, info` for the findings flow
(`lawlean/interp/findings.py`, E2 reads `code` and `unit`); `code` is `free_<kind>` per signal and `join_<class>` per joined
unit, so E2 reports the new classes next to the existing ones.

## FN8 shared vocabulary (`codes-free-vocab`)

Across the modules: type names declared in several modules (`shared`, or `divergent` with different constructor sets), one
enumeration under several type names, constructor names used by different types, `Reading` definition names that repeat,
holder-like types (Person, Citizen, Role, Office, Body, ...), and Korean terms that docstrings quote (`"국민"`) attached to
the declaration the comment documents. Quoted terms are linked to `vocab/terms/terms.tsv` by surface or lemma (read only;
the seeds are never modified). Output: `vocab_candidates.jsonl` / `.tsv` (id, kind, name, status, modules, lean names,
constructors, term ids, note) and `vocab_report.md`; `--against` an earlier `vocab_candidates.jsonl` also writes
`vocab_new.jsonl`, the new-name diff for the owner's merge.
