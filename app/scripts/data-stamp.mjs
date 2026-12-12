// Read at dev and build time (vite.config.ts): which data, and which code, the page was made from. Only commit
// hashes, commit times and a fingerprint of export.json go into the page; no paths.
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

function exportJson(dir) {
  try {
    return JSON.parse(readFileSync(resolve(dir, "export.json"), "utf8"));
  } catch {
    return null;
  }
}

/**
 * `data`: the last commit of the data directory when it is the root of its own repository (lawlean-data), or the
 * values of LAWLEAN_DATA_COMMIT and LAWLEAN_DATA_COMMIT_TIME. `code`: the commit that exported the data, with its
 * time looked up in the lawlean repository (LAWLEAN_REPO_DIR, or beside this one).
 */
export function dataStamp(dataDir, env = process.env, root = process.cwd()) {
  const exp = exportJson(dataDir);
  const key = exp ? JSON.stringify([exp.source_runs, exp.counts]) : null;
  let data = null;
  if (HASH.test(env.LAWLEAN_DATA_COMMIT ?? "")) {
    data = { hash: env.LAWLEAN_DATA_COMMIT, time: env.LAWLEAN_DATA_COMMIT_TIME || null, key: env.LAWLEAN_DATA_KEY || key };
  } else if (git(dataDir, "rev-parse", "--show-prefix") === "") {
    const [hash, time] = (git(dataDir, "log", "-1", "--format=%H %cI") ?? "").split(" ");
    if (HASH.test(hash)) data = { hash, time: time || null, key };
  }
  let code = null;
  const commit = exp?.exporter?.commit;
  if (HASH.test(commit ?? "")) {
    for (const dir of [env.LAWLEAN_REPO_DIR, "../lawlean", "../../lawlean"]) {
      if (!dir || !existsSync(resolve(root, dir))) continue;
      const time = git(resolve(root, dir), "show", "-s", "--format=%cI", `${commit}^{commit}`);
      if (time) {
        code = { hash: commit, time };
        break;
      }
    }
  }
  return { data, code };
}
