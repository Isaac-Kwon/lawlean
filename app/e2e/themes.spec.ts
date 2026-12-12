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
    // The fixtures are no repository: the code commit is named, without a time.
    await expect(page.getByTestId("data-version")).toContainText("Code commit that built the data: 0000000 · time not recorded");
    const [notice, header] = [await page.getByTestId("disclaimer").boundingBox(), await page.locator("#app > header").boundingBox()];
    expect(notice!.y).toBe(0);
    expect(header!.y).toBeGreaterThanOrEqual(notice!.height - 1);
    // The page itself does not grow past the window: the content scrolls below the two bars.
    expect(await page.evaluate(() => document.documentElement.scrollHeight - innerHeight)).toBeLessThanOrEqual(0);
  }
  await page.getByLabel("Language").selectOption("ko");
  await expect(page.getByTestId("disclaimer")).toContainText("분석이 완료된 자료가 아닙니다. 본 자료는 법적 해석을 대신하지 않습니다.");
});

test("the data version comes from version.json at run time", async ({ page }) => {
  const commit = "0123456789abcdef0123456789abcdef01234567";
  await page.route("**/lawlean-data/version.json", (route) => route.fulfill({ json: { commit, time: "2026-12-13T00:16:57+01:00" } }));
  await page.goto("./");
  await expect(page.getByTestId("data-version")).toHaveText(/Data version:\s*0123456 · 2026-12-12 23:16 UTC/);
  await expect(page.getByTestId("data-version").locator("code")).toHaveAttribute("title", commit);
});
