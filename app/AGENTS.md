# lawlean app (web viewer and shared data layer) — agent guide

Web viewer for lawlean results (`web/`) and the data layer it shares with the desktop app (`data/`). The public site is not deployed from here: the lawlean-viewer repository checks out a pinned lawlean commit (`.github/lawlean.ref` there), runs the checks and tests of `data/` and `web/`, builds `web/` with `BASE_PATH=/lawlean-viewer/` and deploys it with GitHub Pages. lawlean holds no token for that repository; to publish a change, bump the pin there. The build workflow here still builds and tests the viewer and keeps it as an artifact. The desktop app is the separate repo lawlean-desktop (sibling checkout); it imports `data/` and the shared views by relative path, so changes to `data/src` or to `web/src/lib` and `web/src/views` must keep it building.

## Purpose
1. Let a person understand the structure of each statute (편/장/절/조/항/호/목, citations, delegations).
2. Let a person review whether the Lean formalization of each provision is right: statute text → natural-language structure (clause split, roles, keyword movement) → sym norms → Lean (pure and human-readable versions).
3. From any frequent term, show every Lean option linked to it and the provisions each came from.
4. Fast statistics with include/exclude filters (phrases, norm kinds, law categories).

## Architecture
- Vite + TypeScript + Svelte 5. All data access goes through the `DataSource` interface (contract: `docs/contracts/datasource.ts` at the lawlean repo root):
  - `StaticSource`: fetches sharded files from lawlean-data (`https://isaack.dev/lawlean-data/` or a local path in dev).
  - `DaemonSource`: talks to the local `lawleand` daemon (GUI). Run controls and job monitor appear only when `source.canRun`.
- Heavy queries on the web use DuckDB-WASM and must show a loading bar; desktop runs them in the daemon. Keep the same SQL for both.
- Base path comes from config (`BASE_PATH`), so the site can move to a subdomain later. lawlean-data may become a git submodule later; do not assume either way.

## Views added by MP3 and PV4 (loaded lazily, own chunks)
- `#/map` (`MapView.svelte`): law map, squarified treemap with folds, Canvas 2D arcs; pure logic in `data/src/lawmap.ts`. `#/ego/<uid>` (`EgoView.svelte`): ego network of a law or article, in-house SVG with radial or force layout; logic in `data/src/ego.ts`. Both read `analyses/` of the export tree through `source.analysisText` (export.md §9). Fixtures: `data/fixtures/export/analyses`, made by `data/scripts/make-analyses-fixtures.py` from the lawmap stage and the analyses exporter, not by hand (re/status included: from an invented cc_status run and enumerate units, run through the same exporter; `data/test/analyses-fixtures.test.ts` checks the manifest against the files). Parity with `07_visualize.py`: `web/docs/ego-parity.md`.

## Interpretation view (lazy chunks)
- `#/interp` (`InterpView.svelte`, linked from the Laws and Analysis pages, not the header, which has no room): study stages (`interp/studies/*`) and the laws or code slugs that have outputs; `#/interp/study/<stage>` and `#/interp/law/<law or slug>`. In `LawView` an "Interpretation outputs" panel (`InterpPanel.svelte`) opens lazily: a chooser of the tracks present (harness, batch, haiku, free), then the stage entries (`InterpEntries.svelte`) with their files and a file viewer (`InterpFile.svelte`: `.lean` through `LeanCode`, other files as monospace text, first 200 KB then "Show all"). Files cut by law are listed as parts. The notice "model output, not compiled, not legal advice" is on every one of these views.
- Data layer: `InterpReader` in the contract (`interpIndex`, `interpProvenance`, `interpLaws`, `interpStages`, `interpStudies`, `interpStudy`, `interpBlob`), implemented by `ExportReader` in `static.ts`; pure parsing and path rules in `data/src/interp.ts`. `.lean` blobs come from the Lean tree (`lean` of export.json, else `lean_split.url` of the interp index, same fetch rules as `leanFile`); other blobs from the data site; one request per file, `.gz` exactly when export.json says `encoding: "gzip"`. Raw message batches (path with a `batches` component) are never fetched: they are in the repository, not on Pages, and shown as repository-only with a GitHub link. `interpLawTracks(uid)` merges the tracks filed under the uid and under slugs that are aliases of it (`aliases` of the index, else the six codes found by title in the law index; `_run` has no alias), each entry labelled with its key. A data set without `interp/` gives null or empty results; `DaemonSource` always does.
- Fixtures: `data/fixtures/interp/{data,lean}`, made by `data/scripts/make-interp-fixtures.py` from the real exporter (`scripts/interp_export.py write`) on a few invented runs, not by hand. Optional real-data test: set `LAWLEAN_INTERP_DATA` to a local `lawlean-data/interp` (its sibling `lawlean-lean` is read for Lean files).

## Design
- Dense work-tool UI (editor-like), not a marketing page. Typography, spacing, restrained colour; no gradients, glassmorphism, emoji or generic "AI" decoration.
- Design tokens + light/dark theme; contrast checked. No CDN fonts or scripts.

## Rules
- Tests: vitest for pure modules; Playwright against the production build for flows. On Windows check who owns the preview port before killing anything.
- Report every npm package added/changed (name, old→new, why). Prefer small in-repo code over new packages.
- No private material, no keys. Push only on the maintainer's instruction.
- UI text English first, Korean translation via an i18n table. Agent docs in English.
