// SPDX-License-Identifier: Apache-2.0
import { expect, shot, test } from "./fixtures";

const pick = (page: import("@playwright/test").Page, id: string) => page.getByTestId("metric-select").selectOption(id);

test("the law map is coloured by a metric, three metrics in turn, and the legend follows", async ({ page }) => {
  await page.goto("./#/map");
  await expect(page.locator('[data-cell="L011357"]')).toBeVisible();
  await expect(page.getByTestId("metric-legend")).toHaveCount(0);
  const classes = async (uid: string) => (await page.locator(`[data-cell="${uid}"]`).getAttribute("class")) ?? "";

  await pick(page, "burden_weighted");
  const legend = page.getByTestId("metric-legend");
  await expect(legend).toHaveAttribute("data-metric", "burden_weighted");
  await expect(legend.locator("li[data-bin]").first()).toBeVisible();
  expect(await classes("L011357")).toMatch(/mseq-\d/);
  await expect(legend).toContainText("Reading burden (weighted)");

  await pick(page, "max_sentence_len_mean");
  await expect(legend).toHaveAttribute("data-metric", "max_sentence_len_mean");
  await expect(legend).toContainText("Longest sentence of an article (mean)");
  // the highest value is in the top bin and heads the ranked list
  const first = page.getByTestId("metric-rank").locator("li button").first();
  const top = await first.innerText();
  await first.click();
  await expect(page.getByTestId("map-selection")).toContainText(top);

  await pick(page, "style_total");
  await expect(legend).toHaveAttribute("data-metric", "style_total");
  const rankBefore = await page.getByTestId("metric-rank").innerText();
  await pick(page, "max_sentence_len_mean");
  expect(await page.getByTestId("metric-rank").innerText()).not.toBe(rankBefore);

  // diverging scale: the classes change, the legend names the median
  await page.getByRole("button", { name: "Diverging" }).click();
  await expect(legend).toHaveAttribute("data-scale", "div");
  await expect(legend).toContainText("the median is");
  expect(await classes("L011357")).toMatch(/mdiv-\d/);

  // the hover card carries the value
  await page.getByRole("button", { name: "Fit" }).click();
  const box = (await page.locator('[data-cell="L011357"]').boundingBox())!;
  await page.mouse.move(box.x + 3, box.y + 3);
  await expect(page.getByTestId("map-tip")).toContainText("Longest sentence of an article (mean):");

  await pick(page, "");
  await expect(legend).toHaveCount(0);
});

test("a +N fold cell takes the median bin of its laws and the hover card counts those without a value", async ({ page }) => {
  await page.goto("./#/map");
  const fold = page.locator('[data-type="fold"]').first();
  await expect(fold).toBeVisible();
  await pick(page, "max_sentence_len_mean");
  await expect(fold).toHaveClass(/m(seq|div)-\d/);
  await page.getByRole("button", { name: "Diverging" }).click();
  await expect(fold).toHaveClass(/mdiv-\d/);
  const box = (await fold.boundingBox())!;
  await page.mouse.move(box.x + 2, box.y + 2);
  const tip = page.getByTestId("map-tip");
  await expect(tip).toContainText("without value");
  await expect(tip).toContainText("median bin");
});

for (const theme of ["light", "dark", "mono"]) {
  test(`screenshots of the metric colouring in the ${theme} theme`, async ({ page }) => {
    await page.setViewportSize({ width: 1360, height: 820 });
    await page.goto("./#/map");
    await page.getByLabel("Theme").selectOption(theme);
    await expect(page.locator('[data-cell="L011357"]')).toBeVisible();
    await pick(page, "max_sentence_len_mean");
    await expect(page.getByTestId("metric-legend")).toBeVisible();
    await shot(page, `metric-${theme}-sequential`);
    await page.getByRole("button", { name: "Diverging" }).click();
    await shot(page, `metric-${theme}-diverging`);
  });
}
