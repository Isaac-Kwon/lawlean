// SPDX-License-Identifier: Apache-2.0
import { expect, test } from "./fixtures";

test("every item names its origin and opens its chain", async ({ page }) => {
  await page.goto("./#/u/L011357.A15");
  const badge = page.getByTestId("cites").getByTestId("prov").first();
  await badge.click();
  const dialog = page.getByTestId("lineage");
  await expect(dialog.getByRole("heading", { name: /Reference parser/ })).toBeVisible();
  await dialog.getByRole("button", { name: "Close" }).click();
  await expect(dialog).toBeHidden();

  await page.getByRole("button", { name: "Norms", exact: true }).click();
  const norm = page.getByTestId("norm").first();
  await expect(norm.getByTestId("prov")).toHaveText("Model: example");
  await expect(page.getByTestId("rule-record")).toHaveCount(1);
  await norm.getByTestId("prov").click();
  await expect(dialog).toContainText("example_batch");
  await expect(dialog).toContainText("not recorded");
  await page.keyboard.press("Escape");
  await expect(dialog).toBeHidden();

  await page.locator("aside .tabs").getByRole("button", { name: "Lean" }).click();
  const decl = page.getByTestId("decl").first();
  await expect(decl.getByTestId("prov")).toHaveText(["Code: Rules", "Content: Model: example"]);

  await page.goto("./#/law/L011357");
  await expect(page.getByTestId("law-origins")).toHaveCount(0);
  await page.getByText("How each part was made", { exact: true }).click();
  await expect(page.getByTestId("law-origins")).toContainText("Norms");
});
