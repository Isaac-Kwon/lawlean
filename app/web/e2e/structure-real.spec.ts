// SPDX-License-Identifier: Apache-2.0
// The structure views on the full data set (matrix with every ministry, flow, bodies). Runs only when asked:
//   LAWLEAN_MAP_PERF=1 LAWLEAN_DATA_DIR=<lawlean-data checkout> LAWLEAN_SHOTS=<dir> npx playwright test structure-real.spec.ts
import { expect, shot, test } from "./fixtures";

test.skip(!process.env.LAWLEAN_MAP_PERF, "needs the full data set: set LAWLEAN_MAP_PERF=1 and LAWLEAN_DATA_DIR");

for (const theme of ["light", "dark", "mono"]) {
  test(`structure views on the full data, ${theme}`, async ({ page }) => {
    test.setTimeout(180_000);
    await page.route("**/lawlean-lean/version.json", (route) => route.fulfill({ status: 204 }));
    await page.setViewportSize({ width: 1440, height: 900 });
    await page.goto("./#/structure/flow");
    await page.getByLabel("Theme").selectOption(theme);
    await expect(page.getByTestId("sankey")).toBeVisible({ timeout: 90_000 });
    await shot(page, `structure-full-${theme}-flow`);
    // render time of the matrix: from the click on the tab to the frame after the grid is in the page
    const ms = await page.evaluate(async () => {
      const t0 = performance.now();
      (document.querySelector('[data-testid="tab-matrix"]') as HTMLElement).click();
      while (!document.querySelector('[data-testid="matrix"]')) await new Promise((r) => requestAnimationFrame(r));
      await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
      return performance.now() - t0;
    });
    const svg = page.getByTestId("matrix");
    await expect(svg).toBeVisible();
    const info = await svg.evaluate((el) => ({ groups: el.getAttribute("data-groups"), cells: el.getAttribute("data-cells"), nodes: el.querySelectorAll("*").length,
      cell: (el.querySelector("rect.cell") as SVGRectElement).getBoundingClientRect().width }));
    console.log(`PERF matrix (${theme}): ${ms.toFixed(0)} ms to first frame, ${JSON.stringify(info)}`);
    await shot(page, `structure-full-${theme}-matrix`);
    const first = svg.locator("rect.cell[data-i]").first();
    await first.scrollIntoViewIfNeeded();
    await first.click();
    await expect(page.getByTestId("matrix-pairs")).toBeVisible();
    await shot(page, `structure-full-${theme}-matrix-pairs`);
    await page.getByTestId("tab-bodies").click();
    await expect(page.getByTestId("bodies-table").locator("tbody tr").first()).toBeVisible({ timeout: 30_000 });
    await shot(page, `structure-full-${theme}-bodies`);
  });
}
