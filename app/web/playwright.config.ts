// SPDX-License-Identifier: Apache-2.0
import { defineConfig, devices } from "@playwright/test";

// Against the production builds. The ports are ours alone; never reuse a server someone else started.
const web = 4319;

const server = (port: number) => ({
  command: `npm run build && npm run preview -- --host 127.0.0.1 --port ${port} --strictPort --bypass-lock`,
  url: `http://127.0.0.1:${port}/`,
  reuseExistingServer: false,
});

export default defineConfig({
  testDir: "e2e",
  use: { ...devices["Desktop Chrome"], baseURL: `http://127.0.0.1:${web}/` },
  webServer: [server(web)],
});
