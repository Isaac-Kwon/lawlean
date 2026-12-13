// SPDX-License-Identifier: Apache-2.0
// Electron main process: opens the index (SQLite) and exposes the API to the renderer over IPC.
'use strict';
const { app, BrowserWindow, ipcMain, dialog, Menu, shell } = require('electron');
const fs = require('node:fs');
const path = require('node:path');
const { openDb } = require('./core/db');
const { makeApi } = require('./core/api');

let db = null;
let api = null;
let win = null;
const cfgPath = () => path.join(app.getPath('userData'), 'config.json');
const readCfg = () => { try { return JSON.parse(fs.readFileSync(cfgPath(), 'utf8')); } catch { return {}; } };
const writeCfg = (c) => { fs.mkdirSync(path.dirname(cfgPath()), { recursive: true }); fs.writeFileSync(cfgPath(), JSON.stringify(c, null, 1)); };

function argDb() {
  const i = process.argv.indexOf('--db');
  if (i >= 0 && process.argv[i + 1]) return process.argv[i + 1];
  return process.env.LAWLEAN_DB || null;
}

function useDb(p) {
  if (!p || !fs.existsSync(p)) return false;
  if (db) db.close();
  db = openDb(p);
  api = makeApi(db);
  writeCfg({ ...readCfg(), db: p });
  if (win) win.setTitle(`Lawlean Viewer — ${p}`);
  return true;
}

async function pickDb() {
  const r = await dialog.showOpenDialog(win, {
    title: 'Open viewer index (viewer.sqlite) · 색인 열기',
    filters: [{ name: 'SQLite', extensions: ['sqlite', 'db'] }],
    properties: ['openFile'],
  });
  if (!r.canceled && r.filePaths[0] && useDb(r.filePaths[0])) win.webContents.reload();
}

ipcMain.handle('api', (_e, name, args) => {
  if (name === 'status') return { db: db ? db.path : null };
  if (name === 'openDb') return pickDb().then(() => ({ db: db ? db.path : null }));
  if (!api) throw new Error('No index is open (색인이 열려 있지 않습니다)');
  if (!Object.prototype.hasOwnProperty.call(api, name)) throw new Error('Unknown API: ' + name);
  return api[name](args || {});
});

function createWindow() {
  win = new BrowserWindow({
    width: 1500, height: 950, title: 'Lawlean Viewer',
    webPreferences: { preload: path.join(__dirname, 'preload.js'), contextIsolation: true, sandbox: true },
  });
  win.webContents.setWindowOpenHandler(({ url }) => { shell.openExternal(url); return { action: 'deny' }; });
  win.loadFile(path.join(__dirname, 'renderer', 'index.html'));
  if (db) win.setTitle(`Lawlean Viewer — ${db.path}`);
}

app.whenReady().then(() => {
  useDb(argDb()) || useDb(readCfg().db);
  const isMac = process.platform === 'darwin';
  Menu.setApplicationMenu(Menu.buildFromTemplate([
    ...(isMac ? [{ role: 'appMenu' }] : []),
    { label: 'File', submenu: [{ label: 'Open Index… (색인 열기)', accelerator: 'CmdOrCtrl+O', click: pickDb }, { type: 'separator' }, isMac ? { role: 'close' } : { role: 'quit' }] },
    { role: 'editMenu' },
    { label: 'View', submenu: [
      { label: 'Back', accelerator: 'Alt+Left', click: () => win.webContents.navigationHistory.goBack() },
      { label: 'Forward', accelerator: 'Alt+Right', click: () => win.webContents.navigationHistory.goForward() },
      { type: 'separator' }, { role: 'reload' }, { role: 'toggleDevTools' }, { type: 'separator' },
      { role: 'resetZoom' }, { role: 'zoomIn' }, { role: 'zoomOut' }, { role: 'togglefullscreen' }] },
  ]));
  createWindow();
  app.on('activate', () => { if (BrowserWindow.getAllWindows().length === 0) createWindow(); });
});
app.on('window-all-closed', () => { if (process.platform !== 'darwin') app.quit(); });
