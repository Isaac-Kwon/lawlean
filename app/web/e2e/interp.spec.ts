// SPDX-License-Identifier: Apache-2.0
import { readFile } from "node:fs/promises";
import { join } from "node:path";
import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

// The interpretation fixture (data/scripts/make-interp-fixtures.py) is served under the data and Lean sites' paths;
// the fixture's alias civil -> L011357 puts the civil code's outputs on the law page of the main fixtures' law.
const root = join(import.meta.dirname, "..", "..", "data", "fixtures", "interp");
const send = (rel: string, tree: "data" | "lean") => readFile(join(root, tree, ...rel.split("/")));

async function serveInterp(page: Page) {
  await page.route("**/lawlean-data/interp/**", async (route) => {
    const rel = new URL(route.request().url()).pathname.replace(/^.*\/lawlean-data\//, "");
    try {
      let body: string | Buffer = await send(rel, "data");
      if (rel === "interp/index.json") {
        const index = JSON.parse(body.toString());
        index.lean_split.url = "../lawlean-lean/";
        body = JSON.stringify(index);
      }
      return await route.fulfill({ body, contentType: "text/plain; charset=utf-8" });
    } catch {
      return route.fulfill({ status: 404, body: "" });
    }
  });
  await page.route("**/lawlean-lean/**", async (route) => {
    const rel = new URL(route.request().url()).pathname.replace(/^.*\/lawlean-lean\//, "");
    try {
      return await route.fulfill({ body: await send(rel, "lean"), contentType: "text/plain; charset=utf-8" });
    } catch {
      return route.fulfill({ status: 404, body: "" });
    }
  });
}

test("the interpretation list shows studies and laws, and a study opens its files", async ({ page }) => {
  await serveInterp(page);
  await page.goto("./#/interp");
  await expect(page.getByTestId("interp-studies").getByRole("link", { name: "modal_label" })).toBeVisible();
  await page.getByTestId("interp-filter").fill("civil");
  await expect(page.getByRole("link", { name: "civil", exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "L000001", exact: true })).toHaveCount(0);
  await page.getByTestId("interp-studies").getByRole("link", { name: "modal_label" }).click();
  await page.getByTestId("interp-entry").locator("summary").click();
  const row = page.getByTestId("interp-entry").getByRole("row", { name: /labels\.jsonl/ });
  await row.getByTestId("interp-view").click();
  await expect(page.getByTestId("interp-file")).toContainText("L000001.A1");
  // the viewed row shows Close (not View); Close hides the file again
  await expect(row.getByTestId("interp-close")).toBeVisible();
  await expect(row.getByTestId("interp-view")).toHaveCount(0);
  await row.getByTestId("interp-close").click();
  await expect(page.getByTestId("interp-file")).toHaveCount(0);
  await expect(row.getByTestId("interp-view")).toBeVisible();
  // the synthesized manifest row closes too
  const man = page.getByTestId("interp-entry").getByRole("row", { name: /manifest\.json/ });
  await man.getByTestId("interp-view").click();
  await expect(man.getByTestId("interp-close")).toBeVisible();
  await man.getByTestId("interp-close").click();
  await expect(man.getByTestId("interp-view")).toBeVisible();
});

test("a law page offers its tracks; Lean files come from the Lean site; batches stay in the repository", async ({ page }) => {
  await serveInterp(page);
  await page.goto("./#/law/L011357");
  await page.getByTestId("interp-details").locator("summary").click();
  await expect(page.getByTestId("interp-notice")).toBeVisible();
  await expect(page.getByTestId("interp-track-free")).toBeVisible();
  await expect(page.getByTestId("interp-track-haiku")).toHaveCount(0);
  await expect(page.getByTestId("interp-key").first()).toHaveText("civil");
  await page.getByTestId("interp-entry").locator("summary").click();
  await page.getByTestId("interp-entry").getByRole("row", { name: /Civil\.lean/ }).getByTestId("interp-view").click();
  await expect(page.getByTestId("interp-file")).toContainText("def civil_a1");

  await page.goto("./#/interp/law/L000001");
  await page.getByTestId("interp-entry").locator("summary").click();
  const batch = page.getByTestId("interp-entry").getByRole("row", { name: /batches\/b1\.jsonl/ });
  await batch.getByTestId("interp-view").click();
  await expect(page.getByTestId("interp-repo-only")).toContainText("repository");
  await expect(page.getByTestId("interp-repo-only").getByRole("link")).toHaveAttribute("href", /github\.com\/.*\/lawlean-data\/tree\/main\/interp\/blobs\/haiku\//);
});

test("a split file opens its parts list, a part opens, and Close hides both", async ({ page }) => {
  await serveInterp(page);
  await page.goto("./#/interp/law/L000001");
  await page.getByTestId("interp-entry").locator("summary").click();
  const row = page.getByTestId("interp-entry").getByRole("row", { name: /answers\.jsonl/ });
  await row.getByTestId("interp-view").click();
  await expect(row.getByTestId("interp-close")).toBeVisible();
  await expect(row.getByTestId("interp-view")).toHaveCount(0);
  await page.locator("ul.parts button").first().click();
  await expect(page.getByTestId("interp-file")).toBeVisible();
  // choosing a part keeps the row in its viewed state
  await expect(row.getByTestId("interp-close")).toBeVisible();
  await row.getByTestId("interp-close").click();
  await expect(page.getByTestId("interp-file")).toHaveCount(0);
  await expect(page.locator("ul.parts")).toHaveCount(0);
  await expect(row.getByTestId("interp-view")).toBeVisible();
});

test("a data set without interpretation outputs says so", async ({ page, problems }) => {
  await page.goto("./#/interp");
  await expect(page.getByTestId("interp-empty")).toBeVisible();
  // The one request for interp/index.json is answered 404; the browser logs that.
  expect(problems).toHaveLength(1);
  problems.length = 0;
});
