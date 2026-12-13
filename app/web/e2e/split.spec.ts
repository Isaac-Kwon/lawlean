// SPDX-License-Identifier: Apache-2.0
// A split data set: export.json of the data names the Lean site, which holds laws/*/lean/ and its own version.json.
import type { Page } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { expect, test } from "./fixtures";

const tree = join(import.meta.dirname, "..", "..", "data", "fixtures", "export");
const commit = "89abcdef".repeat(5);

/** The fixtures split on the way to the browser; `lean: false` is a Lean site that is not there. */
async function split(page: Page, { lean }: { lean: boolean }) {
  await page.route("**/lawlean-data/**", async (route) => {
    const path = new URL(route.request().url()).pathname.split("/lawlean-data/")[1]!;
    if (path.includes("/lean/")) return route.fulfill({ status: 404 });
    if (path !== "export.json") return route.continue();
    const exp = JSON.parse(await readFile(join(tree, path), "utf8"));
    return route.fulfill({ json: { ...exp, lean: { url: "../lawlean-lean/" } } });
  });
  await page.route("**/lawlean-lean/**", async (route) => {
    const path = decodeURIComponent(new URL(route.request().url()).pathname.split("/lawlean-lean/")[1]!);
    if (!lean) return route.fulfill({ status: 404 });
    if (path === "version.json") return route.fulfill({ json: { commit, time: "2026-12-13T10:00:00Z" } });
    if (path === "export.json") return route.fulfill({ json: { schema: "lawlean.lean/v1" } });
    return route.fulfill({ body: await readFile(join(tree, path)), contentType: "text/plain; charset=utf-8" });
  });
}

test("Lean is read from the Lean site, which has its own version", async ({ page }) => {
  await page.setViewportSize({ width: 320, height: 700 });
  await split(page, { lean: true });
  await page.goto("./#/u/L011357.A15");
  await page.getByRole("button", { name: "Lean", exact: true }).click();
  await expect(page.getByTestId("decl").first()).toBeVisible();
  await expect(page.getByTestId("lean-version")).toHaveText(/Lean:\s*89abcde · 2026-12-13 10:00 UTC/);
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(320);
});

test("a missing Lean site says so and leaves the rest", async ({ page, problems }) => {
  await split(page, { lean: false });
  await page.goto("./#/u/L011357.A15");
  await expect(page.getByTestId("annotated")).toContainText("개인정보처리자");
  await page.getByRole("button", { name: "Lean", exact: true }).click();
  await expect(page.getByRole("alert")).toContainText("The Lean files are not available");
  await expect(page.getByTestId("lean-version")).toContainText("not recorded");
  // The browser logs the failed fetches themselves.
  problems.splice(0, problems.length, ...problems.filter((p) => !p.includes("404")));
});
