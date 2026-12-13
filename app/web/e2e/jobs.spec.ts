// SPDX-License-Identifier: Apache-2.0
import { expect, test } from "./fixtures";

// The web viewer never has run controls: they appear only with a daemon (the desktop app, lawlean-desktop).
test("run controls are absent on the web build", async ({ page }) => {
  await page.addInitScript(() => delete (window as { lawleanDaemon?: object }).lawleanDaemon);
  await page.goto("./");
  await expect(page.getByRole("link", { name: "Jobs" })).toHaveCount(0);
});
