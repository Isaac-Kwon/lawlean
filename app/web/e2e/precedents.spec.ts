// SPDX-License-Identifier: Apache-2.0
import { expect, test } from "./fixtures";

test("lists decisions and shows one with its quotes and Lean", async ({ page }) => {
  await page.goto("./#/");
  await page.getByRole("link", { name: "Decisions" }).click();
  await page.getByRole("link", { name: "대법원 2024도14998" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("대법원 2024도14998");
  await expect(page.locator("blockquote").first()).toContainText("개인정보처리자");
  await expect(page.locator("pre").first()).toContainText("no_authority_no_violation");
  await expect(page.getByRole("link", { name: "Open on law.go.kr" })).toHaveAttribute("href", /precSeq=618195/);
});
