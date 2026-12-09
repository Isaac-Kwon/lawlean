// 웹 서버 모드: Electron 없이 브라우저로 보기 (같은 API·같은 화면).
//   node src/server.js --db out/viewer.sqlite [--port 8765] [--host 127.0.0.1]
// 기본은 127.0.0.1 에만 열린다. 읽기 전용.
'use strict';
const http = require('node:http');
const fs = require('node:fs');
const path = require('node:path');
const { openDb } = require('./core/db');
const { makeApi } = require('./core/api');

const arg = (k, d) => { const i = process.argv.indexOf('--' + k); return i >= 0 ? process.argv[i + 1] : d; };
const dbPath = arg('db', process.env.LAWLEAN_DB);
if (!dbPath || !fs.existsSync(dbPath)) { console.error('사용: node src/server.js --db OUT/viewer.sqlite'); process.exit(1); }
const db = openDb(dbPath);
const api = makeApi(db);
const root = path.join(__dirname, 'renderer');
const TYPES = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.svg': 'image/svg+xml' };

http.createServer((req, res) => {
  const url = new URL(req.url, 'http://x');
  if (url.pathname.startsWith('/api/')) {
    const name = url.pathname.slice(5);
    let args = {};
    try { args = JSON.parse(url.searchParams.get('a') || '{}'); } catch { /* 빈 인자 */ }
    let body, code = 200;
    try {
      if (name === 'status') body = { db: dbPath, server: true };
      else if (Object.prototype.hasOwnProperty.call(api, name)) body = api[name](args);
      else { code = 404; body = { error: '알 수 없는 API: ' + name }; }
    } catch (e) { code = 500; body = { error: String(e && e.message || e) }; }
    res.writeHead(code, { 'content-type': 'application/json; charset=utf-8' });
    return res.end(JSON.stringify(body));
  }
  const rel = url.pathname === '/' ? 'index.html' : path.normalize(decodeURIComponent(url.pathname)).replace(/^([/\\])+/, '');
  const file = path.join(root, rel);
  if (!file.startsWith(root) || !fs.existsSync(file)) { res.writeHead(404); return res.end('not found'); }
  res.writeHead(200, { 'content-type': TYPES[path.extname(file)] || 'application/octet-stream' });
  fs.createReadStream(file).pipe(res);
}).listen(Number(arg('port', 8765)), arg('host', '127.0.0.1'), function () {
  const a = this.address();
  console.log(`Lawlean 뷰어: http://${a.address}:${a.port}/  (색인 ${dbPath})`);
});
