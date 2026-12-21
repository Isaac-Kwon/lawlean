# Reader views (RV1-RV3)

Review aids for reading a statute; nothing here is legal advice. All data comes from the `re/` files of the analyses tree (export.md §9), read through `source.analysisText`; logic is in `app/data/src/reader.ts` (pure, tested by `data/test/reader.test.ts`).

| Route | View | Data |
|---|---|---|
| `#/read/<article uid>` | `ReadView.svelte` | `re/bundles` (one shard read per law, the article's line and the law's header line), `re/titles.tsv`, statute text from the pinned corpus by uid |
| `#/duties/<law uid>` | `DutiesView.svelte` | `re/obligations`, precision from `manifest.json` (`families.<obligations family>.precision_label`; the counts recorded at adoption, 21 correct, 7 partly, 2 wrong of 30, are shown when the manifest has none) |
| panel in the reading view | `ImpactPanel.svelte` | `re/impact`; links to `#/ego/<uid>` |

- The export holds no statute text, so 준용 targets, term definitions and the article itself are read from the corpus on demand (targets of laws that are not in the data set are not requested). Substitutions ("A는 B로 본다") are applied to the target text in the browser and every replaced piece is marked rule-based; a toggle shows the original.
- Term hover: terms the bundle lists for a unit are marked in that unit's text; the definition is the text of `defined_in`, loaded on first hover or focus.
- An optional `reading_ko` (bundle record or unit) shows as a "Lean reading" block under the unit; absent means no block.
- Obligation export (Markdown, CSV) is built in the browser; both carry the review-aid notice and the precision line; CSV starts with a BOM for spreadsheet programs.
- Uncertain items carry `uncertain` and a `why` code (manifest `codes.why`, table in `reader.ts`).
- Korean strings: `web/src/lib/readerKo.ts`.
