// SPDX-License-Identifier: Apache-2.0
// The lawlean-viewer checkout: LAWLEAN_VIEWER, else the first lawlean-viewer/ found going up from here.
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

export const gui = join(dirname(fileURLToPath(import.meta.url)), "..");

export function viewerPath() {
  if (process.env.LAWLEAN_VIEWER) return resolve(process.env.LAWLEAN_VIEWER);
  for (let dir = gui; dirname(dir) !== dir; dir = dirname(dir)) {
    const found = join(dir, "lawlean-viewer");
    if (existsSync(join(found, "package.json"))) return found;
  }
  throw new Error("lawlean-viewer not found; set LAWLEAN_VIEWER");
}
