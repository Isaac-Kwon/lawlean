// SPDX-License-Identifier: Apache-2.0
import { expect, test } from "./fixtures";

test("counts articles, loading the engine first; phrase filters need the text", async ({ page }) => {
  await page.goto("./#/stats");
  await expect(page.getByLabel("Contains phrases (comma separated)")).toBeDisabled();
  await page.getByRole("button", { name: "Count" }).click();
  const totals = page.getByTestId("totals");
  await expect(totals).toContainText("articles", { timeout: 60000 });
  await expect(totals).toContainText("4 articles · 2 laws");
  await expect(page.getByTestId("matches")).toContainText("제15조");

  await page.getByRole("checkbox", { name: "permission" }).check();
  await page.getByRole("button", { name: "Count" }).click();
  await expect(totals).toContainText("1 articles · 1 laws");
  await expect(page.getByTestId("by-norm")).toContainText("obligation");
});

test("the sentence view splits clauses, marks particle roles and follows words into norm fields", async ({ page }) => {
  await page.goto("./#/u/L011357.A15");
  await page.getByRole("button", { name: "Sentence" }).click();
  const first = page.getByTestId("clause").first();
  await expect(first).toContainText("개인정보처리자 + 는 → subject", { timeout: 60000 });
  await expect(first).toContainText("verb: 수집");
  await expect(first.getByRole("row", { name: /개인정보처리자.*subject/ })).toBeVisible();
});
