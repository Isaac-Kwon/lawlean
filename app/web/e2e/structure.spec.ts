// SPDX-License-Identifier: Apache-2.0
import { expect, shot, test } from "./fixtures";

test("the ministry matrix is ordered by domain and a click lists the law pairs", async ({ page }) => {
  await page.goto("./#/structure/matrix");
  const svg = page.getByTestId("matrix");
  await expect(svg).toBeVisible();
  await expect(svg).toHaveAttribute("data-groups", "4");
  const cells = svg.locator("rect.cell[data-i]");
  expect(await cells.count()).toBeGreaterThan(3);
  await expect(page.getByTestId("matrix-hint")).toBeVisible();
  // 법무부 cites itself and the 교육부, 국토교통부: pick the heaviest cell and read its pairs
  await cells.first().click();
  const pairs = page.getByTestId("matrix-pairs");
  await expect(pairs).toBeVisible();
  const n = Number(await cells.first().getAttribute("data-pairs"));
  await expect(pairs.locator("tbody tr")).toHaveCount(n);
  await expect(pairs.locator("a").first()).toHaveAttribute("href", /#\/law\//);
  // delegations add cells' counts
  const before = await svg.getAttribute("data-cells");
  await page.getByLabel("Count delegations too").check();
  expect(Number(await svg.getAttribute("data-cells"))).toBeGreaterThanOrEqual(Number(before));
  await expect(page.getByTestId("matrix-legend")).toContainText("≥");
});

test("the delegation flow draws statute, decree and ministerial rule with counts per domain", async ({ page }) => {
  await page.goto("./#/structure/flow");
  const svg = page.getByTestId("sankey");
  await expect(svg).toBeVisible();
  await expect(svg.locator('.band[data-from="statute"][data-to="decree"]')).toHaveCount(1);
  await expect(svg).toHaveAttribute("data-source", "levels");
  await expect(svg.locator('.band[data-to="admrule"]')).toHaveCount(1);
  await expect(svg.locator('.band[data-to="ordinance"]')).toHaveCount(1);
  await expect(svg.locator('rect[data-level="statute"]')).toHaveAttribute("data-value", "3");
  await page.getByTestId("flow-domain").selectOption("land_transport");
  await expect(page.getByTestId("flow-empty")).toBeVisible();
  await page.getByTestId("flow-domain").selectOption("science_ict");
  await expect(svg.locator('.band')).toHaveCount(3);
  await page.getByTestId("flow-domain").selectOption("");
  await page.getByText("Delegations by target level, per domain").click();
  await expect(page.getByTestId("domain-table").locator("tbody tr")).toHaveCount(4);
  await expect(page.getByTestId("flow-table")).toContainText("Statute");
});

test("the body registry lists bodies with the precision note and draws the laws that name one", async ({ page }) => {
  await page.goto("./#/structure/bodies");
  await expect(page.getByTestId("bodies-note")).toContainText("18 of 20 correct");
  const rows = page.getByTestId("bodies-table").locator("tbody tr");
  await expect(rows).toHaveCount(2);                        // the generic name is hidden by default
  await page.getByLabel("Include generic names").check();
  await expect(rows).toHaveCount(3);
  await page.getByLabel("Include generic names").uncheck();
  await page.getByTestId("bodies-query").fill("센터");
  await expect(rows).toHaveCount(1);
  await page.getByTestId("bodies-query").fill("");
  await page.getByRole("button", { name: "시험위원회" }).click();
  const g = page.getByTestId("body-graph");
  await expect(g).toHaveAttribute("data-body", "B00001");
  await expect(g.locator('[data-role="creator"]')).toHaveCount(1);
  await expect(g.locator('[data-role="referrer"]')).toHaveCount(3);
  await g.locator('a:has([data-id="L900012"])').click();
  await expect(page).toHaveURL(/#\/ego\/L900012$/);
});

test("the structure pages are reached from the navigation", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("link", { name: "Structure overview" }).click();
  await expect(page).toHaveURL(/#\/structure\/matrix$/);
  await page.getByTestId("tab-flow").click();
  await expect(page.getByTestId("sankey")).toBeVisible();
  await page.getByTestId("tab-bodies").click();
  await expect(page.getByTestId("bodies-table")).toBeVisible();
});

for (const theme of ["light", "dark", "mono"]) {
  test(`screenshots of the structure pages in the ${theme} theme`, async ({ page }) => {
    await page.setViewportSize({ width: 1280, height: 900 });
    await page.goto("./#/structure/matrix");
    await page.getByLabel("Theme").selectOption(theme);
    await page.getByTestId("matrix").locator("rect.cell").first().click();
    await expect(page.getByTestId("matrix-pairs")).toBeVisible();
    await shot(page, `structure-${theme}-matrix`);
    await page.getByTestId("tab-flow").click();
    await expect(page.getByTestId("sankey")).toBeVisible();
    await shot(page, `structure-${theme}-flow`);
    await page.getByTestId("tab-bodies").click();
    await page.getByRole("button", { name: "시험위원회" }).click();
    await expect(page.getByTestId("body-graph")).toBeVisible();
    await shot(page, `structure-${theme}-bodies`);
  });
}
