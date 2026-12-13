// SPDX-License-Identifier: Apache-2.0
// Viewer data API. Depends only on the db interface { all, get } so the same functions run in
// Electron (IPC), the Node web server (HTTP) and later a browser-only build (sql.js). All results are JSON-serializable.
'use strict';

const MOK = '가나다라마바사아자차카타파하';
const CORPUS_RANK = { law: 0, admrule: 1, ordinance: 2, precedent: 3, version: 4 };
const UID_RE = /^[LROJ][0-9A-Za-z_]+(@\d+)?(\.[A-Z]\d+(_\d+)?)*$/;

const norm = (s) => (s || '').replace(/\s+/g, '').replace(/[·・‧]/g, 'ㆍ');
const docOf = (uid) => (uid || '').split('.')[0];
// A uid and all its descendants as an index range: 'X.' < child < 'X/'  ('/' follows '.' in ASCII)
const SUB = (col) => `(${col} = ? OR (${col} > ? AND ${col} < ?))`;
const subArgs = (uid) => [uid, uid + '.', uid + '/'];
const parseJSON = (s) => { try { return s == null ? null : JSON.parse(s); } catch { return s; } };

function articleOf(uid) {
  const p = uid.split('.');
  return p.length >= 2 && p[1][0] === 'A' ? p[0] + '.' + p[1] : null;
}

function makeApi(db) {
  const metaRows = () => Object.fromEntries(db.all('SELECT key, value FROM meta').map((r) => [r.key, parseJSON(r.value)]));
  const has = (table) => !!db.get("SELECT 1 AS x FROM sqlite_master WHERE name = ?", [table]);
  const hasUnitsFts = has('units_fts');
  const hasConflicts = has('conflicts');
  const hasImplicit = has('implicit_terms');

  function findDocByName(name) {
    const n = norm(name);
    if (!n) return null;
    const rows = db.all(
      `SELECT uid, title, corpus, status FROM docs WHERE title_norm = ? OR title_norm LIKE ? LIMIT 50`,
      [n, n + '%']);
    rows.sort((a, b) =>
      (norm(a.title) === n ? 0 : 1) - (norm(b.title) === n ? 0 : 1) ||
      (CORPUS_RANK[a.corpus] ?? 9) - (CORPUS_RANK[b.corpus] ?? 9) ||
      (a.status === '시행' || a.status === '현행' ? 0 : 1) - (b.status === '시행' || b.status === '현행' ? 0 : 1) ||
      a.title.length - b.title.length);
    return rows[0] || null;
  }

  // Parse Korean citations (조문 표기): "개인정보 보호법 제15조제1항제2호", "민법 14조의2", "형법 제283조 1항"
  function parseCitation(q) {
    const m = q.match(/^(.+?)\s*제?\s*(\d+)\s*조(?:\s*의\s*(\d+))?(?:\s*제?\s*(\d+)\s*항)?(?:\s*제?\s*(\d+)\s*호(?:\s*의\s*(\d+))?)?(?:\s*([가-하])(?:\s*의\s*(\d+))?\s*목)?\s*$/);
    if (!m) return null;
    const doc = findDocByName(m[1]);
    if (!doc) return null;
    let uid = doc.uid + '.A' + m[2] + (m[3] ? '_' + m[3] : '');
    const parts = [uid];
    if (m[4]) parts.push(uid += '.P' + m[4]);
    if (m[5]) {
      // 호 given without 항: single-paragraph articles skip the P segment, so try both forms
      const tail = '.I' + m[5] + (m[6] ? '_' + m[6] : '');
      parts.push(uid += tail);
      if (!m[4]) parts.push(parts[0] + '.P1' + tail);
    }
    if (m[7]) parts.push(uid += '.S' + (MOK.indexOf(m[7]) + 1) + (m[8] ? '_' + m[8] : ''));
    for (const cand of [...parts].reverse()) {
      const u = db.get('SELECT uid, label_ko FROM units WHERE uid = ?', [cand]);
      if (u) return { uid: u.uid, label: u.label_ko, doc: doc.title, exact: cand === parts[parts.length - 1] };
    }
    return { uid: doc.uid, label: doc.title, doc: doc.title, exact: false };
  }

  function search({ q = '', corpus = '', limit = 40 } = {}) {
    q = q.trim();
    const res = { q, citation: null, direct: null, docs: [], units: [], textSearch: hasUnitsFts };
    if (!q) return res;
    if (UID_RE.test(q)) {
      const u = db.get('SELECT uid, label_ko AS label FROM units WHERE uid = ?', [q]) ||
        db.get('SELECT uid, title AS label FROM docs WHERE uid = ?', [q]);
      if (u) res.direct = u;
    }
    if (!res.direct) res.citation = parseCitation(q);
    const n = norm(q);
    const cf = corpus ? ' AND corpus = ?' : '';
    const docs = db.all(
      `SELECT uid, corpus, title, kind, status, effective, issuer FROM docs
       WHERE title_norm LIKE ?${cf} ORDER BY (title_norm = ?) DESC, length(title_norm) LIMIT 400`,
      ['%' + n + '%', ...(corpus ? [corpus] : []), n]);
    docs.sort((a, b) => (norm(a.title) === n ? 0 : 1) - (norm(b.title) === n ? 0 : 1) ||
      (CORPUS_RANK[a.corpus] ?? 9) - (CORPUS_RANK[b.corpus] ?? 9) ||
      (a.corpus === 'precedent' ? String(b.effective).localeCompare(String(a.effective)) : a.title.length - b.title.length));
    res.docs = docs.slice(0, limit);
    res.docsTotal = docs.length;
    if (hasUnitsFts && q.replace(/\s/g, '').length >= 3) {
      const phrase = '"' + q.replace(/"/g, '""') + '"';
      res.units = db.all(
        `SELECT u.uid, u.label_ko AS label, u.title, substr(u.text, 1, 400) AS text, d.corpus
         FROM units_fts f JOIN units u ON u.ord = f.rowid JOIN docs d ON d.uid = u.doc_uid
         WHERE units_fts MATCH ?${corpus ? ' AND d.corpus = ?' : ''} LIMIT ?`,
        [phrase, ...(corpus ? [corpus] : []), limit]);
    }
    return res;
  }

  function docRow(uid) {
    const d = db.get('SELECT * FROM docs WHERE uid = ?', [uid]);
    if (d) d.extra = parseJSON(d.extra);
    return d;
  }

  function doc({ uid }) {
    const d = docRow(uid);
    if (!d) return null;
    const outline = db.all(
      `SELECT uid, kind, label_ko AS label, title, deleted, path FROM units
       WHERE doc_uid = ? AND (kind IN ('article','holding','summary')) ORDER BY ord`, [uid])
      .map((r) => ({ ...r, path: parseJSON(r.path) }));
    // article category (v2 role; IR preferred over classify). Shape is normalised in the renderer (categories.js).
    const cats = {};
    for (const r of db.all(
      `SELECT key, task, json_extract(result, '$.category') AS category, json_extract(result, '$.category_v1') AS category_v1,
              json_extract(result, '$.category_score') AS category_score, json_extract(result, '$.cat2') AS cat2, json_extract(result, '$.cs') AS cs
       FROM llm WHERE doc_uid = ? AND ok AND task IN ('ir', 'classify') AND json_extract(result, '$.category') IS NOT NULL`, [uid])) {
      if (cats[r.key] && r.task !== 'ir') continue;
      cats[r.key] = { category: r.category, category_v1: r.category_v1 || undefined, category_score: parseJSON(r.category_score) || undefined,
        cat2: r.cat2 || undefined, cs: parseJSON(r.cs) || undefined };
    }
    for (const o of outline) if (cats[o.uid]) o.cat = cats[o.uid];
    const parent = d.parent_uid ? docRow(d.parent_uid) : null;
    const children = db.all('SELECT uid, title, kind, corpus FROM docs WHERE parent_uid = ? ORDER BY title', [uid]);
    const out = db.all(
      `SELECT e.dst_doc AS uid, d.title, d.corpus, e.kind, count(*) AS n FROM edges e LEFT JOIN docs d ON d.uid = e.dst_doc
       WHERE e.src_doc = ? AND e.dst_doc IS NOT NULL AND e.dst_doc != ? GROUP BY e.dst_doc, e.kind ORDER BY n DESC LIMIT 500`,
      [uid, uid]);
    const inc = db.all(
      `SELECT e.src_doc AS uid, d.title, d.corpus, e.kind, count(*) AS n FROM edges e LEFT JOIN docs d ON d.uid = e.src_doc
       WHERE e.dst_doc = ? AND e.src_doc != ? GROUP BY e.src_doc, e.kind ORDER BY n DESC LIMIT 500`,
      [uid, uid]);
    const incByCorpus = db.all(
      `SELECT d.corpus, count(DISTINCT e.src_doc) AS docs, count(*) AS n FROM edges e LEFT JOIN docs d ON d.uid = e.src_doc
       WHERE e.dst_doc = ? AND e.src_doc != ? GROUP BY d.corpus`, [uid, uid]);
    const internal = db.get('SELECT count(*) AS n FROM edges WHERE src_doc = ? AND dst_doc = ?', [uid, uid]).n;
    const llm = db.all('SELECT task, count(*) AS n, sum(ok) AS ok FROM llm WHERE doc_uid = ? GROUP BY task', [uid]);
    const lean = db.get('SELECT path, length(code) AS size, errors FROM lean_files WHERE doc_uid = ?', [uid]);
    const terms = db.all('SELECT id, term, defined_in, form FROM terms WHERE doc_uid = ? ORDER BY term', [uid]);
    const notes = db.all(
      `SELECT r.file, r.rownum, r.col, a.row FROM analysis_refs r JOIN analysis_rows a ON a.file = r.file AND a.rownum = r.rownum
       WHERE r.uid = ? LIMIT 500`, [uid]).map((r) => ({ ...r, row: parseJSON(r.row) }));
    const conflictCounts = hasConflicts ? db.all(
      `SELECT bucket, count(*) AS n FROM conflicts WHERE a_doc = ? OR b_doc = ? GROUP BY bucket`, [uid, uid]) : [];
    return { doc: d, outline, parent, children, out, inc, incByCorpus, internal, llm, notes, conflictCounts,
      lean: lean ? { ...lean, errors: parseJSON(lean.errors) } : null, terms };
  }

  function leanSection(docUid, key) {
    const f = db.get('SELECT path, code, errors FROM lean_files WHERE doc_uid = ?', [docUid]);
    if (!f) return null;
    const marker = `-- ===== ${key} =====`;
    const i = f.code.indexOf(marker);
    if (i < 0) return null;
    const j = f.code.indexOf('\n-- ===== ', i + marker.length);
    const startLine = f.code.slice(0, i).split('\n').length;
    const code = f.code.slice(i, j < 0 ? undefined : j);
    const endLine = startLine + code.split('\n').length - 1;
    const errs = (parseJSON(f.errors)?.errors || []).filter((e) => e.line >= startLine && e.line <= endLine);
    return { path: f.path, startLine, code, errors: errs };
  }

  function unit({ uid }) {
    const u = db.get('SELECT * FROM units WHERE uid = ?', [uid]);
    if (!u) return null;
    u.path = parseJSON(u.path);
    u.tags = parseJSON(u.tags);
    const d = docRow(u.doc_uid);
    const sub = subArgs(uid);
    const tree = db.all(`SELECT uid, parent, kind, label_ko AS label, title, text, deleted FROM units WHERE ${SUB('uid')} ORDER BY ord`, sub);
    const out = db.all(
      `SELECT e.src, e.dst, e.dst_doc, e.kind, e.via, e.surface, e.ambiguous, e.missing, e.extra,
              t.label_ko AS dst_label, substr(t.text, 1, 300) AS dst_text, dd.title AS dst_doc_title, dd.corpus AS dst_corpus
       FROM edges e LEFT JOIN units t ON t.uid = e.dst LEFT JOIN docs dd ON dd.uid = e.dst_doc
       WHERE ${SUB('e.src')} ORDER BY e.id`, sub).map((e) => ({ ...e, extra: parseJSON(e.extra) }));
    const incTotal = db.get(`SELECT count(*) AS n FROM edges WHERE ${SUB('dst')}`, sub).n;
    const inc = db.all(
      `SELECT e.src, e.src_doc, e.dst, e.kind, e.via, e.surface, e.ambiguous,
              s.label_ko AS src_label, substr(s.text, 1, 300) AS src_text, sd.title AS src_doc_title, sd.corpus AS src_corpus
       FROM edges e LEFT JOIN units s ON s.uid = e.src LEFT JOIN docs sd ON sd.uid = e.src_doc
       WHERE ${SUB('e.dst')} ORDER BY (e.src_doc = ?) DESC, sd.corpus, e.src LIMIT 3000`, [...sub, u.doc_uid]);
    const termsUsed = db.all(
      `SELECT DISTINCT t.id, t.term, t.defined_in, t.form, t.definition_text FROM term_uses x JOIN terms t ON t.id = x.term_id
       WHERE ${SUB('x.src')} ORDER BY t.term`, sub);
    const termsDefined = db.all(`SELECT id, term, defined_in, form, scope, definition_text FROM terms WHERE ${SUB('defined_in')}`, sub);
    const art = articleOf(uid);
    const llmKey = art || u.doc_uid;
    const llm = db.all('SELECT task, ok, result, error FROM llm WHERE key = ?', [llmKey])
      .map((r) => ({ ...r, result: parseJSON(r.result) }));
    const lean = leanSection(u.doc_uid, llmKey);
    const analyses = db.all(
      `SELECT r.file, r.rownum, r.col, a.row FROM analysis_refs r JOIN analysis_rows a ON a.file = r.file AND a.rownum = r.rownum
       WHERE ${SUB('r.uid')} LIMIT 500`, sub).map((r) => ({ ...r, row: parseJSON(r.row) }));
    // 03g candidates: terms used here without a local definition → definitions in other laws (NOT references)
    const implicit = hasImplicit ? db.all(
      `SELECT unit, term, target, target_doc, law_title, title, kind, conf FROM implicit_terms WHERE ${SUB('unit')}
       ORDER BY term, conf DESC LIMIT 500`, sub) : [];
    // the reverse: this unit is a candidate definition for terms used elsewhere
    const implicitInTotal = hasImplicit ? db.get(`SELECT count(*) AS n FROM implicit_terms WHERE ${SUB('target')}`, sub).n : 0;
    const implicitIn = hasImplicit ? db.all(
      `SELECT i.unit, i.term, i.kind, i.conf, u.label_ko AS label FROM implicit_terms i LEFT JOIN units u ON u.uid = i.unit
       WHERE ${SUB('i.target')} ORDER BY i.conf DESC, i.unit LIMIT 200`, sub) : [];
    const conflicts = hasConflicts ? db.all(
      `SELECT id, bucket, kind, a, a_law, b, b_law, why, resolution, winner, llm_verdict FROM conflicts
       WHERE ${SUB('a')} OR ${SUB('b')} ORDER BY id LIMIT 200`, [...sub, ...sub]) : [];
    const openTexture = db.all(`SELECT unit, phrase, category, lean, precedents FROM open_texture WHERE ${SUB('unit')}`, sub)
      .map((r) => ({ ...r, precedents: parseJSON(r.precedents) }));
    const siblings = art ? {
      prev: db.get("SELECT uid, label_ko AS label FROM units WHERE doc_uid = ? AND kind = 'article' AND ord < (SELECT ord FROM units WHERE uid = ?) ORDER BY ord DESC LIMIT 1", [u.doc_uid, art]),
      next: db.get("SELECT uid, label_ko AS label FROM units WHERE doc_uid = ? AND kind = 'article' AND ord > (SELECT ord FROM units WHERE uid = ?) ORDER BY ord LIMIT 1", [u.doc_uid, art]),
    } : null;
    const ancestors = [];
    for (let p = u.parent; p && p !== u.doc_uid;) {
      const a = db.get('SELECT uid, parent, label_ko AS label FROM units WHERE uid = ?', [p]);
      if (!a) break;
      ancestors.unshift({ uid: a.uid, label: a.label });
      p = a.parent;
    }
    return { unit: u, doc: d, ancestors, tree, out, inc, incTotal, termsUsed, termsDefined, llmKey, llm, lean, analyses, openTexture, conflicts, implicit, implicitIn, implicitInTotal, siblings };
  }

  function term({ id, limit = 1000 }) {
    const t = db.get('SELECT * FROM terms WHERE id = ?', [id]);
    if (!t) return null;
    const uses = db.all(
      `SELECT x.src AS uid, u.label_ko AS label FROM term_uses x LEFT JOIN units u ON u.uid = x.src
       WHERE x.term_id = ? ORDER BY u.ord LIMIT ?`, [id, limit]);
    const same = db.all(
      `SELECT t.id, t.term, t.doc_uid, d.title, t.definition_text FROM terms t JOIN docs d ON d.uid = t.doc_uid
       WHERE t.term = ? AND t.id != ? AND t.form = 'main' LIMIT 200`, [t.term, id]);
    return { term: t, uses, same };
  }

  // Document-level ego graph (1 hop), capped in size
  function egoGraph({ uid, max = 40 }) {
    const d = docRow(uid);
    if (!d) return null;
    const rows = db.all(
      `SELECT x.other, x.dir, x.kind, x.n, d.title, d.corpus FROM (
         SELECT e.dst_doc AS other, 'out' AS dir, e.kind, count(*) AS n FROM edges e
           WHERE e.src_doc = ? AND e.dst_doc IS NOT NULL AND e.dst_doc != ? GROUP BY e.dst_doc, e.kind
         UNION ALL
         SELECT e.src_doc, 'in', e.kind, count(*) FROM edges e
           WHERE e.dst_doc = ? AND e.src_doc != ? GROUP BY e.src_doc, e.kind
       ) x LEFT JOIN docs d ON d.uid = x.other`, [uid, uid, uid, uid]);
    const agg = new Map();
    for (const r of rows) {
      const a = agg.get(r.other) || { uid: r.other, title: r.title || r.other, corpus: r.corpus, out: 0, in: 0, kinds: {} };
      a[r.dir] += r.n;
      a.kinds[r.kind] = (a.kinds[r.kind] || 0) + r.n;
      agg.set(r.other, a);
    }
    const nodes = [...agg.values()].sort((a, b) => b.out + b.in - a.out - a.in);
    return { center: { uid, title: d.title, corpus: d.corpus }, nodes: nodes.slice(0, max), total: nodes.length };
  }

  // Conflict list (06_conflicts.py report → conflicts.json, schema lawlean.conflicts/v1)
  function conflicts({ bucket = '', kind = '', q = '', doc = '', limit = 200, offset = 0 } = {}) {
    if (!hasConflicts) return { items: [], total: 0, buckets: [], kinds: [], available: false };
    const where = [], args = [];
    if (bucket) { where.push('bucket = ?'); args.push(bucket); }
    if (kind) { where.push('kind = ?'); args.push(kind); }
    if (doc) { where.push('(a_doc = ? OR b_doc = ?)'); args.push(doc, doc); }
    if (q) { where.push('(why LIKE ? OR a_law LIKE ? OR b_law LIKE ? OR a = ? OR b = ? OR id = ?)'); args.push(`%${q}%`, `%${q}%`, `%${q}%`, q, q, q); }
    const w = where.length ? 'WHERE ' + where.join(' AND ') : '';
    const total = db.get(`SELECT count(*) AS n FROM conflicts ${w}`, args).n;
    const items = db.all(
      `SELECT id, bucket, kind, a, a_law, b, b_law, why, resolution, winner, llm_verdict FROM conflicts ${w} ORDER BY id LIMIT ? OFFSET ?`,
      [...args, limit, offset]);
    const buckets = db.all('SELECT bucket, count(*) AS n FROM conflicts GROUP BY bucket ORDER BY n DESC');
    const kinds = db.all('SELECT kind, count(*) AS n FROM conflicts GROUP BY kind ORDER BY n DESC');
    return { items, total, buckets, kinds, available: true };
  }

  function conflict({ id }) {
    if (!hasConflicts) return null;
    const c = db.get('SELECT data FROM conflicts WHERE id = ?', [id]);
    if (!c) return null;
    const item = parseJSON(c.data);
    const side = (uid) => {
      if (!uid) return null;
      const exists = db.get('SELECT uid FROM units WHERE uid = ?', [uid]);
      const body = unit({ uid: (exists && articleOf(uid)) || uid });
      return { uid, found: !!exists, body };
    };
    const neighbors = {
      prev: db.get('SELECT id FROM conflicts WHERE id < ? ORDER BY id DESC LIMIT 1', [id]),
      next: db.get('SELECT id FROM conflicts WHERE id > ? ORDER BY id LIMIT 1', [id]),
    };
    return { item, a: side(item.a), b: side(item.b), neighbors };
  }

  return { meta: metaRows, search, doc, unit, term, egoGraph, conflicts, conflict };
}

module.exports = { makeApi };
