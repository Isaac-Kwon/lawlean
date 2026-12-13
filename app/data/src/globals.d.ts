// SPDX-License-Identifier: Apache-2.0
/** True in the desktop build, where the daemon runs queries (vite.config.ts). */
declare const __NO_WASM__: boolean;
/** The code commit of the data at build time (scripts/data-stamp.mjs). */
declare const __CODE_STAMP__: import("../data-stamp.mjs").CodeStamp | null;
