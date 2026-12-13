// SPDX-License-Identifier: Apache-2.0
// Lawlean viewer UI. No framework, no build step. All data comes through call(name, args)
// (Electron: IPC, web server mode: fetch /api/name).
'use strict';

const call = window.lawlean
  ? (name, args) => window.lawlean.call(name, args)
  : async (name, args) => {
    const r = await fetch(`api/${name}?a=${encodeURIComponent(JSON.stringify(args || {}))}`);
    const j = await r.json();
    if (!r.ok) throw new Error(j.error || r.statusText);
    return j;
  };

const $ = (s, el = document) => el.querySelector(s);
const esc = (s) => String(s ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
// Labels are bilingual: legal categories keep the Korean term next to the English one.
const CORPUS = { law: 'Statute 법령', admrule: 'Admin rule 행정규칙', ordinance: 'Ordinance 자치법규', precedent: 'Precedent 판례', version: 'Old version 옛 판본' };
const KIND = { ref: 'ref 참조', delegation: 'delegation 위임', mutatis: 'mutatis 준용', attachment: 'annex 별표', case: 'case 판례' };
const CIRCLED = '①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮⑯⑰⑱⑲⑳';
const MOK = '가나다라마바사아자차카타파하';
const docOf = (uid) => (uid || '').split('.')[0];
const articleOf = (uid) => { const p = (uid || '').split('.'); return p.length >= 2 && p[1][0] === 'A' ? p[0] + '.' + p[1] : null; };
const link = (uid, text, cls = '') => `<a class="${cls}" href="#/u/${encodeURIComponent(uid)}">${esc(text ?? uid)}</a>`;
const dlink = (uid, text, cls = '') => `<a class="${cls}" href="#/d/${encodeURIComponent(uid)}">${esc(text ?? uid)}</a>`;
const anyLink = (uid, text, cls) => (uid && uid.includes('.') ? link(uid, text, cls) : dlink(uid, text, cls));
const badge = (t, cls = '') => `<span class="badge ${cls}">${esc(t)}</span>`;
const corpusBadge = (c) => (c ? badge(CORPUS[c] || c, 'c-' + c) : '');
const fmt = (n) => (n ?? 0).toLocaleString('ko-KR');

// Short label without the document title: "개인정보 보호법 제15조제1항" -> "제15조제1항"
function shortLabel(label, docTitle) {
  if (label && docTitle && label.startsWith(docTitle + ' ')) return label.slice(docTitle.length + 1);
  return label;
}

function mark(uid) {
  const last = uid.split('.').pop();
  const m = last.match(/^([APIS])(\d+)(?:_(\d+))?$/);
  if (!m) return '';
  const n = +m[2], b = m[3] ? '의' + m[3] : '';
  if (m[1] === 'P') return n <= 20 ? CIRCLED[n - 1] : `(${n})`;
  if (m[1] === 'I') return `${n}${b}.`;
  if (m[1] === 'S') return `${MOK[n - 1] || n}${b}.`;
  return '';
}

// Turn reference expressions (surface) in the text into links. edges: only those whose src is this unit.
function linkify(text, edges) {
  text = text || '';
  const spans = [];
  let cursor = 0;
  for (const e of edges) {
    if (!e.surface || !(e.dst || e.dst_doc)) continue;
    let i = text.indexOf(e.surface, cursor);
    if (i < 0) i = text.indexOf(e.surface);
    if (i < 0 || spans.some((s) => i < s.end && i + e.surface.length > s.start)) continue;
    spans.push({ start: i, end: i + e.surface.length, e });
    cursor = i + e.surface.length;
  }
  spans.sort((a, b) => a.start - b.start);
  let out = '', last = 0;
  for (const s of spans) {
    out += esc(text.slice(last, s.start));
    const e = s.e;
    const cls = `ref k-${e.kind}${e.ambiguous ? ' amb' : ''}${e.missing ? ' miss' : ''}${e.dst_doc && e.dst_doc !== docOf(e.src) ? ' ext' : ''}`;
    const tip = `${KIND[e.kind] || e.kind} → ${e.dst_label || e.dst_doc_title || e.dst || e.dst_doc}${e.ambiguous ? ' (ambiguous 애매)' : ''}${e.missing ? ' (missing target 대상 없음)' : ''}`;
    const href = e.dst ? `#/u/${encodeURIComponent(e.dst)}` : `#/d/${encodeURIComponent(e.dst_doc)}`;
    out += `<a class="${cls}" href="${href}" title="${esc(tip)}">${esc(text.slice(s.start, s.end))}</a>`;
    last = s.end;
  }
  return out + esc(text.slice(last));
}

// ---------------- state ----------------
const state = { docUid: null, docData: null, tab: localStorage.getItem('tab') || 'out' };

async function loadDoc(uid) {
  if (state.docUid === uid && state.docData) return state.docData;
  state.docUid = uid;
  state.docData = await call('doc', { uid });
  renderOutline();
  return state.docData;
}

function renderOutline(activeUid) {
  const left = $('#left');
  const d = state.docData;
  if (!d) { left.innerHTML = ''; return; }
  let html = `<div class="outline-head">${corpusBadge(d.doc.corpus)} ${dlink(d.doc.uid, d.doc.title, 'doc-title')}</div><div class="outline">`;
  let lastPath = '';
  for (const a of d.outline) {
    const p = a.path ? Object.values(a.path).join(' › ') : '';
    if (p && p !== lastPath) { html += `<div class="opath">${esc(p)}</div>`; lastPath = p; }
    const lbl = shortLabel(a.label, d.doc.title);
    html += `<a class="oitem${a.deleted ? ' deleted' : ''}" data-uid="${esc(a.uid)}" href="#/u/${encodeURIComponent(a.uid)}">`
      + `<span class="olbl">${esc(lbl)}</span>${a.title ? `<span class="otitle">${esc(a.title)}</span>` : ''}${a.cat ? catBadge(catInfo(a.cat, a.title), { short: true }) : ''}</a>`;
  }
  left.innerHTML = html + '</div>';
  highlightOutline(activeUid);
}

function highlightOutline(uid) {
  const art = articleOf(uid) || uid;
  for (const el of document.querySelectorAll('.oitem.active')) el.classList.remove('active');
  const el = art && document.querySelector(`.oitem[data-uid="${CSS.escape(art)}"]`);
  if (el) { el.classList.add('active'); el.scrollIntoView({ block: 'nearest' }); }
}

// ---------------- view: home ----------------
async function viewHome() {
  state.docUid = null; state.docData = null; renderOutline();
  const st = await call('status');
  $('#open-db').hidden = !!st.server;
  if (!st.db) {
    $('#center').innerHTML = `<div class="home"><h1>Lawlean Viewer</h1>
      <p>No index is open. Build one from the pipeline output first:<br><span class="muted">열린 색인이 없습니다. 먼저 파이프라인 출력에서 색인을 만드세요.</span></p>
      <pre>python viewer/indexer/build_index.py --out out</pre>
      <p>Then open <code>out/viewer.sqlite</code> with <b>File › Open Index…</b><br><span class="muted">그다음 파일 › 색인 열기… 로 여세요.</span></p></div>`;
    $('#right').innerHTML = '';
    return;
  }
  const m = await call('meta');
  $('#center').innerHTML = `<div class="home"><h1>Lawlean Viewer</h1>
    <p class="muted">Index ${esc(st.db)} · built ${esc(m.built_at)} · source ${esc(m.source)}</p>
    <div class="stats">
      <div><b>${fmt(m.n_docs)}</b><span>documents 문서</span></div><div><b>${fmt(m.n_units)}</b><span>units 단위</span></div>
      <div><b>${fmt(m.n_edges)}</b><span>edges 간선</span></div><div><b>${fmt(m.n_terms)}</b><span>defined terms 정의어</span></div>
      <div><b>${fmt(m.n_llm)}</b><span>LLM results</span></div></div>
    <h3>Search examples · 검색 예</h3>
    <ul class="examples">
      <li><a href="#/s/${encodeURIComponent('개인정보 보호법 제15조제1항')}">개인정보 보호법 제15조제1항</a> — jump by citation (조문 표기로 바로 이동)</li>
      <li><a href="#/s/${encodeURIComponent('민법')}">민법</a> — title search (제목 검색)</li>
      <li><a href="#/s/${encodeURIComponent('정당한 사유')}">정당한 사유</a> — full-text search (본문 검색; ${m.fts && m.fts.length ? esc(m.fts.map((c) => CORPUS[c] || c).join(', ')) : 'not indexed'})</li>
      <li><a href="#/u/L011357.A15.P1">L011357.A15.P1</a> — unit ID (단위 ID)</li>
    </ul>
    <h3>Reading the text · 본문 읽는 법</h3>
    <p class="muted">In article text, <span class="ref k-ref">blue underline</span> = extracted reference, <span class="ref k-ref ext">bold</span> = another law, <span class="ref k-delegation">dashed purple</span> = delegation, <span class="ref k-ref amb">orange</span> = ambiguous, <span class="ref k-ref miss">red</span> = target missing. Click any unit to see its references, incoming references, defined terms and Lean on the right.</p>
    <p class="muted">본문의 파란 밑줄은 추출된 참조, 굵은 것은 다른 법령, 보라 점선은 위임, 주황은 애매, 빨강은 대상 없음. 단위(항·호·목)를 누르면 오른쪽에 그 단위의 참조·피참조·정의어·Lean 이 나옵니다.</p>
    <p class="muted">Keys: <b>/</b> search · <b>Alt+←/→</b> back/forward · click an ID chip to copy it.</p>
    </div>`;
  $('#right').innerHTML = '';
}

// ---------------- view: search ----------------
async function viewSearch(q) {
  $('#q').value = q;
  const r = await call('search', { q, corpus: $('#corpus').value, limit: 100 });
  let html = `<div class="page"><h2>Search · 검색: ${esc(q)}</h2>`;
  const go = r.direct || r.citation;
  if (go) html += `<div class="card hit">→ ${anyLink(go.uid, go.label)} ${go.exact === false ? badge('closest existing unit', 'warn') : ''}</div>`;
  html += `<h3>Documents ${fmt(r.docsTotal)}${r.docsTotal > r.docs.length ? ` (first ${r.docs.length})` : ''}</h3><ul class="list">`;
  for (const d of r.docs) html += `<li>${corpusBadge(d.corpus)} ${dlink(d.uid, d.title)} <span class="muted">${esc([d.kind, d.status, d.effective, d.issuer].filter(Boolean).join(' · '))}</span></li>`;
  html += '</ul>';
  if (r.textSearch) {
    html += `<h3>Text matches ${r.units.length}${r.units.length >= 100 ? '+' : ''}</h3>`;
    if (q.replace(/\s/g, '').length < 3) html += '<p class="muted">Full-text search needs 3+ characters (본문 검색은 세 글자 이상).</p>';
    html += '<ul class="list">';
    for (const u of r.units) html += `<li>${corpusBadge(u.corpus)} ${link(u.uid, u.label)} ${u.title ? `<span class="muted">(${esc(u.title)})</span>` : ''}<div class="snip">${hl(u.text, q)}</div></li>`;
    html += '</ul>';
  }
  $('#center').innerHTML = html + '</div>';
}

function hl(text, q) {
  const t = esc(text);
  const k = esc(q.trim());
  return k ? t.split(k).join(`<mark>${k}</mark>`) : t;
}

// ---------------- view: document ----------------
async function viewDoc(uid) {
  const d = await loadDoc(uid);
  if (!d) { $('#center').innerHTML = `<div class="page"><h2>No such document: ${esc(uid)}</h2></div>`; $('#right').innerHTML = ''; return; }
  highlightOutline(null);
  const doc = d.doc;
  const ex = doc.extra || {};
  const metaRows = [
    ['ID', doc.uid], ['Type 종류', doc.kind], ['Status 상태', doc.status], ['Effective/decided 시행·선고', doc.effective], ['Issuer 기관', doc.issuer],
    ['법령MST', ex.mst], ['Promulgated 공포', ex.promulgated], ['Case no. 사건번호', ex.case_no], ['Source 원본', ex.file],
  ].filter((r) => r[1] != null && r[1] !== '');
  let html = `<div class="page"><h2>${corpusBadge(doc.corpus)} ${esc(doc.title)}</h2>
    <table class="kv">${metaRows.map(([k, v]) => `<tr><th>${k}</th><td>${esc(v)}</td></tr>`).join('')}</table>`;
  if (d.parent || d.children.length) {
    html += '<h3>Parent / subordinate · 상위·하위</h3><ul class="list">';
    if (d.parent) html += `<li>Parent 상위: ${dlink(d.parent.uid, d.parent.title)}</li>`;
    for (const c of d.children) html += `<li>Subordinate 하위: ${corpusBadge(c.corpus)} ${dlink(c.uid, c.title)} <span class="muted">${esc(c.kind || '')}</span></li>`;
    html += '</ul>';
  }
  html += `<h3>Relations · 관계도 <span class="muted">(edges to/from other documents; closer to the center = more)</span></h3><div id="ego" class="ego">Loading…</div>`;
  html += `<p class="muted">Internal references ${fmt(d.internal)} · incoming: ${d.incByCorpus.map((c) => `${CORPUS[c.corpus] || c.corpus || '?'} ${fmt(c.docs)} docs, ${fmt(c.n)} edges`).join('; ') || 'none'}</p>`;
  html += '<div class="cols"><div><h3>Documents this one cites · 가리키는 문서</h3>' + docTable(d.out) + '</div><div><h3>Documents citing this one · 가리켜지는 문서</h3>' + docTable(d.inc) + '</div></div>';
  if (d.terms.length) {
    html += `<h3>Defined terms · 정의어 ${d.terms.length}</h3><div class="terms">` +
      d.terms.map((t) => `<a class="term f-${esc(t.form)}" href="#/t/${encodeURIComponent(t.id)}" title="${esc(t.defined_in)} (${esc(t.form)})">${esc(t.term)}</a>`).join('') + '</div>';
  }
  if (d.conflictCounts.length) {
    html += `<h3>Conflicts · 충돌 후보</h3><p>${d.conflictCounts.map((c) => `<a href="#/c/doc=${encodeURIComponent(doc.uid)}&bucket=${encodeURIComponent(c.bucket)}">${bucketBadge(c.bucket)} ${fmt(c.n)}</a>`).join(' ')}</p>`;
  }
  if (d.notes.length) html += `<h3>Document-level notes · 문서 단위 주석</h3>` + notesHtml(d.notes, doc.uid);
  if (d.llm.length || d.lean) {
    html += '<h3>LLM / Lean progress</h3><ul class="list">' + d.llm.map((l) => `<li>${esc(l.task)}: ok ${fmt(l.ok)} / ${fmt(l.n)}</li>`).join('');
    if (d.lean) html += `<li>Lean file ${esc(d.lean.path)} · errors ${(d.lean.errors?.errors || []).filter((e) => e.level === 'error').length}</li>`;
    html += '</ul>';
  }
  $('#center').innerHTML = html + '</div>';
  $('#right').innerHTML = `<div class="panel-hint">Pick an article on the left. (왼쪽에서 조문을 고르세요.)</div>`;
  const g = await call('egoGraph', { uid, max: 36 });
  if (state.docUid === uid) $('#ego').innerHTML = egoSvg(g);
}

function docTable(rows) {
  if (!rows.length) return '<p class="muted">none</p>';
  const agg = new Map();
  for (const r of rows) {
    const a = agg.get(r.uid) || { ...r, kinds: {}, n: 0 };
    a.kinds[r.kind] = (a.kinds[r.kind] || 0) + r.n; a.n += r.n;
    agg.set(r.uid, a);
  }
  const list = [...agg.values()].sort((a, b) => b.n - a.n).slice(0, 200);
  return '<table class="grid"><tr><th>Document</th><th>Edges</th><th>Kinds</th></tr>' + list.map((r) =>
    `<tr><td>${corpusBadge(r.corpus)} ${dlink(r.uid, r.title || r.uid)}</td><td class="num">${fmt(r.n)}</td>` +
    `<td>${Object.entries(r.kinds).map(([k, n]) => `${KIND[k] || k} ${fmt(n)}`).join(', ')}</td></tr>`).join('') + '</table>';
}

function egoSvg(g) {
  if (!g || !g.nodes.length) return '<p class="muted">No links to other documents</p>';
  const W = 820, H = 480, cx = W / 2, cy = H / 2;
  const maxN = Math.max(...g.nodes.map((n) => n.in + n.out));
  const color = { law: '#2b6cb0', admrule: '#2f855a', ordinance: '#b7791f', precedent: '#9b2c2c', version: '#718096' };
  let edges = '', nodes = '';
  g.nodes.forEach((n, i) => {
    const ang = (i / g.nodes.length) * Math.PI * 2 - Math.PI / 2;
    const w = (n.in + n.out) / maxN;
    const r = 0.62 + (1 - w) * 0.38;  // more edges = closer to the center
    const x = cx + Math.cos(ang) * r * 255, y = cy + Math.sin(ang) * r * 185;
    const dir = n.in && n.out ? 'both' : n.out ? 'out' : 'in';
    edges += `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" class="e-${dir}" stroke-width="${1 + 5 * Math.sqrt(w)}"><title>${esc(n.title)}: out ${n.out}, in ${n.in}</title></line>`;
    const t = n.title.length > 16 ? n.title.slice(0, 15) + '…' : n.title;
    const anchor = Math.cos(ang) > 0.05 ? 'start' : Math.cos(ang) < -0.05 ? 'end' : 'middle';
    const dx = anchor === 'start' ? 8 : anchor === 'end' ? -8 : 0;
    nodes += `<a href="#/d/${encodeURIComponent(n.uid)}"><circle cx="${x}" cy="${y}" r="${4 + 6 * Math.sqrt(w)}" fill="${color[n.corpus] || '#888'}"><title>${esc(n.title)}\nout ${n.out} · in ${n.in}</title></circle>` +
      `<text x="${x + dx}" y="${y + (anchor === 'middle' ? (Math.sin(ang) > 0 ? 16 : -10) : 4)}" text-anchor="${anchor}">${esc(t)}</text></a>`;
  });
  const ct = g.center.title.length > 20 ? g.center.title.slice(0, 19) + '…' : g.center.title;
  return `<svg viewBox="0 0 ${W} ${H}" class="egosvg">${edges}${nodes}<circle cx="${cx}" cy="${cy}" r="12" fill="${color[g.center.corpus] || '#444'}"/>` +
    `<text x="${cx}" y="${cy + 28}" text-anchor="middle" class="center">${esc(ct)}</text></svg>` +
    `<div class="legend"><span class="lg-out">― cites</span> <span class="lg-in">― cited by</span> <span class="lg-both">― both</span> · top ${g.nodes.length} of ${fmt(g.total)} documents</div>`;
}

// ---------------- view: unit ----------------
async function viewUnit(uid) {
  const art = articleOf(uid);
  const [u, body] = await Promise.all([
    call('unit', { uid }),
    art && art !== uid ? call('unit', { uid: art }) : null,
  ]);
  if (!u) {
    // not a unit: may be a document
    if (!uid.includes('.')) return viewDoc(uid);
    $('#center').innerHTML = `<div class="page"><h2>No such unit: ${esc(uid)}</h2><p>${dlink(docOf(uid), 'Go to document')}</p></div>`;
    $('#right').innerHTML = '';
    return;
  }
  await loadDoc(u.unit.doc_uid);
  highlightOutline(uid);
  renderBody(body || u, uid);
  renderPanel(u);
}

function renderBody(b, selected) {
  $('#center').innerHTML = `<div class="page unitpage">${bodyHtml(b, selected)}</div>`;
  const sel = document.querySelector('#center .node.sel');
  if (sel) sel.scrollIntoView({ block: 'center' });
}

// Article text with inline reference links. Used by the unit view and the conflict view.
function bodyHtml(b, selected, { siblings = true } = {}) {
  const d = b.doc;
  const top = b.unit;
  const bySrc = new Map();
  for (const e of b.out) { if (!bySrc.has(e.src)) bySrc.set(e.src, []); bySrc.get(e.src).push(e); }
  const crumbs = [dlink(d.uid, d.title), ...b.ancestors.map((a) => link(a.uid, shortLabel(a.label, d.title)))];
  let html = `<div class="crumbs">${corpusBadge(d.corpus)} ${crumbs.join(' › ')}</div>`;
  html += `<div class="unit-head"><h2>${esc(shortLabel(top.label_ko, d.title))}${top.title ? ` <span class="utitle">(${esc(top.title)})</span>` : ''}</h2>`
    + `<code class="uid" title="click to copy">${esc(top.uid)}</code>${top.deleted ? badge('deleted 삭제', 'warn') : ''}`
    + (top.tags || []).map((t) => badge(t, 'tag')).join('') + articleCat(b) + '</div>';
  if (siblings && b.siblings) {
    html += `<div class="sib">${b.siblings.prev ? link(b.siblings.prev.uid, '◀ ' + shortLabel(b.siblings.prev.label, d.title)) : '<span></span>'}`
      + `${b.siblings.next ? link(b.siblings.next.uid, shortLabel(b.siblings.next.label, d.title) + ' ▶') : '<span></span>'}</div>`;
  }
  html += '<div class="body">';
  const depth0 = top.uid.split('.').length;
  const iv = irView(b);
  const normsAt = new Map(), partAt = new Map();
  if (iv) {
    for (const n of iv.r.norms) if (n.source) { if (!normsAt.has(n.source)) normsAt.set(n.source, []); normsAt.get(n.source).push(n); }
    for (const p of iv.parts) for (const u of p.units) partAt.set(u, p);
  }
  const nchips = (uid) => (normsAt.get(uid) || []).map((n) => {
    const ax = normAxes(n);
    const tip = `${n.slot} ${n.kind}${ax ? `\nrole 역할: ${roleLabel(ax.role)}${ax.roleAmb ? ' (ambiguous 애매)' : ''}\naddressee 수범자: ${ax.to.join(', ')} [${ax.toClass}]\nobject 대상: ${ax.obj} [${ax.objClass}]` : ''}\n${n.action?.text || ''}`;
    const m = ax && ROLES[ax.role];
    return `<span class="nchip${ax?.roleAmb ? ' amb' : ''}" style="${m ? `color:${m[2]};border-color:${m[2]}` : ''}" title="${esc(tip)}">${esc(n.slot || '')} ${esc(m ? m[1] : n.kind || '')}${ax?.roleAmb ? '?' : ''}</span>`;
  }).join('');
  for (const n of b.tree) {
    const depth = n.uid.split('.').length - depth0;
    const isTop = n.uid === top.uid;
    const text = (isTop ? '' : '') + linkify(n.text, bySrc.get(n.uid) || []);
    if (isTop && !n.text) continue;
    html += `<div class="node d${Math.min(depth, 4)}${n.uid === selected ? ' sel' : ''}${n.deleted ? ' deleted' : ''}" data-uid="${esc(n.uid)}">`
      + (isTop ? '' : `<span class="mk">${esc(mark(n.uid))}</span>`) + `<span class="tx">${text}${partAt.has(n.uid) ? ' ' + catBadge(partAt.get(n.uid).info, { short: true }) : ''}${nchips(n.uid)}</span></div>`;
  }
  html += '</div>';
  if (top.kind === 'holding' || top.kind === 'summary') html += `<p class="muted">${dlink(d.uid, 'Whole precedent')}</p>`;
  return html;
}

const TABS = [
  ['out', 'Refs', '참조: 이 단위가 가리키는 곳'], ['in', 'Cited by', '피참조: 이 단위를 가리키는 곳'], ['terms', 'Terms', '정의어'], ['lean', 'Lean', 'Lean 코드'], ['llm', 'IR', 'IR·분류 (LLM)'], ['legal', 'Legal', '법적 주석: 충돌·준용·간주/추정·기간·경과규정·위헌·개정 누락'], ['ana', 'Analyses', '분석 결과·불확정 개념'],
];

function renderPanel(u) {
  const outRefs = u.out;
  const counts = {
    out: outRefs.length, in: u.incTotal, terms: u.termsUsed.length + u.termsDefined.length + new Set(u.implicit.map((x) => x.term)).size,
    lean: u.llm.some((l) => l.task === 'lean' && l.ok) || u.lean ? '●' : 0,
    llm: u.llm.filter((l) => l.task !== 'lean').length,
    legal: u.analyses.filter(isLegal).length + u.conflicts.length,
    ana: u.analyses.filter((a) => !isLegal(a)).length + u.openTexture.length,
  };
  let html = `<div class="ptitle">${esc(shortLabel(u.unit.label_ko, u.doc.title))} <code>${esc(u.unit.uid)}</code></div><div class="tabs">`;
  for (const [k, name, ko] of TABS) html += `<button data-tab="${k}" title="${ko}" class="${state.tab === k ? 'on' : ''}">${name}${counts[k] ? ` <small>${typeof counts[k] === 'number' ? fmt(counts[k]) : counts[k]}</small>` : ''}</button>`;
  html += '</div><div class="tabbody">';
  const T = state.tab;
  if (T === 'out') html += panelOut(u);
  else if (T === 'in') html += panelIn(u);
  else if (T === 'terms') html += panelTerms(u);
  else if (T === 'lean') html += panelLean(u);
  else if (T === 'llm') html += panelLlm(u);
  else if (T === 'legal') html += panelLegal(u);
  else if (T === 'ana') html += panelAna(u);
  $('#right').innerHTML = html + '</div>';
  for (const b of document.querySelectorAll('.tabs button')) {
    b.onclick = () => { state.tab = b.dataset.tab; localStorage.setItem('tab', state.tab); renderPanel(u); };
  }
}

function panelOut(u) {
  if (!u.out.length) return '<p class="muted">No extracted references</p>';
  const groups = new Map();
  for (const e of u.out) {
    const key = e.dst_doc === u.unit.doc_uid ? 'Same document' : (e.dst_doc_title || (e.dst_doc ? e.dst_doc : 'Unresolved'));
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(e);
  }
  let html = '';
  for (const [g, es] of groups) {
    const first = es[0];
    html += `<div class="grp"><div class="gh">${g === 'Same document' || g === 'Unresolved' ? esc(g) : corpusBadge(first.dst_corpus) + ' ' + dlink(first.dst_doc, g)} <small>${es.length}</small></div>`;
    for (const e of es) {
      const tgt = e.dst ? link(e.dst, shortLabel(e.dst_label || e.dst, e.dst_doc_title)) : e.dst_doc ? dlink(e.dst_doc, e.dst_doc_title || e.dst_doc) : `<span class="miss">${esc(e.extra?.law_name || e.extra?.to || 'unresolved')}</span>`;
      html += `<div class="eitem"><div>${badge(KIND[e.kind] || e.kind, 'k-' + e.kind)} <span class="surf">“${esc(e.surface)}”</span> → ${tgt}`
        + `${e.ambiguous ? badge('ambiguous 애매', 'warn') : ''}${e.missing ? badge('missing 대상 없음', 'err') : ''}`
        + `${e.src !== u.unit.uid ? ` <span class="muted">(${esc(mark(e.src) || e.src.split('.').pop())})</span>` : ''}</div>`
        + (e.dst_text ? `<div class="snip">${esc(e.dst_text)}</div>` : '')
        + (e.kind === 'delegation' && e.extra?.candidates ? `<div class="snip">candidates: ${esc(JSON.stringify(e.extra.candidates))}</div>` : '')
        + `<div class="via">via ${esc(e.via || '')}</div></div>`;
    }
    html += '</div>';
  }
  return html;
}

function panelIn(u) {
  if (!u.inc.length) return '<p class="muted">Nothing references this unit</p>';
  let html = u.incTotal > u.inc.length ? `<p class="muted">showing ${fmt(u.inc.length)} of ${fmt(u.incTotal)}</p>` : '';
  const groups = new Map();
  for (const e of u.inc) {
    const key = e.src_doc;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(e);
  }
  for (const [docUid, es] of groups) {
    const f = es[0];
    const same = docUid === u.unit.doc_uid;
    html += `<details class="grp" ${groups.size <= 8 || same ? 'open' : ''}><summary class="gh">${corpusBadge(f.src_corpus)} ${same ? 'Same document' : dlink(docUid, f.src_doc_title || docUid)} <small>${es.length}</small></summary>`;
    for (const e of es.slice(0, 200)) {
      html += `<div class="eitem"><div>${badge(KIND[e.kind] || e.kind, 'k-' + e.kind)} ${link(e.src, shortLabel(e.src_label || e.src, f.src_doc_title))} <span class="surf">“${esc(e.surface)}”</span>`
        + `${e.dst !== u.unit.uid ? ` <span class="muted">→ ${esc(e.dst.split('.').slice(1).join('.'))}</span>` : ''}${e.ambiguous ? badge('ambiguous 애매', 'warn') : ''}</div>`
        + (e.src_text ? `<div class="snip">${esc(e.src_text)}</div>` : '') + '</div>';
    }
    html += '</details>';
  }
  return html;
}

function panelTerms(u) {
  let html = '';
  if (u.termsDefined.length) {
    html += '<h4>Terms defined here · 여기서 정의하는 용어</h4>';
    for (const t of u.termsDefined) html += `<div class="eitem"><a href="#/t/${encodeURIComponent(t.id)}" class="term f-${esc(t.form)}">${esc(t.term)}</a> ${badge(t.form)} ${badge('scope ' + (t.scope || '?'))}<div class="snip">${esc(t.definition_text || '')}</div></div>`;
  }
  if (u.termsUsed.length) {
    html += '<h4>Defined terms used · 쓰인 정의어</h4>';
    for (const t of u.termsUsed) html += `<div class="eitem"><a href="#/t/${encodeURIComponent(t.id)}" class="term f-${esc(t.form)}">${esc(t.term)}</a> <span class="muted">defined at ${link(t.defined_in, t.defined_in.split('.').slice(1).join('.'))}</span><div class="snip">${esc(t.definition_text || '(abbreviation or delegation fill · 약칭/위임 채움)')}</div></div>`;
  }
  if (u.implicit.length) {
    const byTerm = new Map();
    for (const x of u.implicit) { if (!byTerm.has(x.term)) byTerm.set(x.term, []); byTerm.get(x.term).push(x); }
    html += `<h4>Candidate definitions in other laws · 다른 법령의 정의 후보</h4>
      <p class="muted">Terms used here without a local definition, matched to definitions or rules in other laws by 03g. <b>Candidates, not references</b>: the IR step adopts or rejects them. (03g 후보이며 참조가 아님)</p>`;
    for (const [term, xs] of byTerm) {
      const units = [...new Set(xs.map((x) => x.unit))];
      const cands = new Map();
      for (const x of xs) if (!cands.has(x.target)) cands.set(x.target, x);
      html += `<div class="eitem cand"><span class="term cand">${esc(term)}</span> <span class="muted">in ${units.map((x) => esc(mark(x) || x.split('.').pop())).join(' ')}</span>`
        + [...cands.values()].map((c) => `<div>${badge(c.kind, 'cand')} ${badge('conf ' + c.conf)} ${link(c.target, `${c.law_title || c.target_doc} ${c.target.split('.').slice(1).join('.')}`, 'cand')}<div class="snip">${esc(c.title || '')}</div></div>`).join('')
        + '</div>';
    }
  }
  if (u.implicitInTotal) {
    html += `<h4>Candidate source for terms elsewhere · 다른 조문의 정의 후보로 쓰임 <small>${fmt(u.implicitInTotal)}</small></h4>`
      + u.implicitIn.map((x) => `<div class="eitem cand">${badge(x.kind, 'cand')} “${esc(x.term)}” ← ${link(x.unit, x.label || x.unit)} <span class="muted">conf ${x.conf}</span></div>`).join('')
      + (u.implicitInTotal > u.implicitIn.length ? `<p class="muted">showing ${u.implicitIn.length} of ${fmt(u.implicitInTotal)}</p>` : '');
  }
  return html || '<p class="muted">No defined terms</p>';
}

function panelLean(u) {
  const rec = u.llm.find((l) => l.task === 'lean');
  let html = `<p class="muted">LLM job key: <code>${esc(u.llmKey)}</code> (Lean is generated per article · 조문 단위)</p>`;
  if (u.lean) {
    html += `<h4>Compiled file <span class="muted">${esc(u.lean.path)}:${u.lean.startLine}</span></h4>`;
    if (u.lean.errors.length) html += '<ul class="errs">' + u.lean.errors.map((e) => `<li class="${e.level}">${e.line - u.lean.startLine + 1}:${e.col} ${esc(e.msg)}</li>`).join('') + '</ul>';
    else html += `<p>${badge('no errors in this section', 'ok')}</p>`;
    html += `<pre class="lean">${window.leanHighlight(u.lean.code)}</pre>`;
  }
  if (rec && rec.ok) {
    const r = rec.result || {};
    html += `<h4>LLM draft</h4><pre class="lean">${window.leanHighlight(r.lean_code || '')}</pre>`;
    if (r.primitives?.length) html += `<p><b>primitive</b> ${r.primitives.map((p) => badge(p)).join(' ')}</p>`;
    if (r.missing_names?.length) html += `<p><b>missing names</b> ${r.missing_names.map((p) => badge(p, 'warn')).join(' ')}</p>`;
    if (r.notes) html += `<p class="snip">${esc(r.notes)}</p>`;
  } else if (rec) html += `<p class="err">failed: ${esc(rec.error)}</p>`;
  if (!rec && !u.lean) html += '<p class="muted">No Lean yet. Run 04_llm_batch --task lean → 05_lean_check, then rebuild the index.</p>';
  return html;
}

// IR (v3): per-norm role / addressee / object, per-paragraph categories, role profile.
function irView(b) {
  const l = (b.llm || []).find((x) => x.task === 'ir' && x.ok && Array.isArray(x.result?.norms));
  if (!l) return null;
  const r = l.result, art = b.llmKey;
  const der = r.role_profile ? { role_profile: r.role_profile, category_parts: [] } : deriveCategories(art, r.norms);
  let parts = partsOf(r, art);
  if (!parts.length && der?.category_parts?.length) parts = partsOf({ category_parts: der.category_parts }, art);
  return { r, art, profile: der?.role_profile || null, parts };
}
function irAxesHtml(r, art) {
  const v = irView({ llm: [{ task: 'ir', ok: 1, result: r }], llmKey: art });
  let html = `<p>${r.norms.length} norms 규범${v.profile ? ` · role profile 역할 분포 ${profileHtml(v.profile)}` : ''}</p>`;
  if (v.parts.length) html += `<p>Paragraphs 항별 분류: ${v.parts.map((p) => `${p.units.map((u) => link(u, mark(u))).join(' ')} ${catBadge(p.info, { short: true })}`).join(' · ')}${v.parts.some((p) => p.derived) ? ' <span class="muted">(derived 집계)</span>' : ''}</p>`;
  const anyAx = r.norms.some((n) => n.role);
  html += `<table class="ntable"><tr><th>Slot</th><th>Unit</th><th>Kind 성격</th>${anyAx ? '<th>Role 역할</th><th>Addressee 수범자</th><th>Object 대상</th>' : '<th>Subject 주체</th>'}</tr>`;
  for (const n of r.norms) {
    const ax = normAxes(n);
    const ks = n.kind_score;
    const kind = `${esc(n.kind || '?')}${ks?.ambiguous ? ` <span class="cat-alt" title="kind ambiguous 애매">? ≈ ${esc(ks.alt || '')}</span>` : ''}`;
    html += `<tr title="${esc(n.action?.text || '')}"><td>${esc(n.slot || '')}</td><td>${n.source ? link(n.source, mark(n.source) || mark(art)) : ''}</td><td>${kind}</td>`
      + (anyAx ? `<td>${roleBadge(ax)}</td><td>${addresseeHtml(ax)}</td><td>${objectHtml(ax)}</td>` : `<td>${esc(n.subject?.text || '')}</td>`) + '</tr>';
  }
  return html + '</table>';
}

// Article category badge for the unit header (IR preferred over classify).
function articleCat(b) {
  const pick = (t) => (b.llm || []).find((l) => l.task === t && l.ok && l.result?.category);
  const l = pick('ir') || pick('classify');
  if (!l) return '';
  const art = b.tree?.find((x) => x.uid === b.llmKey);
  const v = irView(b);
  return ' ' + catBadge(catInfo(l.result, art?.title || b.unit.title)) + (v?.profile ? ` <span class="profile" title="role profile 역할 분포 (규범 수)">${profileHtml(v.profile)}</span>` : '');
}

function panelLlm(u) {
  const rest = u.llm.filter((l) => l.task !== 'lean');
  if (!rest.length) return `<p class="muted">No LLM results (key ${esc(u.llmKey)})</p>`;
  let html = '';
  for (const l of rest) {
    html += `<details class="grp" open><summary class="gh">${esc(l.task)} ${l.ok ? '' : badge('failed', 'err')}</summary>`;
    if (!l.ok) { html += `<p class="err">${esc(l.error)}</p></details>`; continue; }
    const r = l.result || {};
    if (r.category) html += `<p>Category 분류 ${catBadge(catInfo(r, u.unit.title))}${r.category_derived ? ' <span class="muted">derived from norm roles · 규범 역할에서 집계</span>' : ''}</p>`;
    if (l.task === 'classify') html += `<p>readiness ${esc(r.lean_readiness ?? '')} · confidence ${esc(r.confidence ?? '')}</p>`;
    if (l.task === 'ir' && Array.isArray(r.norms)) html += irAxesHtml(r, u.llmKey);
    html += `<pre class="json">${jsonHtml(r)}</pre></details>`;
  }
  return html;
}

// Pretty JSON; unit IDs inside become links.
function jsonHtml(v) {
  return esc(JSON.stringify(v, null, 1)).replace(/\b([LROJ][0-9A-Za-z_]+(?:@\d+)?(?:\.[A-Z]\d+(?:_\d+)?)+)\b/g, (m) => `<a href="#/u/${m}">${m}</a>`);
}

function panelAna(u) {
  let html = '';
  if (u.openTexture.length) {
    html += '<h4>Open-texture concepts · 불확정 개념</h4>';
    for (const o of u.openTexture) html += `<div class="eitem">${badge(o.category || '')} <b>${esc(o.phrase)}</b> <code>${esc(o.lean || '')}</code> ${o.unit !== u.unit.uid ? link(o.unit, mark(o.unit)) : ''}`
      + (o.precedents?.length ? `<div class="snip">precedents 판례: ${o.precedents.slice(0, 10).map((p) => link(p, p)).join(', ')}</div>` : '') + '</div>';
  }
  const rest = u.analyses.filter((a) => !isLegal(a));
  if (rest.length) {
    const byFile = new Map();
    for (const a of rest) { if (!byFile.has(a.file)) byFile.set(a.file, []); byFile.get(a.file).push(a); }
    for (const [f, rows] of byFile) {
      html += `<details class="grp" open><summary class="gh">${esc(f)} <small>${rows.length}</small></summary>`;
      for (const r of rows) html += `<div class="eitem"><span class="muted">${esc(r.col)}</span> ${Object.entries(r.row).map(([k, v]) => `<b>${esc(k)}</b> ${jsonHtml(v).replace(/^"|"$/g, '')}`).join(' · ')}</div>`;
      html += '</details>';
    }
  }
  return html || '<p class="muted">Not in any analysis output</p>';
}

// ---------------- legal / temporal annotations ----------------
const isLegal = (a) => a.file.startsWith('legal/') || a.file.startsWith('temporal/');
const LEGAL_TITLE = {
  'legal/mutatis.jsonl': 'Mutatis mutandis · 준용',
  'legal/deeming.jsonl': 'Deeming / presumption · 간주·추정',
  'legal/periods.jsonl': 'Periods · 기간',
  'legal/transitional.jsonl': 'Transitional rules · 경과규정 (부칙)',
  'legal/cc_decisions.jsonl': 'Constitutional Court · 위헌·헌법불합치',
  'legal/ultra_vires.csv': 'Delegation without basis · 위임 근거 없음',
  'legal/term_scope_conflicts.csv': 'Same term, different definition · 정의 충돌',
  'temporal/drift.csv': 'Amendment drift · 개정 누락',
};
const BUCKET = {
  needs_interpretation: ['Needs interpretation', '해석 필요', 'warn'],
  resolved: ['Resolved', '해소됨', 'ok'],
  rule_resolved_unreviewed: ['Rule-resolved, unreviewed', '규칙으로 해소·미검토', ''],
  needs_amendment: ['Needs amendment', '개정 필요', 'err'],
  formalization_or_extraction_error: ['Extraction / formalization error', '추출·형식화 오류', 'tag'],
};
const CKIND = {
  term_definition: 'term definition 정의', delegation_scope: 'delegation scope 위임 범위', amendment_drift: 'amendment drift 개정 누락',
  llm_issue: 'LLM issue', lean_conflict: 'Lean conflict',
};
const bucketBadge = (b, short = false) => {
  const x = BUCKET[b] || [b, '', ''];
  return `<span class="badge ${x[2]}" title="${esc(x[1])}">${esc(short ? x[0] : `${x[0]}${x[1] ? ' ' + x[1] : ''}`)}</span>`;
};
const uidLinks = (v) => (Array.isArray(v) ? v : String(v || '').split(/\s+/)).filter(Boolean).map((x) => anyLink(x, x)).join(' ');

function legalRow(file, row, self) {
  const r = row;
  const here = (uid) => (uid && uid !== self ? ' ' + anyLink(uid, uid.split('.').slice(1).join('.') || uid) : '');
  switch (file) {
    case 'legal/mutatis.jsonl':
      return `${here(r.src)} → ${uidLinks(r.targets)}${r.partial ? badge('partial 일부') : ''}`
        + (r.scope ? `<div class="snip">scope 범위: ${esc(r.scope)}</div>` : '')
        + (r.substitutions?.length ? '<div class="snip">' + r.substitutions.map((p) => `“${esc(p[0])}” → “${esc(p[1])}”`).join('<br>') + '</div>' : '');
    case 'legal/deeming.jsonl':
      return `${badge(r.kind === 'presumption' ? 'presumption 추정 (rebuttable)' : 'deeming 간주 (irrebuttable)', r.kind === 'presumption' ? '' : 'warn')}${here(r.src)}<div class="snip">${esc(r.sentence)}</div>`;
    case 'legal/periods.jsonl':
      return `<b>${esc(r.surface)}</b> ${r.amount != null ? badge(`${r.amount} ${r.unit} · ${r.phrase}`) : ''}${r.open_texture ? badge('open texture 불확정', 'warn') : ''}${here(r.src)}`;
    case 'legal/transitional.jsonl':
      return `<b>${esc(r.label || '')}</b> ${esc(r.title || '')} ${r.applies_old ? badge('old rule applies 종전 규정', 'warn') : badge('new rule applies 개정 규정')} <span class="muted">부칙 ${esc(r.buchik || '')}</span><div class="snip">${esc(r.phrase || r.text || '')}</div>`;
    case 'legal/cc_decisions.jsonl':
      return `${badge(r.kind || '', 'err')} decided ${esc(r.decided || '?')} ${esc(r.case_no || '')} · ${esc(r.part || '')}${r.legislative_action ? ` → ${esc(r.legislative_action)} ${esc(r.action_date || '')}` : ''}<div class="snip">${esc(r.raw || '')}</div>`;
    case 'temporal/drift.csv': {
      const V = {
        drift_src_not_updated: ['citing law never updated 정비 누락', 'err'],
        dangling_after_src_amend: ['still dangling after citing law was amended', 'warn'],
        never_existed_in_chain: ['target never existed in history 이력에 없음', 'tag'],
      };
      const v = String(r.verdict || '');
      const [label, cls] = V[v.split('|')[0]] || [v || '?', ''];
      return `${badge(label, cls)}${v.includes('ambiguous') ? badge('pre-1970 dates ambiguous', 'warn') : ''}${here(r.src)} <span class="surf">“${esc(r.surface)}”</span> → <span class="miss">${esc(r.target_missing)}</span> <span class="muted">(${esc(r.target_law || '')})</span>`
        + (r.removed_by_date ? `<div class="snip">removed 삭제 ${esc(r.removed_by_date)} ${esc(r.removed_by || '')}${r.last_version_with_target ? ` · last version with target ${esc(r.last_version_with_target)}` : ''} · citing law promulgated ${esc(r.src_promulgated || '?')}</div>` : '');
    }
    default:
      return Object.entries(r).map(([k, v]) => `<b>${esc(k)}</b> ${jsonHtml(v).replace(/^"|"$/g, '')}`).join(' · ');
  }
}

function conflictRow(c, self) {
  const other = c.a === self || (self && c.a.startsWith(self + '.')) ? ['b', c.b, c.b_law] : ['a', c.a, c.a_law];
  return `<div class="eitem"><a href="#/c/${esc(c.id)}"><b>${esc(c.id)}</b></a> ${bucketBadge(c.bucket)} ${badge(CKIND[c.kind] || c.kind)}`
    + `<div>${esc(c.why || '')}</div><div class="snip">vs ${esc(other[2] || '')} ${anyLink(other[1], other[1])} · resolution ${esc(c.resolution || '-')}${c.winner ? ` → ${anyLink(c.winner, c.winner)}` : ''} · LLM ${esc(c.llm_verdict || '-')}</div></div>`;
}

function notesHtml(rows, self) {
  const byFile = new Map();
  for (const a of rows) { if (!byFile.has(a.file)) byFile.set(a.file, []); byFile.get(a.file).push(a); }
  let html = '';
  for (const [f, list] of byFile) {
    html += `<details class="grp" open><summary class="gh">${esc(LEGAL_TITLE[f] || f)} <small>${list.length}</small></summary>`;
    for (const r of list) html += `<div class="eitem">${legalRow(f, r.row, self)}</div>`;
    html += '</details>';
  }
  return html;
}

function panelLegal(u) {
  let html = '';
  if (u.conflicts.length) html += `<h4>Conflicts · 충돌 <small>${u.conflicts.length}</small></h4>` + u.conflicts.map((c) => conflictRow(c, u.unit.uid)).join('');
  html += notesHtml(u.analyses.filter(isLegal), u.unit.uid);
  return html || '<p class="muted">No legal or temporal annotations. (03d_legal_checks / 03e_temporal / 06_conflicts output)</p>';
}

// ---------------- view: conflicts ----------------
async function viewConflicts(qs) {
  const p = new URLSearchParams(qs);
  const args = { bucket: p.get('bucket') || '', kind: p.get('kind') || '', q: p.get('q') || '', doc: p.get('doc') || '', limit: 300 };
  const r = await call('conflicts', args);
  if (!state.docData || args.doc !== state.docUid) { state.docUid = null; state.docData = null; renderOutline(); }
  const href = (k, v) => { const n = new URLSearchParams(p); if (v) n.set(k, v); else n.delete(k); return '#/c/' + n.toString(); };
  let html = `<div class="page wide"><h2>Conflicts · 충돌 후보</h2>`;
  if (!r.available) {
    $('#center').innerHTML = html + '<p class="muted">No conflict data in this index. Run <code>06_conflicts.py collect</code> and <code>report</code>, then rebuild the index.<br>충돌 자료가 없습니다.</p></div>';
    $('#right').innerHTML = ''; return;
  }
  html += `<p class="muted">Candidates found by the rule checks, resolved by lex superior → explicit override → lex specialis → lex posterior, then reviewed by the LLM. Open one to see both sides and their Lean.<br>규칙 점검으로 찾은 충돌 후보입니다. 상위법 → 명시적 우선 → 특별법 → 신법 순으로 해소하고 LLM 이 검토합니다. 항목을 열면 두 조문과 Lean 을 나란히 봅니다.</p>`;
  html += '<div class="facets"><span>Bucket:</span> ' + [`<a class="${!args.bucket ? 'on' : ''}" href="${href('bucket', '')}">all</a>`,
    ...r.buckets.map((b) => `<a class="${args.bucket === b.bucket ? 'on' : ''}" href="${href('bucket', b.bucket)}">${esc((BUCKET[b.bucket] || [b.bucket])[0])} ${fmt(b.n)}</a>`)].join(' ') + '</div>';
  html += '<div class="facets"><span>Kind:</span> ' + [`<a class="${!args.kind ? 'on' : ''}" href="${href('kind', '')}">all</a>`,
    ...r.kinds.map((k) => `<a class="${args.kind === k.kind ? 'on' : ''}" href="${href('kind', k.kind)}">${esc(CKIND[k.kind] || k.kind)} ${fmt(k.n)}</a>`)].join(' ') + '</div>';
  html += `<div class="facets"><span>Filter:</span> <input id="cq" value="${esc(args.q)}" placeholder="law title, unit ID, text"> ${args.doc ? `document ${dlink(args.doc, args.doc)} <a href="${href('doc', '')}">×</a>` : ''}</div>`;
  html += `<p class="muted">${fmt(r.total)} items${r.total > r.items.length ? ` (first ${r.items.length})` : ''}</p>`;
  html += '<table class="grid ctable"><tr><th>ID</th><th>Bucket</th><th>Kind</th><th>A</th><th>B</th><th>Why · 사유</th><th>Resolution</th><th>LLM</th></tr>' + r.items.map((c) =>
    `<tr><td><a href="#/c/${esc(c.id)}">${esc(c.id)}</a></td><td>${bucketBadge(c.bucket, true)}</td><td>${esc(CKIND[c.kind] || c.kind)}</td>`
    + `<td>${esc(c.a_law || '')}<br>${anyLink(c.a, c.a, 'mono')}</td><td>${esc(c.b_law || '')}<br>${anyLink(c.b, c.b, 'mono')}</td>`
    + `<td>${esc(c.why || '')}</td><td>${esc(c.resolution || '')}${c.winner ? `<br><span class="muted">→ ${c.winner === c.a ? 'A' : c.winner === c.b ? 'B' : esc(c.winner)}</span>` : ''}</td><td>${esc(c.llm_verdict || '')}</td></tr>`).join('') + '</table>';
  $('#center').innerHTML = html + '</div>';
  $('#right').innerHTML = '';
  const cq = $('#cq');
  cq.addEventListener('keydown', (e) => { if (e.key === 'Enter') location.hash = href('q', cq.value.trim()); });
}

function leanBlock(u) {
  if (!u) return '';
  const rec = u.llm.find((l) => l.task === 'lean' && l.ok);
  let html = '';
  if (u.lean) {
    html += `<div class="muted">${esc(u.lean.path)}:${u.lean.startLine} ${u.lean.errors.length ? badge(u.lean.errors.length + ' errors', 'err') : badge('no errors', 'ok')}</div>`;
    if (u.lean.errors.length) html += '<ul class="errs">' + u.lean.errors.map((e) => `<li class="${e.level}">${e.line - u.lean.startLine + 1}:${e.col} ${esc(e.msg)}</li>`).join('') + '</ul>';
    html += `<pre class="lean">${window.leanHighlight(u.lean.code)}</pre>`;
  } else if (rec) html += `<div class="muted">LLM draft (not compiled)</div><pre class="lean">${window.leanHighlight(rec.result?.lean_code || '')}</pre>`;
  return html || `<p class="muted">No Lean yet for ${esc(u.llmKey)}.</p>`;
}

async function viewConflict(id) {
  const r = await call('conflict', { id });
  if (!r) { $('#center').innerHTML = `<div class="page"><h2>No such conflict: ${esc(id)}</h2><p><a href="#/c/">All conflicts</a></p></div>`; $('#right').innerHTML = ''; return; }
  state.docUid = null; state.docData = null; renderOutline();
  const c = r.item;
  const nav = `<div class="sib">${r.neighbors.prev ? `<a href="#/c/${esc(r.neighbors.prev.id)}">◀ ${esc(r.neighbors.prev.id)}</a>` : '<span></span>'}<a href="#/c/">All conflicts · 목록</a>${r.neighbors.next ? `<a href="#/c/${esc(r.neighbors.next.id)}">${esc(r.neighbors.next.id)} ▶</a>` : '<span></span>'}</div>`;
  const kv = [
    ['Bucket 분류', bucketBadge(c.bucket)], ['Kind 종류', esc(CKIND[c.kind] || c.kind)], ['Why 사유', esc(c.why)],
    ['Rule resolution 규칙 해소', `${esc(c.rule_resolution || '-')}${c.rule_winner ? ' → ' + anyLink(c.rule_winner, c.rule_winner) : ''}`],
    ['LLM verdict', esc(c.llm_verdict || '-')], ['Final resolution 최종', `${esc(c.resolution || '-')}${c.winner ? ' → ' + anyLink(c.winner, c.winner) : ''}`],
    ['Confidence', esc(c.confidence ?? '')],
  ].filter((x) => x[1] !== '' && x[1] != null);
  let html = `<div class="page wide">${nav}<h2>${esc(c.id)} ${bucketBadge(c.bucket)}</h2><table class="kv">${kv.map(([k, v]) => `<tr><th>${k}</th><td>${v}</td></tr>`).join('')}</table>`;
  if (c.reasoning) html += `<h4>Reasoning · 판단 근거</h4><div class="card">${esc(c.reasoning)}</div>`;
  if (c.counterexample) html += `<h4>Counterexample · 반례 (both cannot hold)</h4><div class="card">${esc(c.counterexample)}</div>`;
  if (c.precedents) html += `<h4>Precedents · 관련 판례</h4><p>${uidLinks(c.precedents)}</p>`;
  html += '<div class="sides">';
  for (const [tag, s, law] of [['A', r.a, c.a_law], ['B', r.b, c.b_law]]) {
    html += `<div class="side"><div class="side-h"><b>${tag}</b> ${esc(law || '')} ${s ? anyLink(s.uid, s.uid, 'mono') : ''}${c.winner && s && c.winner === s.uid ? ' ' + badge('prevails 우선', 'ok') : ''}</div>`;
    if (!s || !s.body) html += `<p class="muted">Unit not in index${s ? ': ' + esc(s.uid) : ''}</p>`;
    else {
      if (!s.found) html += `<p class="muted">${esc(s.uid)} not found; showing the nearest article.</p>`;
      html += bodyHtml(s.body, s.uid, { siblings: false });
      html += `<h4>Lean</h4>${leanBlock(s.body)}`;
    }
    html += '</div>';
  }
  $('#center').innerHTML = html + '</div></div>';
  $('#right').innerHTML = '';
}

// ---------------- view: defined term ----------------
async function viewTerm(id) {
  const t = await call('term', { id });
  if (!t) { $('#center').innerHTML = `<div class="page"><h2>No such term: ${esc(id)}</h2></div>`; return; }
  await loadDoc(t.term.doc_uid);
  const d = state.docData.doc;
  let html = `<div class="page"><div class="crumbs">${dlink(d.uid, d.title)} › defined term 정의어</div><h2>“${esc(t.term.term)}”</h2>
    <p>${badge(t.term.form)} ${badge('scope ' + (t.term.scope || '?'))} defined at ${link(t.term.defined_in, t.term.defined_in)}</p>
    <div class="card">${esc(t.term.definition_text || '(no definition text: abbreviation or delegation fill · 약칭 또는 위임 채움)')}</div>
    <h3>Used in ${fmt(t.uses.length)}</h3><ul class="list cols3">${t.uses.map((x) => `<li>${link(x.uid, shortLabel(x.label || x.uid, d.title))}</li>`).join('')}</ul>`;
  if (t.same.length) {
    html += `<h3>Same term defined elsewhere · 다른 문서의 같은 이름 정의 ${t.same.length}</h3><ul class="list">` +
      t.same.map((s) => `<li>${dlink(s.doc_uid, s.title)} — <a href="#/t/${encodeURIComponent(s.id)}">definition</a><div class="snip">${esc((s.definition_text || '').slice(0, 200))}</div></li>`).join('') + '</ul>';
  }
  $('#center').innerHTML = html + '</div>';
  $('#right').innerHTML = '';
}

// ---------------- routing ----------------
async function route() {
  const h = decodeURIComponent(location.hash.slice(1) || '/');
  const [, kind, ...rest] = h.split('/');
  const arg = rest.join('/');
  $('#suggest').hidden = true;
  document.body.classList.toggle('full', kind === 'c');  // conflict views use the full width
  try {
    if (kind === 'u' && arg) await viewUnit(arg);
    else if (kind === 'd' && arg) await viewDoc(arg);
    else if (kind === 't' && arg) await viewTerm(arg);
    else if (kind === 's' && arg) await viewSearch(arg);
    else if (kind === 'c' && /^C\w+$/.test(arg)) await viewConflict(arg);
    else if (kind === 'c') await viewConflicts(arg);
    else await viewHome();
  } catch (e) {
    $('#center').innerHTML = `<div class="page"><h2>Error</h2><pre>${esc(e && e.stack || e)}</pre></div>`;
  }
}

// ---------------- search box (autocomplete) ----------------
let suggestTimer = null, suggestSeq = 0, suggestItems = [], suggestIdx = -1;
function renderSuggest(r) {
  const box = $('#suggest');
  suggestItems = [];
  const go = r.direct || r.citation;
  if (go) suggestItems.push({ href: go.uid.includes('.') ? `#/u/${go.uid}` : `#/d/${go.uid}`, html: `→ <b>${esc(go.label)}</b> <code>${esc(go.uid)}</code>` });
  for (const d of r.docs.slice(0, 10)) suggestItems.push({ href: `#/d/${d.uid}`, html: `${corpusBadge(d.corpus)} ${esc(d.title)} <span class="muted">${esc(d.kind || '')}</span>` });
  for (const u of r.units.slice(0, 6)) suggestItems.push({ href: `#/u/${u.uid}`, html: `${corpusBadge(u.corpus)} ${esc(u.label)} <div class="snip">${hl(u.text.slice(0, 120), r.q)}</div>` });
  suggestItems.push({ href: `#/s/${encodeURIComponent(r.q)}`, html: `<span class="muted">“${esc(r.q)}” all results ⏎</span>` });
  suggestIdx = go ? 0 : -1;
  box.innerHTML = suggestItems.map((it, i) => `<a href="${it.href}" class="sg${i === suggestIdx ? ' on' : ''}">${it.html}</a>`).join('');
  box.hidden = false;
}

function setupSearch() {
  const q = $('#q');
  q.addEventListener('input', () => {
    clearTimeout(suggestTimer);
    const v = q.value.trim();
    if (!v) { $('#suggest').hidden = true; return; }
    suggestTimer = setTimeout(async () => {
      const seq = ++suggestSeq;
      const r = await call('search', { q: v, corpus: $('#corpus').value, limit: 10 });
      if (seq === suggestSeq && q.value.trim() === v) renderSuggest(r);
    }, 140);
  });
  q.addEventListener('keydown', (e) => {
    const box = $('#suggest');
    if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
      if (box.hidden || !suggestItems.length) return;
      e.preventDefault();
      suggestIdx = (suggestIdx + (e.key === 'ArrowDown' ? 1 : -1) + suggestItems.length) % suggestItems.length;
      [...box.children].forEach((c, i) => c.classList.toggle('on', i === suggestIdx));
    } else if (e.key === 'Enter') {
      e.preventDefault();
      clearTimeout(suggestTimer);
      const v = q.value.trim();
      if (!v) return;
      location.hash = !box.hidden && suggestIdx >= 0 ? suggestItems[suggestIdx].href : `#/s/${encodeURIComponent(v)}`;
      box.hidden = true;
    } else if (e.key === 'Escape') box.hidden = true;
  });
  document.addEventListener('click', (e) => { if (!e.target.closest('.search-wrap')) $('#suggest').hidden = true; });
  document.addEventListener('keydown', (e) => {
    if (e.key === '/' && document.activeElement !== q) { e.preventDefault(); q.focus(); q.select(); }
  });
}

document.addEventListener('click', (e) => {
  const c = e.target.closest('code.uid');
  if (c) { navigator.clipboard?.writeText(c.textContent); c.classList.add('copied'); setTimeout(() => c.classList.remove('copied'), 700); return; }
  const n = e.target.closest('.node');
  if (n && !e.target.closest('a') && !window.getSelection().toString()) location.hash = `#/u/${n.dataset.uid}`;
});
$('#nav-back').onclick = () => history.back();
$('#nav-fwd').onclick = () => history.forward();
$('#open-db').onclick = () => call('openDb');
call('status').then((s) => { $('#open-db').hidden = !!s.server; });
window.addEventListener('hashchange', route);
setupSearch();
route();
