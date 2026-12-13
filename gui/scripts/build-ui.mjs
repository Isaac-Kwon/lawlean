// SPDX-License-Identifier: Apache-2.0
// Builds the viewer for the desktop (LAWLEAN_TARGET=gui) and copies it to renderer/.
import { execSync } from "node:child_process";
import { cpSync, rmSync } from "node:fs";
import { join } from "node:path";
import { gui, viewerPath } from "./viewer-path.mjs";

const viewer = viewerPath();
execSync("npm run build", { cwd: viewer, stdio: "inherit", env: { ...process.env, LAWLEAN_TARGET: "gui" } });
rmSync(join(gui, "renderer"), { recursive: true, force: true });
cpSync(join(viewer, "dist-gui"), join(gui, "renderer"), { recursive: true });
