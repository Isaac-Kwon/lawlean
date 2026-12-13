// SPDX-License-Identifier: Apache-2.0
// Commits for the version line at the top of the page. Only hashes and times leave these functions, no paths.
import { execFileSync } from "node:child_process";
import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

const HASH = /^[0-9a-f]{40}$/;

function git(dir, ...args) {
  try {
    return execFileSync("git", ["-C", dir, ...args], { encoding: "utf8", stdio: ["ignore", "pipe", "ignore"] }).trim();
  } catch {
    return null;
  }
}

/**
 * version.json for a data directory that has none but is the root of its own repository (dev and preview). The
 * published data has the file, written by its Pages workflow.
 */
export function headVersion(dataDir) {
  if (git(dataDir, "rev-parse", "--show-prefix") !== "") return null;
  const [commit, time] = (git(dataDir, "log", "-1", "--format=%H %cI") ?? "").split(" ");
  return HASH.test(commit) && time ? { commit, time } : null;
}

/**
 * Read at build time: the lawlean commit that exported the data in `dataDir`, with its time looked up in the
 * lawlean repository (LAWLEAN_REPO_DIR, or beside this one). Named on the page when the data has no version.json.
 */
export function codeStamp(dataDir, env = process.env, root = process.cwd()) {
  let commit;
  try {
    commit = JSON.parse(readFileSync(resolve(dataDir, "export.json"), "utf8")).exporter?.commit;
  } catch {
    return null;
  }
  if (!HASH.test(commit ?? "")) return null;
  for (const dir of [env.LAWLEAN_REPO_DIR, "../lawlean", "../../lawlean"]) {
    if (!dir || !existsSync(resolve(root, dir))) continue;
    const time = git(resolve(root, dir), "show", "-s", "--format=%cI", `${commit}^{commit}`);
    if (time) return { hash: commit, time };
  }
  return null;
}
