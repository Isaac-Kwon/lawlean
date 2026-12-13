# lawlean app (web viewer and shared data layer) — agent guide

Web viewer for lawlean results (`web/`) and the data layer it shares with the desktop app (`data/`). The viewer is built by the lawlean Actions workflow and deployed to the lawlean-viewer GitHub Pages. The desktop app is the separate repo lawlean-desktop (sibling checkout); it imports `data/` and the shared views by relative path, so changes to `data/src` or to `web/src/lib` and `web/src/views` must keep it building.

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

## Design
- Dense work-tool UI (editor-like), not a marketing page. Typography, spacing, restrained colour; no gradients, glassmorphism, emoji or generic "AI" decoration.
- Design tokens + light/dark theme; contrast checked. No CDN fonts or scripts.

## Rules
- Tests: vitest for pure modules; Playwright against the production build for flows. On Windows check who owns the preview port before killing anything.
- Report every npm package added/changed (name, old→new, why). Prefer small in-repo code over new packages.
- No private material, no keys. Push only on the maintainer's instruction.
- UI text English first, Korean translation via an i18n table. Agent docs in English.
