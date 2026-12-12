import { expect, test } from "./fixtures";

test("each theme can be chosen, is kept, and leaves the origin dialog usable", async ({ page }) => {
  await page.goto("./#/u/L011357.A15");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "console");
  for (const theme of ["modern", "mono"]) {
    await page.getByLabel("Theme").selectOption(theme);
    await page.reload();
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
    await page.getByTestId("annotated").locator("[data-word]").first().click();
    await page.getByRole("dialog").getByTestId("prov").first().click();
    await expect(page.getByTestId("lineage")).toBeVisible();
    await page.getByTestId("lineage").getByRole("button", { name: "Close" }).click();
  }
});
