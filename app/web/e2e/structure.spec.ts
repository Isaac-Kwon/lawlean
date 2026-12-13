// SPDX-License-Identifier: Apache-2.0
import { expect, sourceFile, test } from "./fixtures";

test("law list, division tree, article with references and delegation", async ({ page }) => {
  await page.goto("./");
  await page.getByRole("searchbox", { name: "Search law titles" }).fill("보호법");
  await page.getByRole("link", { name: "개인정보 보호법", exact: true }).click();

  const tree = page.getByRole("navigation", { name: "Structure" });
  await expect(tree.getByText("제3장 개인정보의 처리")).toBeVisible();
  await tree.getByRole("link", { name: /제15조/ }).click();

  await expect(page.getByRole("heading", { level: 1 })).toHaveText("제15조 (개인정보의 수집ㆍ이용)");
  await expect(page.locator('[data-uid="L011357.A15.P1.I1"]').first()).toContainText("정보주체의 동의를 받은 경우");
  await expect(page.getByTestId("delegations")).toContainText("개인정보 보호법 시행령");
  await expect(page.getByTestId("cited-by")).toContainText("제22조제1항제1호");

  await page.locator("section a.ref", { hasText: "제1항제1호" }).click();
  await expect(page).toHaveURL(/#\/u\/L011357\.A15\.P1\.I1$/);

  await page.getByTestId("cited-by").getByRole("link", { name: "제22조제1항제1호" }).click();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("제22조");
  await page.goBack();
  await expect(page.getByRole("heading", { level: 1 })).toContainText("제15조");
});

test("theme and language are kept across reloads", async ({ page }) => {
  await page.goto("./");
  await page.getByLabel("Theme").selectOption("dark");
  await page.getByLabel("Language").selectOption("ko");
  await page.reload();
  await expect(page.locator("html")).toHaveAttribute("data-theme", "dark");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("법령");
});

test("another version at the source: numbers stay, text is withheld, law.go.kr is linked", async ({ page }) => {
  await page.route("https://raw.githubusercontent.com/**", async (route) => {
    const text = await sourceFile(route.request().url());
    await route.fulfill({ body: text.replace("동의를 받은 경우", "동의를 얻은 경우"), contentType: "text/plain; charset=utf-8" });
  });
  await page.goto("./#/u/L011357.A15");
  await expect(page.getByTestId("text-notice")).toContainText("different version");
  await expect(page.getByTestId("text-notice").getByRole("link", { name: "Open on law.go.kr" }))
    .toHaveAttribute("href", "https://www.law.go.kr/LSW/lsInfoP.do?lsiSeq=289415");
  await expect(page.locator('section [data-uid="L011357.A15.P1.I1"]')).toContainText("text not shown: version differs");
  await expect(page.locator('section [data-uid="L011357.A15.P1"] > p')).toContainText("개인정보를 수집할 수 있으며");
  await expect(page.locator("section")).not.toContainText("얻은 경우");
});
