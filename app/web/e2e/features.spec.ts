import { startMock } from "../scripts/mock-daemon.mjs";
import { expect, test } from "./fixtures";

const GUI = "http://127.0.0.1:4320";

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

test("published notes, review candidates and progress, on the web and in the desktop app", async ({ page, problems }) => {
  const mock = await startMock({ origins: [GUI] });
  for (const base of ["./", `${GUI}/`]) {
    if (base !== "./") await page.addInitScript((port) => ((window as { lawleanDaemon?: object }).lawleanDaemon = { port }), mock.port);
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
  await mock.close();
  // The desktop law page also asks the local runs for files they do not have.
  expect(problems.filter((p) => !/status of (404|416)/.test(p))).toEqual([]);
  problems.length = 0;
});

test("desktop: conflicts, notes, run output directories and stored job logs", async ({ page, problems }) => {
  const mock = await startMock({ origins: [GUI], step: 20 });
  await page.addInitScript((port) => ((window as { lawleanDaemon?: object }).lawleanDaemon = { port }), mock.port);

  await page.goto(`${GUI}/#/analysis/conflicts`);
  await page.getByTestId("conflicts").getByRole("link", { name: "C0001" }).click();
  await expect(page.getByTestId("conflict")).toContainText("needs_interpretation");
  await expect(page.getByTestId("side-a")).toContainText("제2조");
  await expect(page.getByTestId("side-b")).toContainText("제17조");

  await page.goto(`${GUI}/#/u/L011357.A15`);
  await page.getByRole("button", { name: "Notes", exact: true }).click();
  await expect(page.getByTestId("note")).toContainText("Periods");
  await expect(page.getByTestId("note")).toContainText("14일");

  await page.goto(`${GUI}/#/analysis/run`);
  await page.getByLabel("Run", { exact: true }).selectOption({ index: 1 });
  await page.getByLabel("Other file").fill("analysis/hub_laws.csv");
  await page.getByRole("button", { name: "Show" }).click();
  await expect(page.getByTestId("run-table")).toContainText("개인정보 보호법");

  await page.goto(`${GUI}/#/jobs`);
  await page.getByLabel("Stage").selectOption("01_enumerate");
  await page.getByRole("button", { name: "Submit" }).click();
  const jobs = page.getByTestId("jobs");
  await expect(jobs.getByRole("row", { name: /01_enumerate/ }).first()).toContainText("succeeded");
  // A reload loses the event lines, so the log comes from the run's log file.
  await page.reload();
  await jobs.getByRole("button", { name: "Log" }).first().click();
  await expect(page.getByTestId("log")).toContainText("enumerate: 2 laws");
  await mock.close();

  // The browser logs a missing file (404) and an empty one asked by range (416); anything else still fails the test.
  expect(problems.filter((p) => !/status of (404|416)/.test(p))).toEqual([]);
  problems.length = 0;
});
