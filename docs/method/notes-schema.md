# NOTES schema for no-harness runs

A no-harness run (plain Lean files, no IR) leaves its review record in `NOTES.md`, or in `NOTES_<Module>.md`
per module of a Lake project. The schema below lets a reader who does not read Lean see, article by article,
how the provision was read and what is uncertain, and lets `scripts/codes_free.py notes-check` and `review`
process the record. Code: `lawlean/nh/notes_schema.py` (parser, validator), `lawlean/nh/notes_free.py`
(best-effort reading of files that predate the schema), `lawlean/nh/review.py` (records and sheet).
The text a model is asked to follow is `lawlean/nh/prompt_notes.md`.

## Layout

Text before the first article heading is free (status, modelling choices). Then one section per article:
`## 제N조`, `## 제N조의M`, and for supplementary provisions `## 부칙 제N조`. Each section has six `###`
subsections with exactly these names, in this order:

| Subsection | Content |
|---|---|
| `### Reading` | the chosen reading in plain words; the Lean names that carry it after `Lean:` (backticked) |
| `### Assumptions` | what was taken for granted |
| `### Alternatives` | each entry: description, `Lean:` the `Reading.*` definition, `Theorem:` the theorem relating it to the chosen reading (`Theorem: none` if there is none) |
| `### Open questions` | what the text leaves open |
| `### Precedent hooks` | cases that bear on the article; `- unverified` unless `- source: <where read>` |
| `### Review candidates` | tensions, gaps, redundancies for a reviewer (never "errors") |

Rules: an empty subsection is written `- none`. A paragraph-level note starts `- ②:` (circled number; several:
`- ②③:`). Entries are bullets (continuation lines indented) or blank-line separated paragraphs.

## Checks (`notes-check`)

Errors: `missing_article` (an article of the units listing has no section in any file of the run),
`missing_subsection`, `duplicate_subsection`, `unknown_subsection`, `wrong_order`, `empty_subsection`,
`duplicate_article`, `dangling_name` (a name after `Lean:` in Reading or Alternatives is not a declaration of
the Lean sources), `dangling_theorem` / `not_a_theorem` (name after `Theorem:`), `not_schema` (file is free-form).
Warnings: `hook_unmarked`, `alternative_without_name`, `alternative_without_theorem`, `article_in_several_files`.
A name matches a declaration when it equals the full name or a tail of it on dotted components
(`Reading.X` matches `KRConst.Reading.X`); structure fields count as declarations.
Outputs: `notes_check.json`, `notes_issues.tsv` (severity, code, file, line, article, message).

## Review record (`review`)

`review.jsonl`: one record per article of the listing (and per 부칙 section named in the notes): `unit_id`, `label`,
`text`, `units` (paragraphs and items with FN3 coverage status and evidence), `coverage` (summary), `reading`,
`assumptions`, `alternatives` (each with the FN5 relation rows joined by Lean name), `open_questions`,
`precedent_hooks` (`status` unverified or sourced), `review_candidates`, `relations` (rows of `relations.jsonl`
touching the article's units), `notes_files`, and `provenance`:

- `schema`: from a schema-valid section;
- `best_effort`: mapped from a free-form file (headings classify the section, an article reference in the lead of
  an item, in a table's first cell, or a paragraph sign such as `12③` maps it to articles; case numbers found in a
  mapped item become `unverified` hooks);
- `mixed`: both; `none`: no note names the article.

A last record with `kind: general` holds items that no article reference could place and the sections about the
file as a whole. `review_sheet.md` shows the same, one block per article, with the statute text quoted exactly.
Best-effort mapping is a reading aid: check the mapped items against the NOTES file before relying on them.
