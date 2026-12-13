// SPDX-License-Identifier: Apache-2.0
import { expect, test } from "./fixtures";

test("frequent word, its Lean options and the articles they came from", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("link", { name: "Words" }).click();
  await page.getByRole("link", { name: "동의", exact: true }).click();

  const option = page.getByTestId("option");
  await expect(option).toHaveCount(1);
  await expect(option).toContainText("Lean Consented");
  await expect(option.getByRole("link", { name: "개인정보 보호법 제22조" })).toBeVisible();
  await option.getByRole("button", { name: "Show Lean" }).last().click();
  await expect(option.locator("pre")).toContainText("def A22_P1_N1");
  await option.getByRole("link", { name: "개인정보 보호법 제15조" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("제15조");
});

test("a defined term lists its definition and uses", async ({ page }) => {
  await page.goto("./#/words");
  await page.getByRole("searchbox", { name: "Search a word" }).fill("정보주체");
  await page.getByRole("button", { name: "Search", exact: true }).click();
  const term = page.getByTestId("term");
  await term.getByRole("button", { name: "Used in" }).click();
  await expect(term.locator("blockquote")).toContainText("처리되는 정보에 의하여");
  await expect(term.getByRole("link", { name: "개인정보 보호법 시행령 제17조제1항" })).toBeVisible();
});
