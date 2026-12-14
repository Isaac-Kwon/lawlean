# Third-party notices

This repository includes or ships the third-party material listed below. Each entry names the files it
covers, the copyright holder and the license; full license texts are in `third_party/licenses/`.

### Poppins (lettering of the Lawlean logo)
- Files: `docs/brand/*.svg`
- The lettering in these SVGs is glyph outlines of Poppins Bold and Poppins Regular.
- Copyright 2020 The Poppins Project Authors (https://github.com/itfoundry/Poppins).
- License: SIL Open Font License 1.1, `third_party/licenses/Poppins-OFL.txt`.

### dagre (layered layout of the command flow diagram)
- Files: `website/docs/assets/dagre.min.js` (`@dagrejs/dagre` 3.1.5, `dist/dagre.min.js` from the npm package, downloaded from the npm
  registry, with the trailing source-map and licence-pointer comments replaced by a one-line licence comment; it includes graphlib).
- Copyright (c) 2012-2014 Chris Pettitt.
- License: MIT, `third_party/licenses/dagre-MIT.txt`.
- Used by the docs page `Command flow` (`website/docs/assets/cli-flow.js`) to place nodes, route edges around them and
  reserve room for the edge labels. Loaded from the site itself, never from a CDN.

### Dependencies
Python packages, Lean 4 and Mathlib, and the corpora are installed or fetched separately (see README);
this repository does not redistribute them. Their licenses apply as published by their authors.
