// SPDX-License-Identifier: Apache-2.0
import { expect, test } from "./fixtures";

test("norms highlight their source span and lead to Lean", async ({ page }) => {
  await page.goto("./#/u/L011357.A15");
  await page.getByRole("button", { name: "Norms" }).click();
  await expect(page.getByTestId("norm")).toHaveCount(2);

  await page.getByTestId("norm").nth(1).getByRole("button", { name: "N2", exact: true }).click();
  const marked = page.locator(".slot.active");
  await expect(marked.first()).toContainText("동의를");
  expect((await marked.allTextContents()).join("")).toBe("동의를 받을 때에는 다음 각 호의 사항을 정보주체에게 알려야 한다");

  await page.getByTestId("norm").nth(1).getByRole("button", { name: "Lean" }).click();
  const decl = page.getByTestId("decl").nth(1);
  await expect(decl).toHaveClass(/active/);
  await expect(decl.locator("pre")).toContainText("Controller x ∧ Consented y x");
  await expect(decl.locator("pre")).not.toContainText("/--");

  await page.getByRole("button", { name: "human" }).click();
  await expect(decl.locator("pre")).toContainText("/--");
  await page.getByLabel("Show <<term>> names").check();
  await expect(decl.locator("pre")).toContainText("<<개인정보처리자>> x ∧ <<동의>> y x");
  await page.getByLabel("Conversion table").check();
  await expect(page.getByTestId("conversion")).toContainText("Consented");
});

test("an article without analysis says so", async ({ page }) => {
  await page.goto("./#/u/L011468.A17");
  await page.getByRole("button", { name: "Norms" }).click();
  await expect(page.getByText("No analysis for this article.")).toBeVisible();
  await page.getByRole("button", { name: "Lean" }).click();
  await expect(page.getByText("No Lean for this article.")).toBeVisible();
});
