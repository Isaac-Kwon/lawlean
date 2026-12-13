// SPDX-License-Identifier: Apache-2.0
import { expect, shot, test } from "./fixtures";

test("complexity by year is split by in-force status, has a tooltip and a table behind it", async ({ page }) => {
  await page.goto("./#/charts");
  const svg = page.getByTestId("trend-svg");
  await expect(svg).toBeVisible();
  await expect(svg.locator("polyline")).toHaveCount(2);
  await expect(svg.locator('circle[data-force="in_force"]')).toHaveCount(6);
  expect(await svg.locator('circle[data-force="not_yet_in_force"]').count()).toBeGreaterThan(0);
  await expect(page.getByTestId("trend-legend")).toContainText("Not yet in force");
  await svg.locator('rect.hit[data-year="2021"]').hover();
  const tip = page.getByTestId("trend-tip");
  await expect(tip).toContainText("2021");
  await expect(tip).toContainText("In force");
  await expect(tip).toContainText("Not yet in force");
  // another measure changes the points
  const before = await svg.locator('circle[data-force="in_force"]').first().getAttribute("cy");
  await page.getByTestId("trend-metric").selectOption("max_depth_mean");
  expect(await svg.locator('circle[data-force="in_force"]').first().getAttribute("cy")).not.toBe(before);
  // the table behind the chart
  await page.getByTestId("trend-table-toggle").click();
  const rows = page.getByTestId("trend-table").locator("tbody tr");
  await expect(rows).toHaveCount(6);
  await expect(rows.first()).toContainText("2018");
});

test("the style-rule heatmap per ministry has legend, mode, not-yet filter and a table", async ({ page }) => {
  await page.goto("./#/charts");
  const map = page.getByTestId("style-heatmap");
  await expect(map).toBeVisible();
  await expect(map).toHaveAttribute("data-rows", "4");
  await expect(map.locator("g.hc")).toHaveCount(4 * 13);
  expect(await map.locator('g.hc:not([data-bin="0"])').count()).toBeGreaterThan(5);
  await expect(page.getByTestId("style-legend")).toBeVisible();
  const first = map.locator("g.hc").first();
  await expect(first).toHaveAttribute("aria-label", /S01: /);
  const share = await map.locator("g.hc > text").evaluateAll((els) => els.map((e) => e.textContent));
  await page.getByTestId("style-mode").selectOption("per_law");
  expect(await map.locator("g.hc > text").evaluateAll((els) => els.map((e) => e.textContent))).not.toEqual(share);
  await page.getByLabel("Include laws not yet in force").check();
  await page.getByTestId("style-table-toggle").click();
  const table = page.getByTestId("style-table");
  await expect(table.locator("thead th")).toHaveCount(15);
  await expect(table.locator("tbody tr")).toHaveCount(4);
});

test("the penalty scatter is a placeholder that says it waits on review", async ({ page }) => {
  await page.goto("./#/charts");
  await expect(page.getByTestId("penalty-held")).toContainText("waits on review");
  await expect(page.getByTestId("chart-penalty").locator("svg")).toHaveCount(0);
});

test("the charts page is reached from the navigation", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("link", { name: "Charts" }).click();
  await expect(page).toHaveURL(/#\/charts$/);
  await expect(page.getByTestId("charts")).toBeVisible();
});

for (const theme of ["light", "dark", "mono"]) {
  test(`screenshots of the charts in the ${theme} theme`, async ({ page }) => {
    await page.setViewportSize({ width: 1180, height: 1500 });
    await page.goto("./#/charts");
    await page.getByLabel("Theme").selectOption(theme);
    await page.getByTestId("trend-svg").locator('rect.hit[data-year="2021"]').hover();
    await expect(page.getByTestId("trend-tip")).toBeVisible();
    await shot(page, `charts-${theme}`);
  });
}
