// SPDX-License-Identifier: Apache-2.0
import { expect, shot, test } from "./fixtures";

test("the tax chain view shows how a quantity is computed, article links, delegated amounts and the rate table", async ({ page }) => {
  await page.goto("./#/tax/aggregate_computed_tax");
  await expect(page.getByTestId("tax-view")).toBeVisible();
  await expect(page.getByTestId("tax-notice")).toContainText("not tax advice");
  await expect(page.getByTestId("tax-spine")).toContainText("종합소득산출세액");
  await expect(page.getByTestId("tax-ops").locator("a").first()).toHaveAttribute("href", /#\/u\/L\d+\.A\d+/);
  await expect(page.getByTestId("tax-defined").locator("a").first()).toHaveAttribute("href", /#\/u\/L001565\.A55/);
  const table = page.getByTestId("tax-table");
  await expect(table).toBeVisible();
  await expect(table.locator("tbody tr").first()).toContainText("3/50 (6%)");
  await shot(page, "tax-chain-en");
  await page.getByLabel("Language").selectOption("ko");
  await expect(page.getByTestId("tax-notice")).toContainText("세무 자문이 아닙니다");
  await shot(page, "tax-chain-ko");
  await page.locator("select").filter({ hasText: "English" }).selectOption("en");
  // delegated amounts, on a quantity that has them
  await page.goto("./#/tax/necessary_expenses");
  await expect(page.getByTestId("tax-delegated")).toContainText("대통령령");
});

test("the drafter view lists the quantities an article touches and what is computed from them", async ({ page }) => {
  await page.goto("./#/tax");
  await page.getByTestId("tax-drafter-link").click();
  await expect(page.getByTestId("tax-impact")).toBeVisible();
  await page.getByTestId("tax-impact-select").selectOption("L001565.A14");
  await expect(page.getByTestId("tax-impact-direct")).toContainText("종합소득과세표준");
  await expect(page.getByTestId("tax-impact-down").locator("li").first()).toBeVisible();
  await shot(page, "tax-impact-en");
});
