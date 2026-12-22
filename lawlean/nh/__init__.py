# SPDX-License-Identifier: Apache-2.0
"""Tools for no-harness runs: plain Lean-core files plus NOTES.md, no IR (design: F6_APPLY_NOHARNESS FN3-FN5).

  leanscan   comments, declarations, structure fields and article references of a Lean file
  coverage   FN3: which 조/항/호 units of a units listing a Lean file covers (covered / likely / missing)
  leanrun    run `lake env lean` (single file, or the modules of a Lake project in import order)
  lineage    FN4: lineage block of a run manifest
  check      FN5: compile, relation extraction (relations.jsonl), satisfiable flag
  notes_schema  FR1/FR2: NOTES schema, parser, validator (prompt_notes.md asks a model for the format)
  notes_free    FR3: best-effort reading of free-form NOTES
  review        FR2/FR3: notes-check driver, review.jsonl records, review_sheet.md
"""
