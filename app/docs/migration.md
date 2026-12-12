# Migration checklist: lawlean/viewer/app renderer -> lawlean-viewer

Features of the old viewer (`src/renderer`) and where each goes. "Data" means export v1 does not carry it yet.

## Navigation and search
- [x] Hash routes; browser back and forward work
- [x] Law title search with kind filter
- [ ] Keyboard shortcuts (`/` focuses search)
- [ ] Jump by citation text ("민법 제14조의2") or unit id from one search box
- [ ] Full-text search over unit text (V3.2: needs query tables)
- [ ] Corpus filter: admin rules, ordinances (with data), precedents and old versions (Data)

## Law page
- [x] Article outline with 편/장/절/관 headings (V2.2)
- [x] Metadata: kind, status, dates, ministries, source file (V2.2)
- [x] Parent and subordinate laws (V2.2)
- [ ] Relations graph around the document (V3.4; `index/edges_summary.tsv`)
- [ ] Documents cited / citing, with counts per kind (V3.4)
- [ ] Defined terms of the law on its page (search them on the Words page)

## Article page
- [x] Text with 항/호/목 marks, unit ids, amendment tags (V2.2)
- [x] Reference links inside the text, styled by kind, ambiguous and missing (V2.2)
- [x] Previous / next article (V2.2)
- [x] Cites, cited by, delegation targets (V2.2)
- [x] Norm list per article with source clause (V2.3)
- [x] Lean with syntax highlighting (V2.3)
- [ ] Terms used and defined in a unit
- [ ] Candidate definitions from other laws (Data)
- [ ] Article category and role / addressee / object badges (Data: not in export v1)

## Term page
- [x] Definition text and uses (V2.4)
- [x] Same-named definitions in other laws (one entry per law on the Words page)

## Analysis views (V3.4)
- [ ] Conflict candidates: list, filters, detail (Data)
- [ ] Legal notes: mutatis, deeming/presumption, periods, transitional rules, unconstitutionality, missed amendments (Data)
- [ ] Analysis results and open-texture concepts (Data)
- [ ] LLM / Lean progress per document (Data)

## Not carried over
- Opening a local SQLite index: the GUI uses the daemon instead (V3.1).

## Running
- `npm run dev` or `npm run preview` serves `fixtures/export` at `/lawlean-data/`; `LAWLEAN_DATA_DIR=<dir>` serves another export tree.
- Build settings: `BASE_PATH` (default relative), `VITE_DATA_URL` (default `../lawlean-data/`, beside the site).
- `npm test`, `npm run check`, `npm run e2e`, `npm run fixtures`.
