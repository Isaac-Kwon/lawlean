// SPDX-License-Identifier: Apache-2.0
import type { Page } from "@playwright/test";
import { expect, test } from "./fixtures";

// The browser reports a failed fetch as a console error; that one is the point of these tests.
const expected = (problems: string[]) => {
  const rest = problems.filter((p) => !p.includes("404"));
  problems.splice(0, problems.length, ...rest);
};

/** The web data tree answers 404 until `publish` is called. */
const unpublished = async (page: Page) => {
  let published = false;
  await page.route("**/lawlean-data/**", (route) =>
    published ? route.continue() : route.fulfill({ status: 404, body: "not found" }));
  return { publish: () => void (published = true) };
};

test("web: says there is no data on every data view, in both languages", async ({ page, problems }) => {
  await unpublished(page);
  await page.goto("./");
  const empty = page.getByTestId("no-data");
  await expect(empty).toContainText("The analysis data has not been published yet.");
  await expect(page.getByRole("alert")).toHaveCount(0);
  for (const name of ["Words"]) {
    await page.getByRole("link", { name, exact: true }).click();
    await expect(empty).toBeVisible();
  }
  await page.getByLabel("Language").selectOption("ko");
  await expect(empty).toContainText("아직 데이터가 없습니다");
  expected(problems);
});

// Each way of picking data up is tested alone: a check still unanswered when the data appears would also find it.
test("web: the button shows the data once published", async ({ page, problems }) => {
  const data = await unpublished(page);
  await page.goto("./");
  const empty = page.getByTestId("no-data");
  await expect(empty).toBeVisible();
  data.publish();
  await empty.getByRole("button", { name: "Check again" }).click();
  await expect(empty).toHaveCount(0);
  await expect(page.getByRole("table")).toBeVisible();
  expected(problems);
});

test("web: navigating shows the data once published", async ({ page, problems }) => {
  const data = await unpublished(page);
  await page.goto("./");
  const empty = page.getByTestId("no-data");
  await expect(empty).toBeVisible();
  data.publish();
  await page.getByRole("link", { name: "Words", exact: true }).click();
  await expect(empty).toHaveCount(0);
  await expect(page.getByRole("heading", { name: "Words" })).toBeVisible();
  expected(problems);
});
