import { defineConfig, devices } from "@playwright/test";

// Against the production build. The port is ours alone; never reuse a server someone else started.
const port = 4319;

export default defineConfig({
  testDir: "e2e",
  use: { ...devices["Desktop Chrome"], baseURL: `http://127.0.0.1:${port}/` },
  webServer: {
    command: `npm run build && npm run preview -- --host 127.0.0.1 --port ${port} --strictPort`,
    url: `http://127.0.0.1:${port}/`,
    reuseExistingServer: false,
  },
});
