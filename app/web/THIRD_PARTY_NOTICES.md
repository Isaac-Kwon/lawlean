# Third-party notices

This repository includes or ships the third-party material listed below. Each entry names the files it
covers, the copyright holder and the license; full license texts are in `third_party/licenses/`.

### Poppins (lettering of the Lawlean logo)
- Files: `public/favicon.svg`, `public/lawlean-mark-dark.svg` (mark only, no lettering), `docs/brand/*.svg`, `desktop/build/icon.png`
- The lettering in these SVGs is glyph outlines of Poppins Bold and Poppins Regular.
- Copyright 2020 The Poppins Project Authors (https://github.com/itfoundry/Poppins).
- License: SIL Open Font License 1.1, `third_party/licenses/Poppins-OFL.txt`.

### Pretendard and D2Coding (desktop app fonts)
- Files: `PretendardVariable.woff2` (npm `pretendard` 1.3.9, unmodified) and `d2coding-full.woff2` (npm `d2coding` 1.3.2, the regular weight, unmodified), emitted into the desktop (gui) build only; the web build does not contain them. They are served from the app bundle, never from a CDN.
- Pretendard: Copyright (c) 2021, Kil Hyung-jin (https://github.com/orioncactus/pretendard), with Reserved Font Name Pretendard. License: SIL Open Font License 1.1, `third_party/licenses/Pretendard-OFL.txt`.
- D2Coding: Copyright (c) 2015, NAVER Corporation (https://www.navercorp.com), with Reserved Font Name D2Coding. License: SIL Open Font License 1.1, `third_party/licenses/D2Coding-OFL.txt`.

### Bundled into the build
Found by listing the modules of the production bundles (web and desktop UI).
| Package | Version | Copyright | License | Text | Web | Desktop |
|---|---|---|---|---|---|---|
| @duckdb/duckdb-wasm (JS and `duckdb-eh.wasm`) | 1.32.0 | Stichting DuckDB Foundation | MIT | `duckdb-wasm.txt`, `duckdb.txt` | yes | no |
| apache-arrow | 17.0.0 | The Apache Software Foundation | Apache-2.0 | `apache-arrow.txt`, `apache-arrow-NOTICE.txt` | yes | no |
| flatbuffers | 24.12.23 | the FlatBuffers authors (Google) | Apache-2.0 | `flatbuffers.txt` | yes | no |
| svelte (runtime) | 5.60.2 | Svelte contributors | MIT | `svelte.txt` | yes | yes |
| clsx | 2.1.1 | Luke Edwards | MIT | `clsx.txt` | yes | yes |
| tslib | 2.9.1 | Microsoft Corporation | 0BSD | `tslib.txt` | yes | no |

### Desktop app
The installers ship Electron, which carries its own `LICENSE` and `LICENSES.chromium.html` inside the
installed application.
