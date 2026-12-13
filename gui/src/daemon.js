// SPDX-License-Identifier: Apache-2.0
// Finding, starting and attaching to the lawleand daemon (docs/contracts/daemon-api.md §1).
// No Electron imports, so node --test covers it.
import { spawn } from "node:child_process";
import { closeSync, existsSync, mkdirSync, openSync, readFileSync, realpathSync } from "node:fs";
import { dirname, join, resolve } from "node:path";

/** A directory holding lawlean.toml or data/legalize-kr (lawlean/platform/config.py does the same). */
export const isWorkspace = (dir) => existsSync(join(dir, "lawlean.toml")) || existsSync(join(dir, "data", "legalize-kr"));

/** LAWLEAN_WORKSPACE, else the saved choice, else the first workspace at or above `start`; null if none. */
export function findWorkspace({ env = process.env, saved = null, start = process.cwd() } = {}) {
  if (env.LAWLEAN_WORKSPACE) return resolve(env.LAWLEAN_WORKSPACE);
  if (saved && existsSync(saved)) return resolve(saved);
  for (let dir = resolve(start); ; dir = dirname(dir)) {
    if (isWorkspace(dir)) return dir;
    if (dirname(dir) === dir) return null;
  }
}

/** The out directory: LAWLEAN_OUT, else [paths] out of lawlean.toml, else <workspace>/out. */
export function outDir(workspace, env = process.env) {
  if (env.LAWLEAN_OUT) return resolve(env.LAWLEAN_OUT);
  const toml = join(workspace, "lawlean.toml");
  if (existsSync(toml)) {
    const section = /^\[paths\]\s*$([\s\S]*?)(?=^\[|(?![\s\S]))/m.exec(readFileSync(toml, "utf8"))?.[1];
    const value = section && /^\s*out\s*=\s*(?:"([^"]*)"|'([^']*)')/m.exec(section);
    if (value) return resolve(workspace, value[1] ?? value[2]);
  }
  return join(workspace, "out");
}

export function samePath(a, b, platform = process.platform) {
  const norm = (p) => {
    let full = resolve(p);
    try {
      full = realpathSync.native(full);
    } catch {
      // compare as written
    }
    return platform === "win32" ? full.toLowerCase() : full;
  };
  return norm(a) === norm(b);
}

export function readDaemonFile(out) {
  try {
    const doc = JSON.parse(readFileSync(join(out, "daemon.json"), "utf8"));
    return Number.isInteger(doc.port) && doc.port > 0 && doc.port < 65536 ? doc : null;
  } catch {
    return null;
  }
}

/** True when a lawleand of this workspace answers on the port. */
export async function probe(port, workspace, fetchFn = fetch) {
  try {
    const res = await fetchFn(`http://127.0.0.1:${port}/v1/health`, { signal: AbortSignal.timeout(2000) });
    if (!res.ok) return false;
    const health = await res.json();
    return health.name === "lawleand" && health.api_version === 1 && samePath(health.workspace, workspace);
  } catch {
    return false;
  }
}

/** argv of the daemon: LAWLEAN_DAEMON_CMD (JSON array), else the checkout's venv, else PATH. */
export function daemonCommand(workspace, env = process.env, platform = process.platform) {
  if (env.LAWLEAN_DAEMON_CMD) {
    const argv = JSON.parse(env.LAWLEAN_DAEMON_CMD);
    if (!Array.isArray(argv) || !argv.length || !argv.every((a) => typeof a === "string"))
      throw new Error("LAWLEAN_DAEMON_CMD must be a JSON array of strings");
    return argv;
  }
  const bin = platform === "win32" ? join("Scripts", "lawleand.exe") : join("bin", "lawleand");
  const venv = [join(workspace, "lawlean", ".venv", bin), join(workspace, ".venv", bin)].find(existsSync);
  return [venv ?? "lawleand"];
}

/**
 * The cmd.exe command line that runs argv with output appended to the log. Quoted words only, so a value with a
 * quote or a percent sign is refused.
 */
export function cmdLine(argv, log) {
  const quote = (a) => {
    if (/["%\r\n]/.test(a)) throw new Error(`cannot pass to cmd.exe: ${a}`);
    return `"${a}"`;
  };
  return `/d /s /c "${argv.map(quote).join(" ")} >> ${quote(log)} 2>&1"`;
}

/**
 * Starts the daemon detached, so closing the GUI neither kills it nor breaks its output.
 *
 * On Windows a child of the Electron main process inherits its handles and keeps the GUI process from ending, so
 * the daemon is started through Start-Process, which passes no handles on; cmd.exe redirects the output.
 */
export function startDaemon(workspace, out, env = process.env, platform = process.platform) {
  const logs = join(out, "logs");
  mkdirSync(logs, { recursive: true });
  const logFile = join(logs, "daemon.log");
  const argv = daemonCommand(workspace, env, platform);
  const childEnv = { ...env, LAWLEAN_WORKSPACE: workspace, PYTHONUTF8: "1", PYTHONIOENCODING: "utf-8" };
  let failed = null;
  const watch = (child) => {
    child.on("error", (e) => (failed = e.message));
    child.on("exit", (code) => code !== 0 && (failed = `exited with code ${code}`));
    child.unref();
  };
  if (platform === "win32") {
    watch(spawn("powershell.exe", [
      "-NoProfile", "-NonInteractive", "-Command",
      "Start-Process -WindowStyle Hidden -FilePath $env:ComSpec -ArgumentList $env:LAWLEAN_SPAWN",
    ], { cwd: workspace, windowsHide: true, stdio: "ignore", env: { ...childEnv, LAWLEAN_SPAWN: cmdLine(argv, logFile) } }));
  } else {
    const log = openSync(logFile, "a");
    try {
      const [command, ...args] = argv;
      watch(spawn(command, args, { cwd: workspace, detached: true, stdio: ["ignore", log, log], env: childEnv }));
    } finally {
      closeSync(log);
    }
  }
  return { failure: () => failed };
}

/** The port of the workspace's daemon, starting one when none answers. */
export async function attach(workspace, { env = process.env, timeoutMs = 20000, start = startDaemon } = {}) {
  const out = outDir(workspace, env);
  const running = async () => {
    const found = readDaemonFile(out);
    return found && (await probe(found.port, workspace)) ? found.port : null;
  };
  const port = await running();
  if (port) return port;
  const child = start(workspace, out, env);
  const deadline = Date.now() + timeoutMs;
  while (Date.now() < deadline) {
    await new Promise((r) => setTimeout(r, 300));
    const up = await running();
    if (up) return up;
    // Another client may have won the race, in which case our process exits; keep looking for a moment.
    if (child.failure() && Date.now() > deadline - timeoutMs + 3000) break;
  }
  const why = child.failure() ?? "no answer in time";
  throw new Error(`lawleand did not start (${why}). See ${join(out, "logs", "daemon.log")}.`);
}
