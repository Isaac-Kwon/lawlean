// SPDX-License-Identifier: Apache-2.0
import { expect, test } from "./fixtures";

test("roles and Lean counterparts on the words, by keyboard, with a jump to the Lean line", async ({ page }) => {
  await page.goto("./#/u/L011357.A15");
  const text = page.getByTestId("annotated");
  await expect(text.locator("[data-word]").first()).toBeVisible();
  await page.getByRole("button", { name: "Labels on words" }).click();
  await expect(text.locator(".role").first()).toBeVisible();

  const first = text.locator('[data-word][tabindex="0"]');
  await first.focus();
  await expect(page.getByRole("dialog")).toContainText("Sentence role");
  await page.keyboard.press("ArrowRight");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);

  await text.locator("button.norm").first().click();
  await expect(page.locator("mark[data-focus]")).toContainText("def");

  await page.getByRole("button", { name: "Plain" }).click();
  await expect(text).toHaveCount(0);
});
