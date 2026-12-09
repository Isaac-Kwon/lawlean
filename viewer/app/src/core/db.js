// SQLite 열기: Node 내장 node:sqlite (Electron 45+ / Node 22.13+). 네이티브 모듈 빌드가 필요 없다.
// api.js 는 이 인터페이스 { all(sql, params), get(sql, params), close() } 만 쓴다.
// 웹(브라우저 단독)으로 옮길 때는 sql.js 등으로 같은 인터페이스를 구현하면 된다.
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
