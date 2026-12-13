// SPDX-License-Identifier: Apache-2.0
import { expect, shot, test } from "./fixtures";

test("the network of a law opens from the law page and shows its relations and reading burden", async ({ page }) => {
  await page.goto("./#/law/L011357");
  await page.getByTestId("ego-link").click();
  await expect(page).toHaveURL(/#\/ego\/L011357$/);
  const graph = page.getByTestId("ego-graph");
  await expect(graph).toBeVisible();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("개인정보 보호법");
  // delegation to the decree, citations of other laws and of this one, and the lower rule resting on it
  for (const id of ["L011468", "L900010", "L900020", "L900001"]) await expect(graph.locator(`[data-id="${id}"]`)).toBeVisible();
  await expect(graph.locator('[data-id="L011468"]')).toHaveAttribute("data-rel", "delegates");
  await expect(graph.locator('line[data-rel="basis_of"]')).toHaveCount(1);
  await expect(page.getByTestId("ego-burden")).toContainText("Reading burden of the law");
  await expect(page.getByTestId("ego-burden-circle")).toBeVisible();
  await expect(page.getByTestId("ego-table")).toContainText("시험 법령 03");
  // layout and depth
  await page.getByRole("button", { name: "Depth 2" }).click();
  const n2 = Number(await graph.getAttribute("data-nodes"));
  await page.getByRole("button", { name: "Depth 1" }).click();
  expect(Number(await graph.getAttribute("data-nodes"))).toBeLessThan(n2);
  await page.getByRole("button", { name: "Force" }).click();
  await expect(graph).toHaveAttribute("data-layout", "force");
  await page.getByLabel("Reading burden").uncheck();
  await expect(page.getByTestId("ego-burden-circle")).toHaveCount(0);
  // a neighbour is a link to its own network
  await graph.locator('a:has([data-id="L900010"])').click();
  await expect(page).toHaveURL(/#\/ego\/L900010$/);
});

test("the network of an article, from the article page: 준용, delegations, lower rules and citations", async ({ page }) => {
  await page.goto("./#/u/L011357.A15");
  await page.getByTestId("ego-link").click();
  await expect(page).toHaveURL(/#\/ego\/L011357\.A15$/);
  const graph = page.getByTestId("ego-graph");
  await expect(graph).toBeVisible();
  const rel = (id: string) => graph.locator(`[data-id="${id}"]`);
  await expect(rel("L011468")).toHaveAttribute("data-rel", "delegates");
  await expect(rel("L900010.A3")).toHaveAttribute("data-rel", "mutatis");
  await expect(rel("L011357.A17")).toHaveAttribute("data-rel", "mutatis");
  await expect(rel("R33600")).toHaveAttribute("data-type", "admrule");
  await expect(rel("O2212719")).toHaveAttribute("data-type", "ordinance");
  await expect(rel("L011468.A14")).toHaveAttribute("data-rel", "basis_of");
  await expect(rel("L011357.A22")).toHaveAttribute("data-rel", "cited_by");
  await expect(page.getByTestId("ego-legend")).toContainText("Applied by 준용");
  await expect(page.getByTestId("ego-impact")).toContainText("1: 3, 2: 2");
  await expect(page.getByTestId("ego-table")).toContainText("R33600");
  await page.getByRole("link", { name: "Network of the law" }).click();
  await expect(page).toHaveURL(/#\/ego\/L011357$/);
  await page.goBack();
  await page.getByRole("link", { name: "Open article" }).click();
  await expect(page).toHaveURL(/#\/u\/L011357\.A15$/);
});

test("the network of a law that is not in the data says so", async ({ page }) => {
  await page.goto("./#/ego/L000000");
  await expect(page.getByTestId("ego-missing")).toContainText("L000000");
});

test("the map links to the network of the selected law", async ({ page }) => {
  await page.goto("./#/map");
  await page.locator('[data-cell="L011357"]').click();
  await page.getByTestId("map-ego").click();
  await expect(page).toHaveURL(/#\/ego\/L011357$/);
});

for (const theme of ["light", "dark", "mono"]) {
  test(`screenshots of the network in the ${theme} theme`, async ({ page }) => {
    await page.setViewportSize({ width: 1200, height: 900 });
    await page.goto("./#/ego/L011357.A15");
    await page.getByLabel("Theme").selectOption(theme);
    await expect(page.getByTestId("ego-graph")).toBeVisible();
    await shot(page, `ego-article-${theme}`);
    await page.goto("./#/ego/L011357");
    await page.getByRole("button", { name: "Depth 2" }).click();
    await expect(page.getByTestId("ego-burden-circle")).toBeVisible();
    await shot(page, `ego-law-${theme}`);
  });
}
