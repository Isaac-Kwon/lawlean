# Viewer & visualization

## Viewer

A local app for browsing references between statutes, administrative rules, ordinances and decisions, and for seeing each article's defined terms, LLM results (IR, classification) and Lean code side by side. Everything lives in `viewer/` and only reads pipeline outputs.

```
pipeline OUT/ (jsonl · csv · lean)  ──build_index.py──▶  viewer.sqlite  ──▶  Electron app / web server mode
```

### 1. Build the index (Python 3.10+, standard library only)

```bash
python viewer/indexer/build_index.py --out out                       # → out/viewer.sqlite
python viewer/indexer/build_index.py --out out --lean-root lean      # also Lean Gen files and compile errors
python viewer/indexer/build_index.py --out out --fts law,admrule,precedent
```

| Option | Meaning |
|---|---|
| `--fts` | corpora whose text goes into full-text search (FTS5 trigram). Default `law`; also `all`, `none`. Title search always works |
| `--lean-root` | path to `lean/`; attaches `Lawlean/Gen/*.lean` and `OUT/llm/lean_errors/*.json` |
| `--db` | output path (default `OUT/viewer.sqlite`) |

The index is a single SQLite file, rebuilt from scratch each time (written to `*.building`, then swapped in). Re-run it after the pipeline produces more results. For reference: all statutes + administrative rules + decisions, with full text for law, admrule and precedent, gave 154k documents, 2.94M units, 1.6M edges — **2.5 GB in 3 minutes**.

### 2. Desktop app (Electron, Node 22.13+)

```bash
cd viewer/app
npm install
npm start -- --db ../../out/viewer.sqlite     # or File › Open index… (Ctrl/Cmd+O)
```

### 3. Web server mode

```bash
cd viewer/app
node src/server.js --db ../../out/viewer.sqlite     # http://127.0.0.1:8765/
```

Same screens and API. Listens on 127.0.0.1 by default; `--host 0.0.0.0` exposes it read-only, e.g. over Tailscale.

### 4. Using it

- Search (`/`): law titles, citations such as `개인정보 보호법 제15조제1항제2호`, `민법 14조의2`, `형법 283조`, unit IDs (`L011357.A15.P1`), or body text (3+ characters).
- Document view: metadata, parent and subordinate laws, a **relationship map** (edge counts with other documents), citing/cited tables, defined terms, LLM and Lean progress.
- Article view: references in the text are links (blue = reference, bold = another law, purple dotted = delegation, orange = ambiguous, red = missing target). Clicking a unit switches the side panel to it: references, cited by, defined terms, Lean (LLM draft + compiled Gen section and its errors), IR & classification, analyses (rows from the 03 CSVs + open-texture entries).
- Back / forward: Alt+← / →; the URL hash records the location.

Electron was chosen so that one JavaScript data layer (`api.js`) serves the desktop app, the Node web server and, later, a static web version (SQLite over HTTP range requests in the browser). Electron's bundled Node includes `node:sqlite`, so there is no native module to build.

## Visualize (`07_visualize.py`) {#visualize}

Writes standalone HTML files to open in a browser.

```bash
python scripts/07_visualize.py ego --out out --unit L011357.A15 --depth 1 --html out/viz/pipa15.html   # network around one article
python scripts/07_visualize.py laws --out out --top 150 --html out/viz/laws.html                       # citation network of laws
python scripts/07_visualize.py dashboard --out out --html out/viz/dashboard.html                       # charts of the analyses
```

| Mode | Shows |
|---|---|
| `ego` | references, delegation, subordinate laws, administrative rules, ordinances and decisions around one article or law |
| `laws` | law-level citation network of the N most-cited laws |
| `dashboard` | summary charts from the 03 / 03b / 03c outputs |

Color and shape both encode the corpus (so color is never the only cue); line style encodes the relation. The networks load vis-network from a CDN; pass `--vis-js` to point at a local copy for offline use.
