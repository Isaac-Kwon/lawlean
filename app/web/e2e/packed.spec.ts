// SPDX-License-Identifier: Apache-2.0
// A packed data tree (export.json "encoding": "gzip"): the fixtures, gzipped on the way to the browser.
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { gzipSync } from "node:zlib";
import { expect, test } from "./fixtures";

const tree = join(import.meta.dirname, "..", "..", "data", "fixtures", "export");

test("a gzip data tree reads like a plain one, statistics included", async ({ page }) => {
  const asked: string[] = [];
  await page.route("**/lawlean-data/**", async (route) => {
    const path = decodeURIComponent(new URL(route.request().url()).pathname.split("/lawlean-data/")[1]!);
    if (path === "version.json") return route.continue();
    asked.push(path);
    if (path === "export.json") {
      const exp = JSON.parse(await readFile(join(tree, path), "utf8"));
      return route.fulfill({ json: { ...exp, encoding: "gzip" } });
    }
    // A plain name is not there; the fixture's console check fails the test if one is asked for.
    if (!path.endsWith(".gz")) return route.fulfill({ status: 404 });
    try {
      const body = gzipSync(await readFile(join(tree, path.slice(0, -3))));
      return route.fulfill({ body, contentType: "application/gzip" });
    } catch {
      return route.fulfill({ status: 404 });
    }
  });

  await page.goto("./#/u/L011357.A15");
  await expect(page.getByTestId("annotated")).toContainText("개인정보처리자");
  await page.goto("./#/stats");
  await page.getByRole("button", { name: "Count" }).click();
  await expect(page.getByTestId("totals")).toContainText("4 articles · 2 laws", { timeout: 60_000 });
  expect(asked).toContain("laws/L011357/units.jsonl.gz");
  expect(asked).toContain("parquet/tables.json.gz");
  expect(asked.filter((p) => !p.endsWith(".gz"))).toEqual(["export.json"]);
});
