// SPDX-License-Identifier: Apache-2.0
// Starts the real shell against the viewer's mock daemon and checks that the UI loads and reads from it.
// Needs `npm run build:ui` first. Uses a temporary workspace and profile.
import { spawn } from "node:child_process";
import { mkdirSync, mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { pathToFileURL } from "node:url";
import { gui, viewerPath } from "./viewer-path.mjs";

const electron = createRequire(import.meta.url)("electron");
const { startMock } = await import(pathToFileURL(join(viewerPath(), "scripts", "mock-daemon.mjs")).href);
const temp = mkdtempSync(join(tmpdir(), "lawlean-gui-"));
const mock = await startMock({ origins: ["app://lawlean"], workspace: temp });
mkdirSync(join(temp, "out"));
writeFileSync(join(temp, "out", "daemon.json"), JSON.stringify({ port: mock.port }));

const child = spawn(electron, [gui, `--user-data-dir=${join(temp, "profile")}`], {
  env: { ...process.env, LAWLEAN_WORKSPACE: temp, LAWLEAN_OUT: join(temp, "out"), LAWLEAN_GUI_SMOKE: "1" },
});
let output = "";
child.stdout.on("data", (d) => (output += d));
child.stderr.on("data", (d) => (output += d));
const limit = setTimeout(() => child.kill(), 30000);
child.on("exit", async (code) => {
  clearTimeout(limit);
  await mock.close();
  rmSync(temp, { recursive: true, force: true, maxRetries: 3 });
  const line = output.split("\n").find((l) => l.startsWith("SMOKE "));
  const seen = line ? JSON.parse(line.slice(6)) : null;
  const ok = code === 0 && seen?.origin === "app://lawlean" && seen.port === mock.port && seen.node === "undefined" && !seen.problems.length;
  console.log(ok ? "smoke ok" : `smoke failed (exit ${code})\n${output}`, seen ?? "");
  process.exit(ok ? 0 : 1);
});
