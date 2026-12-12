# Lawlean Viewer

> **Deprecated.** This viewer is replaced by the `lawlean-viewer` repository (web) and `gui/` (desktop). It stays until the remaining features are ported (`docs/migration.md` there); no new features are added.
> 이 뷰어는 `lawlean-viewer` 저장소(웹)와 `gui/`(데스크톱)로 대체되었습니다. 남은 기능을 옮길 때까지 보존하며 새 기능은 추가하지 않습니다.

A local app for browsing cross-references between Korean statutes, administrative rules, local ordinances and precedents, and for reading the defined terms, LLM output (IR, classification) and Lean code attached to each article.

법령·행정규칙·자치법규·판례 사이의 참조관계를 바로 찾아보고, 조문마다 정의어·LLM 결과·Lean 코드를 같이 보는 로컬 앱입니다.

```
pipeline OUT/ (jsonl, csv, lean)  --build_index.py-->  viewer.sqlite  -->  Electron app / web server mode / (later) static web
```

- The viewer only **reads** pipeline files. All viewer code lives in `viewer/`.
- The index is a **single SQLite file**. Desktop and web use the same file, and it can be published as is as a dataset (e.g. on Zenodo).

## 1. Build the index (Python 3.10+, standard library only)

```bash
python viewer/indexer/build_index.py --out out                       # -> out/viewer.sqlite
python viewer/indexer/build_index.py --out out --lean-root lean      # also attach Lean Gen files and compile errors
python viewer/indexer/build_index.py --out out --fts law,admrule,precedent
```

| Option | Meaning |
|---|---|
| `--fts` | Corpora whose unit text gets full-text search (FTS5 trigram). Default `law`; also `all`, `none`. Title search always works. |
| `--lean-root` | Path to `lean/`. Attaches `Lawlean/Gen/*.lean` and `OUT/llm/lean_errors/*.json`. |
| `--db` | Output path (default `OUT/viewer.sqlite`). |

What gets loaded: `laws.jsonl`, `docs_*.jsonl`, `units*.jsonl`, `edges*.jsonl`, `terms*`/`term_uses*`, `llm/<task>/*.jsonl`, `lean/Lawlean/Gen/*.lean` + `llm/lean_errors/`, `conflicts/conflicts.json`, `implicit_terms.jsonl` (stage 03g), and every `*.csv`/`*.jsonl` under `analysis/`, `analysis_ext/`, `open_texture/`, `legal/`, `temporal/` (except `in_force_*.jsonl`). Rows of those last files are stored as JSON and linked to every unit ID found in any column, so new columns or files from the pipeline show up without viewer changes.

Each run rebuilds from scratch (it writes `*.building` and swaps it in at the end). Rerun it after the pipeline produces more output, e.g. new LLM results.

Reference numbers (2026-12-09, cloud container): all statutes + admin rules + precedents (reference edges for statutes and admin rules only), full-text index on law, admrule and precedent: 154k documents, 2.94M units, 1.6M edges, **2.5 GB, 3 minutes**. Indexing ordinance text adds several GB more [estimate].

## 2. Desktop app (Electron)

Requires Node 22.13+.

```bash
cd viewer/app
npm install
npm start -- --db ../../out/viewer.sqlite     # or File › Open Index… (Ctrl/Cmd+O) in the app
```

The app remembers the last index it opened. `LAWLEAN_DB` also works.

## 3. Web server mode (browser, no Electron)

```bash
cd viewer/app
node src/server.js --db ../../out/viewer.sqlite     # http://127.0.0.1:8765/
```

Same UI and API. Binds to 127.0.0.1 by default (`--host 0.0.0.0` to expose it, e.g. over Tailscale). Read-only.

## 4. Using it · 쓰는 법

**Search box** (`/` key) accepts:
- a law title (법령명), e.g. `민법`
- a Korean citation (조문 표기), e.g. `개인정보 보호법 제15조제1항제2호`, `민법 14조의2`, `형법 283조`
- a unit ID, e.g. `L011357.A15.P1`
- a phrase from the text (3+ characters), e.g. `정당한 사유`

검색창(`/` 키)에는 법령명, 조문 표기(`민법 14조의2`처럼 "제"를 빼도 됨), 단위 ID, 본문 문구(3글자 이상)를 넣을 수 있습니다. 조문 표기에서 항을 빼고 호만 적으면(`제15조제2호`) 항이 하나뿐인 조문으로 보고 찾습니다.

**Article category · 조문 분류 (v2):** each article with an IR or classify result shows its role as a coloured bilingual badge, in the outline (Korean label only) and next to the article heading (IR preferred over classify). A dashed badge with `?` means the label is ambiguous (top-1 minus runner-up score < 0.2, or top-1 < 0.5); the runner-up is shown as `≈ …`. Stored v1 values (obligation, power, …) are converted with the same rules as `lawlean/llm/categories.py` `convert_v1` and marked `(v1: …)`. Labels and colours: `app/src/renderer/categories.js`.

**Norm axes · 규범 축 (IR v3):** the IR tab lists each norm with its slot, unit, kind, role (18 values), addressee 수범자 (+ class) and object 대상 (+ class); a dashed badge with `?` marks an ambiguous role with its runner-up `≈ …`, and `≈` after an addressee or object is the alternative reading. In the article text each unit carries small chips for the norms sitting in it (slot + role) and each paragraph its category (from `category_parts`, or derived from roles when absent). The article heading shows the role profile (norms per role) next to the category; a derived category is marked so in its tooltip. Spec: `gold/norm_axes.md`.

**Document view:** metadata, parent and subordinate laws, a relation graph (edge counts to and from other documents), tables of cited and citing documents, defined terms, LLM/Lean progress.

**Article view:** reference expressions in the text are links. Click any unit (항·호·목) and the right panel switches to it, with tabs for references, incoming references, defined terms (plus **candidate definitions in other laws · 다른 법령의 정의 후보** from stage 03g: terms the article uses but its law does not define, with possible definitions elsewhere matched by name; shown dashed and labelled as candidates, never as references), Lean (LLM draft plus the matching section of the compiled Gen file and its errors), IR/classification, and analyses (rows of the stage-03 CSVs and open-texture concepts).

본문 색 구분 · Colors in the text:

| 표시 | Meaning | 뜻 |
|---|---|---|
| blue underline | reference | 추출된 참조 |
| bold | reference to another law | 다른 법령 참조 |
| dashed purple | delegation (대통령령으로 정하는 …) | 위임 |
| orange | ambiguous resolution | 해소가 애매함 (refcheck 대상) |
| red | law resolved, unit missing | 법령은 찾았지만 해당 조·항이 없음 |

**Legal tab · 법적 주석** (right panel): everything the rule checks attached to this unit — conflicts it takes part in, mutatis mutandis (준용, with targets and "A는 B로 본다" substitutions), deeming vs presumption (간주/추정), periods (기간), Constitutional Court annotations (위헌·헌법불합치), delegation without basis (위임 근거 없음), definition-scope conflicts, and amendment drift (개정 누락, `temporal/drift.csv`). Transitional rules (부칙 경과규정) are per law, so they appear on the document page under "Document-level notes".

**Conflicts · 충돌** (top bar): the list from `06_conflicts.py report` (`conflicts/conflicts.json`, schema `lawlean.conflicts/v1`), filterable by bucket, kind, law or unit ID. Opening an item shows the rule resolution, LLM verdict, reasoning, counterexample and precedents, with both articles (A and B) and their Lean side by side. The document page links to the conflicts that involve it.

충돌 목록은 버킷(해석 필요, 규칙 해소·미검토, 개정 필요, 추출·형식화 오류 등)과 종류로 거를 수 있고, 항목을 열면 두 조문과 각 Lean 을 나란히 봅니다.

Back/forward: Alt+←/→. Every view has its own URL hash, so history works.

## 5. Layout

```
viewer/
  indexer/build_index.py     OUT -> SQLite (schema at the top of the file)
  app/src/core/db.js         opens SQLite (node:sqlite, no native build)
  app/src/core/api.js        data API: meta, search, doc, unit, term, egoGraph, conflicts, conflict; depends only on db {all, get}
  app/src/main.js            Electron: exposes api over IPC
  app/src/server.js          Node HTTP: /api/<name>?a=<json>
  app/src/renderer/          UI (plain HTML/JS/CSS, no build step)
  app/src/selftest.js        node src/selftest.js --db …: checks API responses and timing
```

### Why Electron (not Tauri)
- The data layer (`api.js`) is plain JavaScript, so the same code runs in the desktop app (Electron), a web server (Node) and later a static web build (SQLite in the browser via sql.js/wasm). With Tauri the backend is Rust, so a web version would need the data layer rewritten.
- Electron 45 ships Node 24 with built-in `node:sqlite`, so there is **no native module build**; `npm install` is all.
- Cost: app size (~100 MB). Acceptable for a local tool; add electron-builder later if installers are needed.

### Putting it on the web (undecided, notes)
- With a server: run `server.js` as is (read-only SQLite).
- Static hosting (e.g. GitHub Pages): replace `db.js` with an HTTP-range SQLite reader such as sql.js-httpvfs; `api.js` and the UI stay the same [estimate: requests per query on a 2.5 GB file need measuring]. The index file itself would be distributed as the Zenodo dataset.

## 6. Gold review page · 정답 검토 페이지

`viewer/review/index.html` is a separate, self-contained page for reviewing the gold labels: load gold and model-output jsonl files, review with the keyboard, export the reviewed jsonl. It doesn't need the index or a server. See [review/README.md](review/README.md).

## 7. Limits / TODO
- Precedent reference edges (`edges_precedent.jsonl`) appear only after stage 02c has run.
- Inline links are placed by searching each edge's `surface` string in the text (edges carry no character offsets), so repeated identical expressions can be linked to the wrong occurrence.
- The relation graph is 1 hop only. Multi-hop and per-corpus filters are next.
- No old-version (`L…@MST`) comparison view yet.
