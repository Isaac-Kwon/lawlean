// SPDX-License-Identifier: Apache-2.0
import assert from "node:assert/strict";
import { join, resolve } from "node:path";
import { test } from "node:test";
import { csp, isAppUrl, mimeType, resolveRequest } from "../src/routing.js";

const root = resolve("ui");

test("serves files of the build only", () => {
  assert.equal(resolveRequest("app://lawlean/", root), join(root, "index.html"));
  assert.equal(resolveRequest("app://lawlean/assets/a.js?x#y", root), join(root, "assets", "a.js"));
  for (const url of [
    "app://other/index.html", "https://lawlean/index.html", "app://lawlean/a%2fb", "app://lawlean/a%5cb",
    "app://lawlean/a//b", "app://lawlean/c:/x", "app://lawlean/%00", "app://lawlean/%", "app://lawlean/a.",
  ]) assert.equal(resolveRequest(url, root), null, url);
  // Dot segments are folded by the URL parser and cannot leave the root.
  assert.equal(resolveRequest("app://lawlean/%2e%2e/%2e%2e/secret", root), join(root, "secret"));
});

test("types, origin and policy", () => {
  assert.equal(mimeType("a/b.wasm"), "application/wasm");
  assert.ok(isAppUrl("app://lawlean/index.html#/jobs"));
  assert.ok(!isAppUrl("app://lawlean.evil/"));
  assert.match(csp(8765), /connect-src 'self' http:\/\/127\.0\.0\.1:8765 ws:\/\/127\.0\.0\.1:8765;/);
});
