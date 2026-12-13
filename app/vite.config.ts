import { createReadStream, existsSync, statSync } from "node:fs";
import { extname, resolve, sep } from "node:path";
import { svelte } from "@sveltejs/vite-plugin-svelte";
import type { Connect, Plugin } from "vite";
import { defineConfig } from "vitest/config";
import { codeStamp, headVersion } from "./scripts/data-stamp.mjs";

const dataDir = resolve(process.env.LAWLEAN_DATA_DIR ?? "fixtures/export");

const leanDir = process.env.LAWLEAN_LEAN_DIR ? resolve(process.env.LAWLEAN_LEAN_DIR) : null;

/**
 * Dev and preview only: serves an export tree at /lawlean-data/ (the default data URL, a sibling of the site).
 * LAWLEAN_DATA_DIR points it at real data; the default is the fixtures. Nothing is copied into the build.
 */
function localData(): Plugin {
  // Without a directory every request is answered 404, like a site that is not there.
  const serve = (dir: string | null): Connect.NextHandleFunction => (req, res) => {
    const path = decodeURIComponent((req.url ?? "/").split("?")[0]!);
    const file = resolve(dir ?? "", "." + path);
    if (!dir || !file.startsWith(dir + sep) || !existsSync(file) || !statSync(file).isFile()) {
      if (dir && path === "/version.json") {
        // No file: the repository's HEAD stands in; "no content" otherwise, so the page logs no failed request.
        const head = headVersion(dir);
        res.statusCode = head ? 200 : 204;
        res.setHeader("content-type", "application/json");
        res.end(head ? JSON.stringify(head) : undefined);
        return;
      }
      res.statusCode = 404;
      res.end("not found");
      return;
    }
    const type = { ".json": "application/json", ".gz": "application/gzip" }[extname(file)] ?? "text/plain; charset=utf-8";
    res.setHeader("content-type", type);
    createReadStream(file).pipe(res);
  };
  const mount = (app: Connect.Server) => {
    app.use("/lawlean-data", serve(dataDir));
    app.use("/lawlean-lean", serve(leanDir));
  };
  return {
    name: "lawlean-local-data",
    configureServer: (s) => mount(s.middlewares),
    configurePreviewServer: (s) => mount(s.middlewares),
  };
}

/** LAWLEAN_TARGET=gui builds the UI that the desktop shell loads. */
const gui = process.env.LAWLEAN_TARGET === "gui";

/**
 * Desktop build only: the three web style sheets that main.ts imports are replaced by the desktop ones
 * (src/gui/styles). The web build is not touched, so its CSS stays byte-identical.
 */
function guiStyles(): Plugin {
  const swap: Record<string, string> = {
    "tokens.css": "src/gui/styles/tokens.css",
    "ui.css": "src/gui/styles/ui.css",
    "console.css": "src/gui/styles/empty.css",
  };
  return {
    name: "lawlean-gui-styles",
    enforce: "pre",
    resolveId(id, importer) {
      const m = /^\.\/styles\/([\w.]+\.css)$/.exec(id);
      if (!gui || !m || !importer || !/[\\/]src[\\/]main\.ts$/.test(importer) || !swap[m[1]!]) return null;
      return resolve(swap[m[1]!]!);
    },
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
      // The desktop build talks to the daemon on the loopback address; the web build never does.
      const daemon = gui ? " http://127.0.0.1:* ws://127.0.0.1:*" : "";
      // Statute text comes from the public corpus forks; the desktop build gets it from the daemon.
      const text = gui ? "" : " https://raw.githubusercontent.com";
      const script = gui ? "" : "; script-src 'self' 'wasm-unsafe-eval'; worker-src 'self'";
      const content = `default-src 'self'${script}; connect-src 'self'${extra}${text}${daemon}; img-src 'self' data:; object-src 'none'; base-uri 'self'`;
      return [{ tag: "meta", attrs: { "http-equiv": "Content-Security-Policy", content }, injectTo: "head-prepend" }];
    },
  };
}

export default defineConfig({
  // Relative by default, so the site works under any path; BASE_PATH overrides.
  base: process.env.BASE_PATH ?? "./",
  define: { __NO_WASM__: JSON.stringify(gui), __CODE_STAMP__: JSON.stringify(codeStamp(dataDir)) },
  build: { outDir: gui ? "dist-gui" : "dist" },
  plugins: [guiStyles(), svelte(), localData(), csp()],
  test: { include: ["test/**/*.test.ts"] },
});
