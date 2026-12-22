// SPDX-License-Identifier: Apache-2.0
import { expect, shot, test } from "./fixtures";

test("the reading view shows court status and clause-level flags, and says 'not recorded' when absent", async ({ page }) => {
  await page.setViewportSize({ width: 1360, height: 820 });
  await page.goto("./#/read/L011357.A15");
  const row = page.getByTestId("court-row").first();
  await expect(row).toContainText("2020헌가1");
  await expect(row).toContainText("2023-12-31");
  const flag = page.locator('[data-uid="L011357.A15.P2"] [data-testid="flag-row"]');
  await expect(flag).toContainText("2024-01-01");
  await expect(flag).toContainText("clause-level");
  await shot(page, "rv5-read-en");
  await page.getByLabel("Language").selectOption("ko");
  await expect(flag).toContainText("항·호 단위");
  await shot(page, "rv5-read-ko");
  await page.goto("./#/read/L011357.A2");
  await expect(page.getByTestId("court-none")).toContainText(/not recorded|기록 없음/);
});
