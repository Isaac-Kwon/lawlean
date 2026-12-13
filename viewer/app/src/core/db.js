// SPDX-License-Identifier: Apache-2.0
// Open SQLite with Node's built-in node:sqlite (Electron 45+ / Node 22.13+): no native module build.
// api.js only uses this interface: { all(sql, params), get(sql, params), close() }.
// For a browser-only web build, implement the same interface with sql.js or similar.
'use strict';

function openDb(path) {
  const { DatabaseSync } = require('node:sqlite');
  const db = new DatabaseSync(path, { readOnly: true });
  const cache = new Map();
  const stmt = (sql) => {
    let s = cache.get(sql);
    if (!s) { s = db.prepare(sql); cache.set(sql, s); }
    return s;
  };
  return {
    path,
    all: (sql, params = []) => stmt(sql).all(...params),
    get: (sql, params = []) => stmt(sql).get(...params),
    close: () => db.close(),
  };
}

module.exports = { openDb };
