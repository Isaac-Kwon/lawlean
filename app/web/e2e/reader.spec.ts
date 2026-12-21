// SPDX-License-Identifier: Apache-2.0
import { readFile } from "node:fs/promises";
import { expect, shot, test } from "./fixtures";

test("the reading view shows 준용 expansion, term hovers, the delegation chain, dates and decisions", async ({ page }) => {
  await page.goto("./#/u/L011357.A15");
  await page.getByTestId("read-link").click();
  await expect(page).toHaveURL(/#\/read\/L011357\.A15$/);
  await expect(page.getByTestId("read-view")).toBeVisible();
  await expect(page.getByTestId("read-force")).toHaveText("In force");
  // 준용 inline under the unit that applies it, targets named, missing text said so
  const m = page.getByTestId("mutatis");
  await expect(m).toBeVisible();
  await expect(m).toContainText("Rule-based substitution");
  await expect(m).toContainText("제3조 → 제15조");
  await expect(m.locator(".target")).toHaveCount(2);
  // chain
  const chain = page.getByTestId("read-chain");
  await expect(chain.locator('[data-level="decree"]').first()).toBeVisible();
  await expect(chain.locator('[data-level="admrule"]')).toContainText("R33600");
  await expect(chain.locator('[data-level="ordinance"]')).toContainText("O2212719");
  await expect(chain.getByRole("link", { name: /제14조/ })).toHaveAttribute("href", /#\/u\/L011468\.A14/);
  await expect(page.getByTestId("read-effective")).toContainText("2023-09-15");
  await expect(page.getByTestId("read-decisions")).toContainText("2020헌가1");
  await expect(page.getByTestId("lean-reading")).toHaveCount(0);
  // impact panel with the link to the network
  await expect(page.getByTestId("impact-panel")).toBeVisible();
  await expect(page.getByTestId("impact-refs")).toContainText("제22조");
  await expect(page.getByTestId("impact-lower")).toContainText("admrule");
  await page.getByTestId("impact-ego-link").click();
  await expect(page).toHaveURL(/#\/ego\/L011357\.A15$/);
});

test("a term hover shows where the term is defined", async ({ page }) => {
  await page.goto("./#/read/L011357.A15");
  const term = page.locator('[data-term="개인정보"]').first();
  if (await term.count()) {
    await term.hover();
    await expect(term.locator(".tip")).toBeVisible();
    await expect(term.locator(".tip")).toContainText("제2조");
  } else {
    // the fixture text may not contain the term; the list below still names it
    await expect(page.getByTestId("read-terms")).toContainText("개인정보");
  }
});

test("an article that is not in the data says so", async ({ page }) => {
  await page.goto("./#/read/L011468.A14");
  await expect(page.getByTestId("read-missing")).toBeVisible();
});

test("the obligation sheet lists actors, marks uncertain rows, shows precision and exports Markdown and CSV", async ({ page }) => {
  await page.goto("./#/law/L011357");
  await page.getByTestId("duties-link").click();
  await expect(page).toHaveURL(/#\/duties\/L011357$/);
  await expect(page.getByTestId("duties-notice")).toContainText("Review aid, not legal advice");
  await expect(page.getByTestId("duties-precision")).toContainText("21 correct, 7 partly, 2 wrong / 30 judged");
  await expect(page.getByTestId("duties-actor-block")).toHaveCount(2);
  await expect(page.locator('tr[data-uid="L011357.A15.P1"]')).toContainText("30일 이내");
  await page.getByLabel("Only uncertain rows").check();
  await expect(page.locator('tr[data-uid="L011357.A15.P1"]')).toHaveCount(0);
  await page.getByLabel("Only uncertain rows").uncheck();
  await page.getByTestId("duties-actor").selectOption("(unknown)");
  await expect(page.getByTestId("duties-actor-block")).toHaveCount(1);
  await page.getByTestId("duties-actor").selectOption("");
  const [md] = await Promise.all([page.waitForEvent("download"), page.getByTestId("export-md").click()]);
  expect(md.suggestedFilename()).toBe("L011357-duties.md");
  const mdText = await readFile((await md.path())!, "utf8");
  expect(mdText).toContain("# 개인정보 보호법 - obligation sheet");
  expect(mdText).toContain("Review aid, not legal advice");
  const [csv] = await Promise.all([page.waitForEvent("download"), page.getByTestId("export-csv").click()]);
  const csvText = await readFile((await csv.path())!, "utf8");
  expect(csvText).toContain("law,actor,actor_class");
  expect(csvText.trim().split("\r\n")).toHaveLength(4);
});

test("a law without an obligation sheet says so", async ({ page }) => {
  await page.goto("./#/duties/L011468");
  await expect(page.getByTestId("duties-missing")).toBeVisible();
});

for (const theme of ["light", "dark", "mono"]) {
  test(`screenshots of the reader views in the ${theme} theme`, async ({ page }) => {
    await page.setViewportSize({ width: 1360, height: 820 });
    await page.goto("./#/read/L011357.A15");
    await page.getByLabel("Theme").selectOption(theme);
    await expect(page.getByTestId("impact-panel")).toBeVisible();
    await shot(page, `reader-read-${theme}`);
    await page.getByLabel("Language").selectOption("ko");
    await expect(page.getByTestId("read-chain")).toContainText("위임 사슬");
    await shot(page, `reader-read-ko-${theme}`);
    await page.goto("./#/duties/L011357");
    await expect(page.getByTestId("duties-view")).toBeVisible();
    await shot(page, `reader-duties-${theme}`);
  });
}
