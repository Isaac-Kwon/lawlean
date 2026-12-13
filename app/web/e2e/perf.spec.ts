// SPDX-License-Identifier: Apache-2.0
// Frame time of pan and zoom on the full law map. Needs the real data set, so it runs only when asked:
//   LAWLEAN_MAP_PERF=1 LAWLEAN_DATA_DIR=<lawlean-data checkout> npx playwright test perf.spec.ts
import { expect, shot, test } from "./fixtures";

test.skip(!process.env.LAWLEAN_MAP_PERF, "needs the full data set: set LAWLEAN_MAP_PERF=1 and LAWLEAN_DATA_DIR");

test("pan and zoom of the full map keep the frame time", async ({ page }) => {
  test.setTimeout(180_000);
  await page.route("**/lawlean-lean/version.json", (route) => route.fulfill({ status: 204 }));
  page.on("response", (r) => r.status() === 404 && console.log("PERF 404 " + r.url()));
  await page.setViewportSize({ width: 1440, height: 860 });
  await page.goto("./#/map");
  const viewport = page.getByTestId("map-viewport");
  await expect(page.getByTestId("map-count")).toContainText(/\d{4} laws/, { timeout: 90_000 });
  await expect(viewport).toHaveAttribute("data-draws", /[1-9]/);
  await shot(page, "map-full-data-light");
  const info = await page.evaluate(() => ({ cells: document.querySelectorAll(".cell").length, folds: document.querySelectorAll('[data-type="fold"]').length }));
  await page.evaluate(() => {
    const w = window as unknown as { __f: { t: number[]; long: number[]; on: boolean } };
    w.__f = { t: [], long: [], on: false };
    let last = performance.now();
    const loop = (now: number) => {
      if (w.__f.on) w.__f.t.push(now - last);
      last = now;
      requestAnimationFrame(loop);
    };
    requestAnimationFrame(loop);
    new PerformanceObserver((list) => { for (const e of list.getEntries()) w.__f.long.push(e.duration); }).observe({ entryTypes: ["longtask"] });
  });
  const box = (await viewport.boundingBox())!;
  const cx = box.x + box.width / 2, cy = box.y + box.height / 2;
  const redraws = async () => Number(await viewport.getAttribute("data-draws"));
  const gesture = async (name: string, run: () => Promise<void>) => {
    await page.evaluate(() => { const w = window as unknown as { __f: { t: number[]; on: boolean } }; w.__f.t = []; w.__f.on = true; });
    await run();
    const t = await page.evaluate(() => { const w = window as unknown as { __f: { t: number[]; on: boolean } }; w.__f.on = false; return w.__f.t; });
    const sorted = [...t].sort((a, b) => a - b);
    const q = (p: number) => sorted[Math.min(sorted.length - 1, Math.floor(p * sorted.length))]!;
    console.log(`PERF ${name}: frames ${t.length}, median ${q(0.5).toFixed(1)} ms, p95 ${q(0.95).toFixed(1)} ms, max ${sorted.at(-1)!.toFixed(1)} ms`);
    return { p95: q(0.95), median: q(0.5) };
  };
  const before = await redraws();
  const zoom = await gesture("zoom (wheel)", async () => {
    await page.mouse.move(cx, cy);
    for (let i = 0; i < 25; i++) await page.mouse.wheel(0, -120);
    for (let i = 0; i < 25; i++) await page.mouse.wheel(0, 120);
  });
  const pan = await gesture("pan (drag)", async () => {
    await page.mouse.move(cx, cy);
    await page.mouse.down();
    for (let i = 0; i < 60; i++) await page.mouse.move(cx + Math.sin(i / 6) * 220, cy + Math.cos(i / 6) * 120 - 120 + i);
    await page.mouse.up();
  });
  await expect.poll(redraws, { timeout: 15_000 }).toBeGreaterThan(before);
  const long = await page.evaluate(() => (window as unknown as { __f: { long: number[] } }).__f.long);
  console.log(`PERF full map: ${info.cells} boxes, ${info.folds} folds, edges drawn ${await viewport.getAttribute("data-edges")} in ${await viewport.getAttribute("data-draw-ms")} ms; long tasks (ms): ${long.map((x) => x.toFixed(0)).join(", ") || "none"}`);
  expect(zoom.median).toBeLessThan(34);
  expect(pan.median).toBeLessThan(34);
});
