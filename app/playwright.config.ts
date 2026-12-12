import { defineConfig, devices } from "@playwright/test";

// Against the production builds. The ports are ours alone; never reuse a server someone else started.
const web = 4319;
const gui = 4320; // the desktop build, whose CSP allows the daemon (e2e/jobs.spec.ts runs a mock one)

const server = (port: number, env: Record<string, string> = {}) => ({
  command: `npm run build && npm run preview -- --host 127.0.0.1 --port ${port} --strictPort --bypass-lock`,
  url: `http://127.0.0.1:${port}/`,
  reuseExistingServer: false,
  env,
});

export default defineConfig({
  testDir: "e2e",
  use: { ...devices["Desktop Chrome"], baseURL: `http://127.0.0.1:${web}/` },
  webServer: [server(web), server(gui, { LAWLEAN_TARGET: "gui" })],
});
