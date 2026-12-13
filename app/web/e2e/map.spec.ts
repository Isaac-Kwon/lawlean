// SPDX-License-Identifier: Apache-2.0
import { readFileSync } from "node:fs";
import { join } from "node:path";
import type { Page } from "@playwright/test";
import { expect, shot, sourceDir, test } from "./fixtures";

const doc = JSON.parse(readFileSync(join(sourceDir, "..", "export", "analyses", "map", "lawmap.light.json"), "utf8")) as {
  nodes: { uid: string; title: string; domain: string; group: string }[];
  edges: [string, string, string, number][];
};
const incident = (uid: string) => doc.edges.filter((e) => e[0] === uid || e[1] === uid).length;
const crossing = (domain: string, group: string) => {
  const inside = new Set(doc.nodes.filter((n) => n.domain === domain && n.group === group).map((n) => n.uid));
  return doc.edges.filter((e) => inside.has(e[0]) !== inside.has(e[1])).length;
};

const edges = (page: Page) => page.getByTestId("map-viewport").getAttribute("data-edges").then(Number);
async function open(page: Page) {
  await page.goto("./#/map");
  await expect(page.getByTestId("map-viewport")).toHaveAttribute("data-draws", /[1-9]/);
  await expect(page.locator('[data-cell="L011357"]')).toBeVisible();
}

test("every arc is shown at first and the map says how many laws and arcs", async ({ page }) => {
  await open(page);
  await expect(page.getByTestId("map-count")).toContainText("17 laws");
  const all = await edges(page);
  expect(all).toBeGreaterThan(20);
  expect(all).toBeLessThanOrEqual(doc.edges.length);
  await page.getByLabel("Arcs").uncheck();
  await expect(page.getByTestId("map-viewport")).toHaveAttribute("data-draws", /[2-9]/);
  await expect(page.getByTestId("map-legend")).toContainText("Delegation to a subordinate law");
});

test("select a law: only its arcs stay; a second click opens it", async ({ page }) => {
  await open(page);
  const all = await edges(page);
  await page.locator('[data-cell="L900010"]').click();
  await expect(page.getByTestId("map-selection")).toContainText("시험 법령 03");
  const own = await edges(page);
  expect(own).toBe(incident("L900010"));
  expect(own).toBeLessThan(all);
  await expect(page.locator('[data-cell="L900010"]')).toHaveClass(/selected/);
  await expect(page.locator(".cell.near").first()).toBeVisible();
  await page.locator('[data-cell="L011357"]').click();
  expect(await edges(page)).toBe(incident("L011357"));
  await page.locator('[data-cell="L011357"]').click();
  await expect(page).toHaveURL(/#\/law\/L011357$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText("개인정보 보호법");
  // back on the map the selection is as it was left
  await page.goBack();
  await expect(page.getByTestId("map-selection")).toContainText("개인정보 보호법");
});

test("select a cluster: the arcs into and out of a group stay", async ({ page }) => {
  await open(page);
  await page.locator('[data-cell="g:justice/법무부"]').click({ position: { x: 14, y: 6 } });
  await expect(page.getByTestId("map-selection")).toContainText("법무부");
  expect(await edges(page)).toBe(crossing("justice", "법무부"));
  await expect(page.getByTestId("map-selection")).toContainText("arcs into and out of this cluster");
  await page.getByRole("button", { name: "Clear selection" }).click();
  expect(await edges(page)).toBeGreaterThan(crossing("justice", "법무부"));
});

test("expand a fold: its laws get boxes and the view zooms to them", async ({ page }) => {
  await open(page);
  const folds = page.locator('[data-type="fold"]');
  const before = await folds.count();
  expect(before).toBeGreaterThan(0);
  const laws = await page.locator('[data-type="law"]').count();
  const first = folds.first();
  const n = Number(await first.getAttribute("data-count"));
  expect(n).toBeGreaterThan(1);
  await first.click();
  await expect(folds).toHaveCount(before - 1);
  await expect(page.locator('[data-type="law"]')).toHaveCount(laws + n);
  await expect(page.getByTestId("map-viewport")).toHaveAttribute("data-zoom", /^([2-9]|[1-9]\d)\./);
  await page.getByRole("button", { name: "Fold all" }).click();
  await expect(folds).toHaveCount(before);
});

test("hovering an arc names both laws, and a box names its law", async ({ page }) => {
  await open(page);
  await page.locator('[data-cell="L011357"]').click();
  const box = async (uid: string) => (await page.locator(`[data-cell="${uid}"]`).boundingBox())!;
  const [a, b] = [await box("L011357"), await box("L900020")];
  const p1 = { x: a.x + a.width / 2, y: a.y + a.height / 2 }, p2 = { x: b.x + b.width / 2, y: b.y + b.height / 2 };
  const c = { x: (p1.x + p2.x) / 2 - (p2.y - p1.y) * 0.18, y: (p1.y + p2.y) / 2 + (p2.x - p1.x) * 0.18 };
  const mid = { x: 0.25 * p1.x + 0.5 * c.x + 0.25 * p2.x, y: 0.25 * p1.y + 0.5 * c.y + 0.25 * p2.y };
  await page.mouse.move(mid.x, mid.y);
  await expect(page.getByTestId("map-tip")).toContainText("개인정보 보호법 → 시험 법령 07");
  await page.mouse.move(p2.x + 1, p2.y - b.height / 2 + 3);
  await page.locator('[data-cell="L900010"]').hover({ position: { x: 3, y: 3 } });
  await expect(page.getByTestId("map-tip")).toContainText("시험 법령 03 · 법률");
});

test("search finds a folded law, opens its fold and selects it", async ({ page }) => {
  await open(page);
  await page.getByRole("searchbox", { name: "Search laws on the map" }).fill("시험 법령 02");
  await page.getByRole("option", { name: /시험 법령 02/ }).click();
  await expect(page.getByTestId("map-selection")).toContainText("시험 법령 02");
  await expect(page.locator('[data-cell="L900003"]')).toHaveClass(/selected/);
  expect(await edges(page)).toBe(incident("L900003"));
});

test("filters and the emphasis of review candidates", async ({ page }) => {
  await open(page);
  await page.getByText("Filters").click();
  await page.getByLabel("Review candidates from").selectOption({ label: "defect candidates by code (17_check)" });
  await expect(page.getByTestId("map-count")).toContainText("6 laws");
  await page.getByLabel("Review candidates from").selectOption({ label: "All laws" });
  await page.getByRole("checkbox", { name: /^대통령령/ }).uncheck();
  await expect(page.getByTestId("map-count")).toContainText("13 laws");
  await page.getByRole("checkbox", { name: /^대통령령/ }).check();
  await page.getByLabel("Emphasise review candidates").check();
  await expect(page.locator(".cell.find").first()).toBeVisible();
  await expect(page.locator('[data-cell="L011357"] .lab')).toContainText("· 3");
});

test("the table shows the same laws and arcs", async ({ page }) => {
  await open(page);
  await page.locator('[data-cell="L900010"]').click();
  await page.getByRole("button", { name: "Table", exact: true }).click();
  const table = page.getByTestId("map-table");
  await expect(table.locator("tbody tr").first()).toBeVisible();
  await expect(table.getByRole("link", { name: "시험 법령 03", exact: true }).first()).toBeVisible();
  await expect(table.locator("tbody tr")).toHaveCount(17 + incident("L900010"));
  await table.getByRole("button", { name: "Show on map" }).first().click();
  await expect(page.getByTestId("map-viewport")).toBeVisible();
});

test("the map keeps text in Korean and the wording of findings", async ({ page }) => {
  await page.goto("./#/map");
  await page.getByLabel("Language").selectOption("ko");
  await expect(page.getByRole("heading", { level: 1, name: "법령 지도" })).toBeVisible();
  await page.getByLabel("검토 후보 강조").check();
  await expect(page.getByTestId("map-legend")).toContainText("검토 후보");
  await expect(page.locator("main")).not.toContainText(/오류/);
});

for (const theme of ["light", "dark", "mono"]) {
  test(`screenshots of the map in the ${theme} theme`, async ({ page }) => {
    await page.setViewportSize({ width: 1360, height: 820 });
    await page.goto("./#/map");
    await page.getByLabel("Theme").selectOption(theme);
    await expect(page.getByTestId("map-viewport")).toHaveAttribute("data-draws", /[1-9]/);
    await expect(page.locator('[data-cell="L011357"]')).toBeVisible();
    await shot(page, `map-${theme}-all`);
    await page.getByLabel("Emphasise review candidates").check();
    await page.locator('[data-cell="L900010"]').click();
    await expect(page.getByTestId("map-selection")).toBeVisible();
    await page.mouse.move(5, 5);
    await shot(page, `map-${theme}-law`);
    await page.getByRole("button", { name: "Clear selection" }).click();
    await page.locator('[data-cell="g:justice/법무부"]').click({ position: { x: 14, y: 6 } });
    await expect(page.getByTestId("map-selection")).toContainText("법무부");
    await shot(page, `map-${theme}-cluster`);
  });
}
