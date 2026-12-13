# lawlean app

The web viewer of [Lawlean](https://github.com/Isaac-Kwon/lawlean) results and the data layer it shares with the
desktop app. One npm workspace:

| Path | Package | What |
|---|---|---|
| `data/` | `@lawlean/data` | `DataSource` contract, `StaticSource` (lawlean-data), `DaemonSource` (local `lawleand`), query layer, pure data-to-view logic, the mock daemon and the export fixtures used by tests |
| `web/` | `@lawlean/web` | the web viewer (Vite, TypeScript, Svelte 5); published to GitHub Pages |

The desktop app lives in its own repository, [lawlean-desktop](https://github.com/Isaac-Kwon/lawlean-desktop). It
takes `data/` and the shared views of `web/src` from a sibling lawlean checkout by relative path.

```
npm ci             # in app/
npm run dev        # dev server; serves data/fixtures/export at /lawlean-data/ (LAWLEAN_DATA_DIR overrides;
                  # LAWLEAN_LEAN_DIR serves a split Lean tree at /lawlean-lean/)
npm run build      # web/dist/
npm run check      # svelte-check and tsc
npm test           # unit tests (vitest): data/ and web/
npm run e2e        # Playwright against the production build (needs `npx playwright install chromium`)
npm run fixtures   # regenerate data/fixtures (see data/scripts/)
```

The public site (isaack.dev/lawlean-viewer/) is built by the lawlean-viewer repository from a pinned commit of this one
(`.github/lawlean.ref` there); this repository does not deploy it.

Third-party notices: [web/THIRD_PARTY_NOTICES.md](web/THIRD_PARTY_NOTICES.md). The history of these files before
2026-12-13 is that of the former lawlean-viewer repository (`git log --follow` crosses the move).
