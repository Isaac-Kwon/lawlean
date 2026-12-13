# Migration checklist: lawlean/viewer/app renderer -> app/web (formerly lawlean-viewer)

Features of the old viewer (`src/renderer`) and where each goes. "Data" means export v1 does not carry it yet.

## Navigation and search
- [x] Hash routes; browser back and forward work
- [x] Law title search with kind filter
- [x] Keyboard shortcuts (`/` focuses search); back and forward buttons on desktop
- [x] Jump by citation text ("민법 제14조의2") or unit id from one search box
- [x] Phrase search over article text, include and exclude (Statistics view, V3.2)
- [ ] Corpus filter: admin rules, ordinances (with data), precedents and old versions (Data)

## Law page
- [x] Article outline with 편/장/절/관 headings (V2.2)
- [x] Metadata: kind, status, dates, ministries, source file (V2.2)
- [x] Parent and subordinate laws (V2.2)
- [x] Relations graph around the document (V3.4; `index/edges_summary.tsv`)
- [x] Documents cited / citing, with counts per kind (V3.4)
- [x] Defined terms of the law on its page
- [x] Full text search (desktop only, needs the query catalog; the export has no text)

## Article page
- [x] Text with 항/호/목 marks, unit ids, amendment tags (V2.2)
- [x] Reference links inside the text, styled by kind, ambiguous and missing (V2.2)
- [x] Previous / next article (V2.2)
- [x] Cites, cited by, delegation targets (V2.2)
- [x] Norm list per article with source clause (V2.3)
- [x] Lean with syntax highlighting (V2.3)
- [x] Terms used and defined in a unit; references narrowed to a paragraph or item; copy unit id
- [x] Candidate definitions from other laws
- [ ] Article category and role / addressee / object badges (Data: not in export v1)

## Term page
- [x] Definition text and uses (V2.4)
- [x] Same-named definitions in other laws (one entry per law on the Words page)

## Analysis views (V3.4)
From the public query tables (web and desktop, `#/analysis`):
- [x] Closure over references with phrase include/exclude; hub laws; delegations without a target
- [x] Terms defined in several laws; laws not yet in force at a date; open-texture phrase counts

From local run outputs (desktop only; `Run outputs` reads any CSV, JSONL or JSON output of a run):
- [x] Conflict candidates (`conflicts.json`): list and text filter
- [x] Stage 03 CSVs, legal notes, drift and open-texture tables, as tables
- [x] Conflict detail with both articles and their Lean side by side
- [x] Per-unit and per-law notes from local runs (desktop)
- [x] Published notes and review candidates per law and article, conflicts side by side, on web and desktop
- [x] Model and Lean progress counts per law
- [ ] Lean compile errors per document (Data: the export does not compile)

## Not carried over
- Opening a local SQLite index: the GUI uses the daemon instead (V3.1).

## Running
- `npm run dev` or `npm run preview` serves `fixtures/export` at `/lawlean-data/`; `LAWLEAN_DATA_DIR=<dir>` serves another export tree.
- Build settings: `BASE_PATH` (default relative), `VITE_DATA_URL` (default `../lawlean-data/`, beside the site).
- `npm test`, `npm run check`, `npm run e2e`, `npm run fixtures`, then `python scripts/make-parquet.py`.
- `LAWLEAN_TARGET=gui npm run build` writes the desktop build to `dist-gui/`; `node scripts/mock-daemon.mjs` stands in for the daemon.
