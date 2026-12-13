// SPDX-License-Identifier: Apache-2.0
// Electron main process of lawlean-gui: attach to the daemon, then show the viewer build from app://lawlean.
// Closing the window never stops the daemon or its jobs.
import { app, BrowserWindow, dialog, net, protocol, session, shell } from "electron";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath, pathToFileURL } from "node:url";
import { attach, findWorkspace } from "./daemon.js";
import { csp, isAppUrl, mimeType, resolveRequest, APP_ORIGIN, SCHEME } from "./routing.js";

const here = dirname(fileURLToPath(import.meta.url));
const UI = join(here, "..", "renderer");
let port = 0;

protocol.registerSchemesAsPrivileged([
  { scheme: SCHEME, privileges: { standard: true, secure: true, supportFetchAPI: true, corsEnabled: true, stream: true } },
]);
app.enableSandbox();

const settingsFile = () => join(app.getPath("userData"), "settings.json");
function savedWorkspace() {
  try {
    return JSON.parse(readFileSync(settingsFile(), "utf8")).workspace ?? null;
  } catch {
    return null;
  }
}

async function connect() {
  let workspace = findWorkspace({ saved: savedWorkspace(), start: app.getAppPath() });
  for (;;) {
    let problem = "No workspace found (a folder with lawlean.toml or data/legalize-kr).";
    if (workspace) {
      try {
        port = await attach(workspace);
        return true;
      } catch (e) {
        problem = e.message;
      }
    }
    if (process.env.LAWLEAN_GUI_SMOKE) throw new Error(problem);
    const { response } = await dialog.showMessageBox({
      type: "warning", message: "Cannot reach the lawlean daemon", detail: problem,
      buttons: ["Retry", "Choose workspace…", "Quit"], cancelId: 2,
    });
    if (response === 2) return false;
    if (response === 1) {
      const picked = await dialog.showOpenDialog({ properties: ["openDirectory"] });
      if (!picked.canceled) {
        workspace = picked.filePaths[0];
        writeFileSync(settingsFile(), JSON.stringify({ workspace }));
      }
    }
  }
}

async function serve(request) {
  const file = request.method === "GET" ? resolveRequest(request.url, UI) : null;
  if (!file || !existsSync(file)) return new Response("not found", { status: 404 });
  const res = await net.fetch(pathToFileURL(file).href);
  return new Response(res.body, {
    headers: {
      "content-type": mimeType(file), "content-security-policy": csp(port),
      "x-content-type-options": "nosniff", "cache-control": "no-cache",
    },
  });
}

const openExternal = (url) => {
  if (/^https?:\/\//i.test(url)) void shell.openExternal(url);
};

function createWindow() {
  const win = new BrowserWindow({
    width: 1280, height: 840, minWidth: 700, minHeight: 480, title: "Lawlean",
    show: !process.env.LAWLEAN_GUI_SMOKE,
    webPreferences: {
      preload: join(here, "preload.cjs"), contextIsolation: true, sandbox: true, nodeIntegration: false,
      webviewTag: false, additionalArguments: [`--lawlean-daemon-port=${port}`],
    },
  });
  if (process.platform !== "darwin") win.removeMenu();
  win.webContents.setWindowOpenHandler(({ url }) => (openExternal(url), { action: "deny" }));
  const guard = (event, url) => {
    if (isAppUrl(url)) return;
    event.preventDefault();
    openExternal(url);
  };
  win.webContents.on("will-navigate", guard);
  win.webContents.on("will-redirect", guard);
  void win.loadURL(`${APP_ORIGIN}/index.html${process.env.LAWLEAN_GUI_SMOKE ? "#/jobs" : ""}`);
  return win;
}

/** For scripts/smoke.mjs: report what the page shows once the job table is filled, then quit. */
function smoke(win) {
  const problems = [];
  win.webContents.on("console-message", (e) => {
    if (e.level === "error") problems.push(e.message);
  });
  win.webContents.on("did-finish-load", async () => {
    const seen = await win.webContents.executeJavaScript(`new Promise((done) => {
      const look = () => {
        const runs = document.querySelector('[data-testid="runs"] code');
        if (!runs) return false;
        done({ origin: location.origin, port: window.lawleanDaemon?.port, run: runs.textContent, node: typeof process });
        return true;
      };
      if (!look()) new MutationObserver((_, o) => look() && o.disconnect()).observe(document, { subtree: true, childList: true });
    })`);
    console.log("SMOKE " + JSON.stringify({ ...seen, problems }));
    app.quit();
  });
}

if (!app.requestSingleInstanceLock()) app.quit();
else {
  app.on("second-instance", () => {
    const [win] = BrowserWindow.getAllWindows();
    if (win?.isMinimized()) win.restore();
    win?.focus();
  });
  app.whenReady().then(async () => {
    session.defaultSession.setPermissionRequestHandler((_wc, permission, done) => done(permission === "clipboard-sanitized-write"));
    protocol.handle(SCHEME, serve);
    if (!(await connect())) return app.quit();
    const win = createWindow();
    if (process.env.LAWLEAN_GUI_SMOKE) smoke(win);
    app.on("activate", () => {
      if (!BrowserWindow.getAllWindows().length) createWindow();
    });
  }).catch((e) => {
    console.error(e.message);
    app.exit(1);
  });
  app.on("window-all-closed", () => {
    if (process.platform !== "darwin") app.quit();
  });
}
