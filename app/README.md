<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lawlean-logo-horizontal-dark.svg">
    <img src="docs/brand/lawlean-logo-horizontal.svg" alt="Lawlean" width="300">
  </picture>
</p>

# lawlean-viewer

Web viewer for [Lawlean](https://github.com/Isaac-Kwon/lawlean) results: statute structure, citations and
delegations, the path from statute text to Lean, word lookups and statistics. The same UI runs in the
desktop app (`desktop/`).

```
npm ci
npm run dev        # dev server; serves fixtures/export at /lawlean-data/ (LAWLEAN_DATA_DIR overrides;
                  # LAWLEAN_LEAN_DIR serves a split Lean tree at /lawlean-lean/)
npm run build      # dist/ (LAWLEAN_TARGET=gui builds dist-gui/ for the desktop app)
npm test           # unit tests (vitest)
npm run e2e        # Playwright against the production builds
```

Desktop app: see [desktop/README.md](desktop/README.md). Third-party notices:
[THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
