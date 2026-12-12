import { startMock } from "../scripts/mock-daemon.mjs";
import { expect, test } from "./fixtures";

test("closure with phrase filters and the other table analyses on the web", async ({ page }) => {
  await page.goto("./#/analysis");
  await page.getByRole("button", { name: "Show" }).click();
  const table = page.getByTestId("analysis");
  await page.getByLabel("Start article").fill("L011357.A22");
  await page.getByRole("button", { name: "Show" }).click();
  await expect(table.getByRole("link", { name: "제15조" })).toBeVisible({ timeout: 60000 });

  for (const name of ["Most cited laws", "Delegations without a target", "Terms defined in several laws", "Not yet in force"]) {
    await page.getByRole("button", { name, exact: true }).click();
    await page.getByRole("button", { name: "Show" }).click();
    await expect(page.getByRole("button", { name: "Show" })).toBeEnabled();
    await expect(page.getByRole("alert")).toHaveCount(0);
  }
  await page.getByRole("button", { name: "Open texture", exact: true }).click();
  await expect(page.getByText("Phrase filters need the statute text")).toBeVisible();
  await page.getByRole("button", { name: "Run outputs" }).click();
  await expect(page.getByText("desktop app reads them")).toBeVisible();
});

test("run outputs from the daemon, including conflict candidates", async ({ page }) => {
  const mock = await startMock({ origins: ["http://127.0.0.1:4320"] });
  await page.addInitScript((port) => ((window as { lawleanDaemon?: object }).lawleanDaemon = { port }), mock.port);
  await page.goto("http://127.0.0.1:4320/#/analysis/run");
  await page.getByLabel("Run", { exact: true }).selectOption({ index: 1 });
  await page.getByRole("button", { name: "conflicts/conflicts.json" }).click();
  const table = page.getByTestId("run-table");
  await expect(table).toContainText("needs_interpretation");
  await expect(table.getByRole("link", { name: "제17조" })).toBeVisible();
  await page.getByRole("searchbox", { name: "Filter rows" }).fill("zzz");
  await expect(page.getByText("No results")).toBeVisible();
  await mock.close();
});
