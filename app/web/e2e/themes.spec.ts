// SPDX-License-Identifier: Apache-2.0
import { expect, test } from "./fixtures";

test("each theme can be chosen, is kept, and leaves the origin dialog usable", async ({ page }) => {
  await page.goto("./#/u/L011357.A15");
  await expect(page.locator("html")).toHaveAttribute("data-theme", "system");
  await expect(page.getByLabel("Theme").locator("option")).toHaveText(["system", "light", "dark", "console", "modern", "mono"]);
  for (const theme of ["console", "modern", "mono"]) {
    await page.getByLabel("Theme").selectOption(theme);
    await page.reload();
    await expect(page.locator("html")).toHaveAttribute("data-theme", theme);
    await page.getByTestId("annotated").locator("[data-word]").first().click();
    await page.getByRole("dialog").getByTestId("prov").first().click();
    await expect(page.getByTestId("lineage")).toBeVisible();
    await page.getByTestId("lineage").getByRole("button", { name: "Close" }).click();
  }
});

test("the notice tops every page, in both languages and on a narrow screen", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 640 });
  for (const hash of ["./", "./#/law/L011357", "./#/u/L011357.A15", "./#/words", "./#/precedents"]) {
    await page.goto(hash);
    await expect(page.getByTestId("disclaimer")).toBeInViewport();
    // The fixtures are no repository: the code commit is shown, without a label or a time.
    await expect(page.getByTestId("data-version")).toHaveText(/^\s*Data:\s*0000000 · time not recorded\s*$/);
    const [notice, header] = [await page.getByTestId("disclaimer").boundingBox(), await page.locator("#app > header").boundingBox()];
    expect(notice!.y).toBe(0);
    expect(header!.y).toBeGreaterThanOrEqual(notice!.height - 1);
    // The page itself does not grow past the window: the content scrolls below the two bars.
    expect(await page.evaluate(() => document.documentElement.scrollHeight - innerHeight)).toBeLessThanOrEqual(0);
  }
  await page.getByLabel("Language").selectOption("ko");
  await expect(page.getByTestId("disclaimer")).toContainText("분석이 완료된 자료가 아닙니다. 부정확한 부분이 다수 있습니다. 본 자료는 법적 해석을 대신하지 않습니다.");
  await expect(page.getByTestId("disclaimer")).toBeInViewport({ ratio: 1 });
  expect(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth)).toBeLessThanOrEqual(0);
});

test("the data version comes from version.json at run time", async ({ page }) => {
  const commit = "0123456789abcdef0123456789abcdef01234567";
  await page.route("**/lawlean-data/version.json", (route) => route.fulfill({ json: { commit, time: "2026-12-13T00:16:57+01:00" } }));
  await page.goto("./");
  await expect(page.getByTestId("data-version")).toHaveText(/Data:\s*0123456 · 2026-12-12 23:16 UTC/);
  await expect(page.getByTestId("data-version").locator("code")).toHaveAttribute("title", commit);
});

test("the header links the project site and the source, in every theme, language and width", async ({ page }) => {
  await page.setViewportSize({ width: 360, height: 640 });
  await page.goto("./");
  const site = page.locator('#app > header a[href="https://lawlean.isaack.dev"]');
  const code = page.locator('#app > header a[href="https://github.com/Isaac-Kwon/lawlean"]');
  for (const theme of ["system", "console", "modern", "mono"]) {
    await page.getByLabel("Theme").selectOption(theme);
    for (const link of [site, code]) {
      await expect(link).toBeInViewport({ ratio: 1 });
      await expect(link).toHaveAttribute("target", "_blank");
      await expect(link).toHaveAttribute("rel", "noopener noreferrer");
    }
  }
  await expect(site).toHaveAccessibleName("Project site");
  await expect(code).toHaveAccessibleName("Source code on GitHub");
  await page.getByLabel("Language").selectOption("ko");
  await expect(site).toHaveAccessibleName("프로젝트 사이트");
  await expect(code).toHaveAccessibleName("GitHub 소스 코드");
});
