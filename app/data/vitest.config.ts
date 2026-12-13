// SPDX-License-Identifier: Apache-2.0
import { resolve } from "node:path";
import { defineConfig } from "vitest/config";
import { codeStamp } from "./data-stamp.mjs";

export default defineConfig({
  define: { __NO_WASM__: "false", __CODE_STAMP__: JSON.stringify(codeStamp(resolve("fixtures/export"))) },
  test: { include: ["test/**/*.test.ts"] },
});
