// SPDX-License-Identifier: Apache-2.0
import { expect, test } from "./fixtures";

test("search by citation, by title and by id", async ({ page }) => {
  await page.goto("./");
  await page.keyboard.press("/");
  const box = page.getByRole("searchbox", { name: "Search", exact: true });
  await expect(box).toBeFocused();
  await box.fill("개인정보보호법 제15조 제1항");
  await box.press("Enter");
  await page.getByTestId("direct").getByRole("link").click();
  await expect(page).toHaveURL(/#\/u\/L011357\.A15\.P1$/);
  await expect(page.getByRole("heading", { level: 1 })).toContainText("제15조");

  await box.fill("보호법");
  await box.press("Enter");
  await expect(page.locator(".page").getByRole("link", { name: "개인정보 보호법", exact: true })).toBeVisible();
  await expect(page.getByText("Text search needs the statute text")).toBeVisible();

  await box.fill("L011357.A99");
  await box.press("Enter");
  await expect(page.getByTestId("direct")).toHaveCount(0);
});

test("a law shows related documents and its terms; an article its terms and narrowed references", async ({ page }) => {
  await page.goto("./#/law/L011357");
  await expect(page.getByTestId("relations-graph")).toContainText("개인정보 보호법 시행령");
  await expect(page.getByTestId("rel-cites")).toContainText("delegation 1");
  await expect(page.getByTestId("rel-cited-by")).toContainText("ref 1");
  await page.getByText("Defined terms", { exact: true }).click();
  await expect(page.getByTestId("law-terms").getByRole("link").first()).toBeVisible();

  await page.goto("./#/u/L011357.A15.P1.I1");
  await expect(page.getByRole("checkbox", { name: "Whole article" })).not.toBeChecked();
  await page.getByRole("button", { name: "Terms", exact: true }).click();
  await expect(page.getByTestId("terms-used")).toBeVisible();
  await page.getByRole("button", { name: "Notes", exact: true }).click();
  await expect(page.getByTestId("record-deeming")).toContainText("동의를 받은 경우");
});

test("published notes, review candidates and progress, on the web", async ({ page, problems }) => {
  for (const base of ["./"]) {
    await page.goto(`${base}#/law/L011357`);
    await expect(page.getByTestId("progress")).toContainText("2/3");
    await expect(page.getByTestId("progress")).toContainText("Lean declarations: 3");
    await page.getByTestId("record-period").locator("summary").click();
    await expect(page.getByTestId("record-period")).toContainText("period_unit: day");

    await page.goto(`${base}#/analysis/conflicts`);
    await page.getByLabel("Law", { exact: true }).selectOption("L011357");
    const found = page.getByTestId("law-findings");
    await found.getByText("Duties without a sanction").click();
    await expect(found.getByRole("link", { name: "제15조제2항" })).toBeVisible();
    await found.getByText("Conflict candidates").click();
    await found.getByRole("link", { name: "Compare" }).click();
    await expect(page.getByTestId("conflict")).toContainText("needs_interpretation");
    await expect(page.getByTestId("side-a")).toContainText("제22조");
    await expect(page.getByTestId("side-b")).toContainText("제17조");

    await page.goto(`${base}#/law/L011468`);
    await expect(page.getByTestId("progress")).toContainText("No model analysis");
    await expect(page.getByText("The data has no notes or findings here.")).toBeVisible();
  }
});
