// SPDX-License-Identifier: Apache-2.0
// app://lawlean/<path> -> a file of the UI build. Pure, so node --test covers it.
import { extname, join, resolve, sep } from "node:path";

export const SCHEME = "app";
export const HOST = "lawlean";
/** The origin the daemon must allow (daemon-api.md §2). */
export const APP_ORIGIN = `${SCHEME}://${HOST}`;

const TYPES = {
  ".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
  ".json": "application/json", ".svg": "image/svg+xml", ".png": "image/png", ".woff2": "font/woff2",
  ".wasm": "application/wasm",
};
export const mimeType = (path) => TYPES[extname(path).toLowerCase()] ?? "application/octet-stream";

/** The file under `root` for a request URL, or null when the URL is not ours or not a safe path. */
export function resolveRequest(url, root) {
  let parsed;
  try {
    parsed = new URL(url);
  } catch {
    return null;
  }
  if (parsed.protocol !== `${SCHEME}:` || parsed.host !== HOST) return null;
  if (/%2f|%5c/i.test(parsed.pathname)) return null;
  let path;
  try {
    path = decodeURIComponent(parsed.pathname).slice(1) || "index.html";
  } catch {
    return null;
  }
  const bad = (s) => s === "" || s === "." || s === ".." || /[\\:\x00-\x1f]|[. ]$/.test(s);
  if (path.split("/").some(bad)) return null;
  const base = resolve(root);
  const file = join(base, path);
  return file.startsWith(base + sep) ? file : null;
}

export const isAppUrl = (url) => {
  try {
    const u = new URL(url);
    return u.protocol === `${SCHEME}:` && u.host === HOST;
  } catch {
    return false;
  }
};

export const csp = (port) =>
  `default-src 'self'; connect-src 'self' http://127.0.0.1:${port} ws://127.0.0.1:${port}; img-src 'self' data:; ` +
  "object-src 'none'; base-uri 'self'; frame-ancestors 'none'";
