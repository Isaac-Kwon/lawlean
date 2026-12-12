import { createReadStream, existsSync, statSync } from "node:fs";
import { extname, resolve, sep } from "node:path";
import { svelte } from "@sveltejs/vite-plugin-svelte";
import type { Connect, Plugin } from "vite";
import { defineConfig } from "vitest/config";

/**
 * Dev and preview only: serves an export tree at /lawlean-data/ (the default data URL, a sibling of the site).
 * LAWLEAN_DATA_DIR points it at real data; the default is the fixtures. Nothing is copied into the build.
 */
function localData(): Plugin {
  const dir = resolve(process.env.LAWLEAN_DATA_DIR ?? "fixtures/export");
  const serve: Connect.NextHandleFunction = (req, res) => {
    const path = decodeURIComponent((req.url ?? "/").split("?")[0]!);
    const file = resolve(dir, "." + path);
    if (!file.startsWith(dir + sep) || !existsSync(file) || !statSync(file).isFile()) {
      res.statusCode = 404;
      res.end("not found");
      return;
    }
    res.setHeader("content-type", extname(file) === ".json" ? "application/json" : "text/plain; charset=utf-8");
    createReadStream(file).pipe(res);
  };
  return {
    name: "lawlean-local-data",
    configureServer: (s) => void s.middlewares.use("/lawlean-data", serve),
    configurePreviewServer: (s) => void s.middlewares.use("/lawlean-data", serve),
  };
}

/** Content-Security-Policy for the built page (the dev server needs inline styles for HMR). */
function csp(): Plugin {
  return {
    name: "lawlean-csp",
    apply: "build",
    transformIndexHtml() {
      const data = process.env.VITE_DATA_URL ?? "";
      const extra = /^https?:\/\//.test(data) ? " " + new URL(data).origin : "";
      const content = `default-src 'self'; connect-src 'self'${extra}; img-src 'self' data:; object-src 'none'; base-uri 'self'`;
      return [{ tag: "meta", attrs: { "http-equiv": "Content-Security-Policy", content }, injectTo: "head-prepend" }];
    },
  };
}

export default defineConfig({
  // Relative by default, so the site works under any path; BASE_PATH overrides.
  base: process.env.BASE_PATH ?? "./",
  plugins: [svelte(), localData(), csp()],
  test: { include: ["test/**/*.test.ts"] },
});
