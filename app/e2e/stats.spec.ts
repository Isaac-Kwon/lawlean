import { expect, test } from "./fixtures";

test("counts articles with include and exclude filters, loading the engine first", async ({ page }) => {
  await page.goto("./#/stats");
  await page.getByLabel("Contains phrases (comma separated)").fill("동의");
  await page.getByLabel("Excludes phrases").fill("충족해야");
  await page.getByRole("button", { name: "Count" }).click();
  const totals = page.getByTestId("totals");
  await expect(totals).toContainText("articles", { timeout: 60000 });
  await expect(totals).toContainText("2 articles · 1 laws");
  await expect(page.getByTestId("matches")).toContainText("제15조");

  await page.getByRole("checkbox", { name: "permission" }).check();
  await page.getByRole("button", { name: "Count" }).click();
  await expect(totals).toContainText("1 articles · 1 laws");
  await expect(page.getByTestId("by-norm")).toContainText("obligation");
});

test("the sentence view splits clauses, marks particle roles and follows words into norm fields", async ({ page }) => {
  await page.goto("./#/u/L011357.A15");
  await page.getByRole("button", { name: "Sentence" }).click();
  const first = page.getByTestId("clause").first();
  await expect(first).toContainText("개인정보처리자 + 는 → subject", { timeout: 60000 });
  await expect(first).toContainText("verb: 수집하다");
  await expect(first.getByRole("row", { name: /개인정보처리자.*subject/ })).toBeVisible();
});
