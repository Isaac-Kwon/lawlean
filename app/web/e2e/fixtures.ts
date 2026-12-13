// SPDX-License-Identifier: Apache-2.0
import { expect, test as base, type Page } from "@playwright/test";
import { readFile } from "node:fs/promises";
import { join } from "node:path";

export const sourceDir = join(import.meta.dirname, "..", "..", "data", "fixtures", "source");
/** "/Isaac-Kwon/legalize-kr/<tag>/kr/…" -> the fixture's corpus file. */
export const sourceFile = (url: string) => {
  const [, , repo, , ...path] = decodeURIComponent(new URL(url).pathname).split("/");
  return readFile(join(sourceDir, repo!, ...path), "utf8");
};

/** Fails a test on any console error, uncaught exception or CSP violation. */
export const test = base.extend<{ problems: string[] }>({
  problems: [
    async ({ page }, use) => {
      const problems: string[] = [];
      page.on("console", (m) => {
        if (m.type() === "error") problems.push(m.text());
      });
      page.on("pageerror", (e) => problems.push(e.message));
      // Statute text comes from the public corpus forks; tests never reach the network.
      await page.route("https://raw.githubusercontent.com/**", async (route) =>
        route.fulfill({ body: await sourceFile(route.request().url()), contentType: "text/plain; charset=utf-8" }));
      await use(problems);
      expect(problems).toEqual([]);
    },
    { auto: true },
  ],
});
export { expect };

/** Screenshots go where LAWLEAN_SHOTS says (the workspace's out/ directory); nowhere when it is not set. */
export async function shot(page: Page, name: string): Promise<void> {
  if (process.env.LAWLEAN_SHOTS) await page.screenshot({ path: join(process.env.LAWLEAN_SHOTS, name + ".png") });
}
