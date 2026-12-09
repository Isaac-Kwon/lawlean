// Lawlean 뷰어 화면. 프레임워크·빌드 없음. 데이터는 call(name, args) 하나로만 받는다
// (Electron: IPC, 웹 서버 모드: fetch /api/name).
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
const CORPUS = { law: '법령', admrule: '행정규칙', ordinance: '자치법규', precedent: '판례', version: '옛 판본' };
const KIND = { ref: '참조', delegation: '위임', mutatis: '준용', attachment: '별표', case: '판례' };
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

// 문서 제목을 뗀 짧은 표기: "개인정보 보호법 제15조제1항" → "제15조제1항" (같은 문서 안일 때)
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

// 본문 안의 참조 표현(surface)을 대상 링크로 바꾼다. edges 는 이 단위가 src 인 것만.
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
    const tip = `${KIND[e.kind] || e.kind} → ${e.dst_label || e.dst_doc_title || e.dst || e.dst_doc}${e.ambiguous ? ' (애매)' : ''}${e.missing ? ' (대상 없음)' : ''}`;
    const href = e.dst ? `#/u/${encodeURIComponent(e.dst)}` : `#/d/${encodeURIComponent(e.dst_doc)}`;
    out += `<a class="${cls}" href="${href}" title="${esc(tip)}">${esc(text.slice(s.start, s.end))}</a>`;
    last = s.end;
  }
  return out + esc(text.slice(last));
}

// ---------------- 상태 ----------------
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
      + `<span class="olbl">${esc(lbl)}</span>${a.title ? `<span class="otitle">${esc(a.title)}</span>` : ''}</a>`;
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

// ---------------- 화면: 시작 ----------------
async function viewHome() {
  state.docUid = null; state.docData = null; renderOutline();
  const st = await call('status');
  $('#open-db').hidden = !!st.server;
  if (!st.db) {
    $('#center').innerHTML = `<div class="home"><h1>Lawlean 뷰어</h1>
      <p>열린 색인이 없습니다. 먼저 파이프라인 출력에서 색인을 만드세요:</p>
      <pre>python viewer/indexer/build_index.py --out out</pre>
      <p>그다음 <b>파일 › 색인 열기…</b> 로 <code>out/viewer.sqlite</code> 를 여세요.</p></div>`;
    $('#right').innerHTML = '';
    return;
  }
  const m = await call('meta');
  $('#center').innerHTML = `<div class="home"><h1>Lawlean 뷰어</h1>
    <p class="muted">색인 ${esc(st.db)} · ${esc(m.built_at)} 생성 · 원본 ${esc(m.source)}</p>
    <div class="stats">
      <div><b>${fmt(m.n_docs)}</b><span>문서</span></div><div><b>${fmt(m.n_units)}</b><span>단위</span></div>
      <div><b>${fmt(m.n_edges)}</b><span>간선</span></div><div><b>${fmt(m.n_terms)}</b><span>정의어</span></div>
      <div><b>${fmt(m.n_llm)}</b><span>LLM 결과</span></div></div>
    <h3>검색 예</h3>
    <ul class="examples">
      <li><a href="#/s/${encodeURIComponent('개인정보 보호법 제15조제1항')}">개인정보 보호법 제15조제1항</a> — 조문 표기로 바로 이동</li>
      <li><a href="#/s/${encodeURIComponent('민법')}">민법</a> — 제목 검색</li>
      <li><a href="#/s/${encodeURIComponent('정당한 사유')}">정당한 사유</a> — 본문 검색 (${m.fts && m.fts.length ? esc(m.fts.map((c) => CORPUS[c] || c).join(', ')) : '색인 안 됨'})</li>
      <li><a href="#/u/L011357.A15.P1">L011357.A15.P1</a> — 단위 ID</li>
    </ul>
    <p class="muted">본문의 <span class="ref k-ref">파란 밑줄</span>은 추출된 참조, <span class="ref k-ref ext">굵은 것</span>은 다른 법령, <span class="ref k-ref amb">주황</span>은 애매, <span class="ref k-ref miss">빨강</span>은 대상 없음. 단위를 누르면 오른쪽에 그 단위의 참조·피참조·정의어·Lean 이 나옵니다.</p>
    </div>`;
  $('#right').innerHTML = '';
}

// ---------------- 화면: 검색 ----------------
async function viewSearch(q) {
  $('#q').value = q;
  const r = await call('search', { q, corpus: $('#corpus').value, limit: 100 });
  let html = `<div class="page"><h2>검색: ${esc(q)}</h2>`;
  const go = r.direct || r.citation;
  if (go) html += `<div class="card hit">→ ${anyLink(go.uid, go.label)} ${go.exact === false ? badge('가장 가까운 단위', 'warn') : ''}</div>`;
  html += `<h3>문서 ${fmt(r.docsTotal)}${r.docsTotal > r.docs.length ? ` (앞 ${r.docs.length})` : ''}</h3><ul class="list">`;
  for (const d of r.docs) html += `<li>${corpusBadge(d.corpus)} ${dlink(d.uid, d.title)} <span class="muted">${esc([d.kind, d.status, d.effective, d.issuer].filter(Boolean).join(' · '))}</span></li>`;
  html += '</ul>';
  if (r.textSearch) {
    html += `<h3>본문 ${r.units.length}${r.units.length >= 100 ? '+' : ''}</h3>`;
    if (q.replace(/\s/g, '').length < 3) html += '<p class="muted">본문 검색은 세 글자 이상부터.</p>';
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

// ---------------- 화면: 문서 ----------------
async function viewDoc(uid) {
  const d = await loadDoc(uid);
  if (!d) { $('#center').innerHTML = `<div class="page"><h2>없는 문서: ${esc(uid)}</h2></div>`; $('#right').innerHTML = ''; return; }
  highlightOutline(null);
  const doc = d.doc;
  const ex = doc.extra || {};
  const metaRows = [
    ['ID', doc.uid], ['종류', doc.kind], ['상태', doc.status], ['시행/선고', doc.effective], ['기관', doc.issuer],
    ['법령MST', ex.mst], ['공포', ex.promulgated], ['사건번호', ex.case_no], ['원본', ex.file],
  ].filter((r) => r[1] != null && r[1] !== '');
  let html = `<div class="page"><h2>${corpusBadge(doc.corpus)} ${esc(doc.title)}</h2>
    <table class="kv">${metaRows.map(([k, v]) => `<tr><th>${k}</th><td>${esc(v)}</td></tr>`).join('')}</table>`;
  if (d.parent || d.children.length) {
    html += '<h3>상위·하위</h3><ul class="list">';
    if (d.parent) html += `<li>상위: ${dlink(d.parent.uid, d.parent.title)}</li>`;
    for (const c of d.children) html += `<li>하위: ${corpusBadge(c.corpus)} ${dlink(c.uid, c.title)} <span class="muted">${esc(c.kind || '')}</span></li>`;
    html += '</ul>';
  }
  html += `<h3>관계도 <span class="muted">(다른 문서와의 간선 수, 가운데에 가까울수록 많음)</span></h3><div id="ego" class="ego">불러오는 중…</div>`;
  html += `<p class="muted">내부 참조 ${fmt(d.internal)}건 · 들어오는 쪽: ${d.incByCorpus.map((c) => `${CORPUS[c.corpus] || c.corpus || '?'} ${fmt(c.docs)}개 문서 ${fmt(c.n)}건`).join(', ') || '없음'}</p>`;
  html += '<div class="cols"><div><h3>이 문서가 가리키는 문서</h3>' + docTable(d.out) + '</div><div><h3>이 문서를 가리키는 문서</h3>' + docTable(d.inc) + '</div></div>';
  if (d.terms.length) {
    html += `<h3>정의어 ${d.terms.length}</h3><div class="terms">` +
      d.terms.map((t) => `<a class="term f-${esc(t.form)}" href="#/t/${encodeURIComponent(t.id)}" title="${esc(t.defined_in)} (${esc(t.form)})">${esc(t.term)}</a>`).join('') + '</div>';
  }
  if (d.llm.length || d.lean) {
    html += '<h3>LLM·Lean 진행</h3><ul class="list">' + d.llm.map((l) => `<li>${esc(l.task)}: 성공 ${fmt(l.ok)} / ${fmt(l.n)}</li>`).join('');
    if (d.lean) html += `<li>Lean 파일 ${esc(d.lean.path)} · 오류 ${(d.lean.errors?.errors || []).filter((e) => e.level === 'error').length}</li>`;
    html += '</ul>';
  }
  $('#center').innerHTML = html + '</div>';
  $('#right').innerHTML = `<div class="panel-hint">왼쪽에서 조문을 고르세요.</div>`;
  const g = await call('egoGraph', { uid, max: 36 });
  if (state.docUid === uid) $('#ego').innerHTML = egoSvg(g);
}

function docTable(rows) {
  if (!rows.length) return '<p class="muted">없음</p>';
  const agg = new Map();
  for (const r of rows) {
    const a = agg.get(r.uid) || { ...r, kinds: {}, n: 0 };
    a.kinds[r.kind] = (a.kinds[r.kind] || 0) + r.n; a.n += r.n;
    agg.set(r.uid, a);
  }
  const list = [...agg.values()].sort((a, b) => b.n - a.n).slice(0, 200);
  return '<table class="grid"><tr><th>문서</th><th>건수</th><th>종류</th></tr>' + list.map((r) =>
    `<tr><td>${corpusBadge(r.corpus)} ${dlink(r.uid, r.title || r.uid)}</td><td class="num">${fmt(r.n)}</td>` +
    `<td>${Object.entries(r.kinds).map(([k, n]) => `${KIND[k] || k} ${fmt(n)}`).join(', ')}</td></tr>`).join('') + '</table>';
}

function egoSvg(g) {
  if (!g || !g.nodes.length) return '<p class="muted">다른 문서와 연결 없음</p>';
  const W = 820, H = 480, cx = W / 2, cy = H / 2;
  const maxN = Math.max(...g.nodes.map((n) => n.in + n.out));
  const color = { law: '#2b6cb0', admrule: '#2f855a', ordinance: '#b7791f', precedent: '#9b2c2c', version: '#718096' };
  let edges = '', nodes = '';
  g.nodes.forEach((n, i) => {
    const ang = (i / g.nodes.length) * Math.PI * 2 - Math.PI / 2;
    const w = (n.in + n.out) / maxN;
    const r = 0.62 + (1 - w) * 0.38;  // 많이 연결될수록 안쪽
    const x = cx + Math.cos(ang) * r * 255, y = cy + Math.sin(ang) * r * 185;
    const dir = n.in && n.out ? 'both' : n.out ? 'out' : 'in';
    edges += `<line x1="${cx}" y1="${cy}" x2="${x}" y2="${y}" class="e-${dir}" stroke-width="${1 + 5 * Math.sqrt(w)}"><title>${esc(n.title)}: 나감 ${n.out}, 들어옴 ${n.in}</title></line>`;
    const t = n.title.length > 16 ? n.title.slice(0, 15) + '…' : n.title;
    const anchor = Math.cos(ang) > 0.05 ? 'start' : Math.cos(ang) < -0.05 ? 'end' : 'middle';
    const dx = anchor === 'start' ? 8 : anchor === 'end' ? -8 : 0;
    nodes += `<a href="#/d/${encodeURIComponent(n.uid)}"><circle cx="${x}" cy="${y}" r="${4 + 6 * Math.sqrt(w)}" fill="${color[n.corpus] || '#888'}"><title>${esc(n.title)}\n나감 ${n.out} · 들어옴 ${n.in}</title></circle>` +
      `<text x="${x + dx}" y="${y + (anchor === 'middle' ? (Math.sin(ang) > 0 ? 16 : -10) : 4)}" text-anchor="${anchor}">${esc(t)}</text></a>`;
  });
  const ct = g.center.title.length > 20 ? g.center.title.slice(0, 19) + '…' : g.center.title;
  return `<svg viewBox="0 0 ${W} ${H}" class="egosvg">${edges}${nodes}<circle cx="${cx}" cy="${cy}" r="12" fill="${color[g.center.corpus] || '#444'}"/>` +
    `<text x="${cx}" y="${cy + 28}" text-anchor="middle" class="center">${esc(ct)}</text></svg>` +
    `<div class="legend"><span class="lg-out">― 가리킴</span> <span class="lg-in">― 가리켜짐</span> <span class="lg-both">― 양쪽</span> · 상위 ${g.nodes.length} / ${fmt(g.total)}개 문서</div>`;
}

// ---------------- 화면: 단위 ----------------
async function viewUnit(uid) {
  const art = articleOf(uid);
  const [u, body] = await Promise.all([
    call('unit', { uid }),
    art && art !== uid ? call('unit', { uid: art }) : null,
  ]);
  if (!u) {
    // 단위가 아니면 문서일 수 있다
    if (!uid.includes('.')) return viewDoc(uid);
    $('#center').innerHTML = `<div class="page"><h2>없는 단위: ${esc(uid)}</h2><p>${dlink(docOf(uid), '문서로 가기')}</p></div>`;
    $('#right').innerHTML = '';
    return;
  }
  await loadDoc(u.unit.doc_uid);
  highlightOutline(uid);
  renderBody(body || u, uid);
  renderPanel(u);
}

function renderBody(b, selected) {
  const d = b.doc;
  const top = b.unit;
  const bySrc = new Map();
  for (const e of b.out) { if (!bySrc.has(e.src)) bySrc.set(e.src, []); bySrc.get(e.src).push(e); }
  const crumbs = [dlink(d.uid, d.title), ...b.ancestors.map((a) => link(a.uid, shortLabel(a.label, d.title)))];
  let html = `<div class="page unitpage"><div class="crumbs">${corpusBadge(d.corpus)} ${crumbs.join(' › ')}</div>`;
  html += `<div class="unit-head"><h2>${esc(shortLabel(top.label_ko, d.title))}${top.title ? ` <span class="utitle">(${esc(top.title)})</span>` : ''}</h2>`
    + `<code class="uid" title="눌러서 복사">${esc(top.uid)}</code>${top.deleted ? badge('삭제', 'warn') : ''}`
    + (top.tags || []).map((t) => badge(t, 'tag')).join('') + '</div>';
  if (b.siblings) {
    html += `<div class="sib">${b.siblings.prev ? link(b.siblings.prev.uid, '◀ ' + shortLabel(b.siblings.prev.label, d.title)) : '<span></span>'}`
      + `${b.siblings.next ? link(b.siblings.next.uid, shortLabel(b.siblings.next.label, d.title) + ' ▶') : '<span></span>'}</div>`;
  }
  html += '<div class="body">';
  const depth0 = top.uid.split('.').length;
  for (const n of b.tree) {
    const depth = n.uid.split('.').length - depth0;
    const isTop = n.uid === top.uid;
    const text = (isTop ? '' : '') + linkify(n.text, bySrc.get(n.uid) || []);
    if (isTop && !n.text) continue;
    html += `<div class="node d${Math.min(depth, 4)}${n.uid === selected ? ' sel' : ''}${n.deleted ? ' deleted' : ''}" data-uid="${esc(n.uid)}">`
      + (isTop ? '' : `<span class="mk">${esc(mark(n.uid))}</span>`) + `<span class="tx">${text}</span></div>`;
  }
  html += '</div>';
  if (top.kind === 'holding' || top.kind === 'summary') html += `<p class="muted">${dlink(d.uid, '판례 전체 보기')}</p>`;
  $('#center').innerHTML = html + '</div>';
  const sel = document.querySelector('.node.sel');
  if (sel) sel.scrollIntoView({ block: 'center' });
}

const TABS = [
  ['out', '참조'], ['in', '피참조'], ['terms', '정의어'], ['lean', 'Lean'], ['llm', 'IR·분류'], ['ana', '분석'],
];

function renderPanel(u) {
  const outRefs = u.out;
  const counts = {
    out: outRefs.length, in: u.incTotal, terms: u.termsUsed.length + u.termsDefined.length,
    lean: u.llm.some((l) => l.task === 'lean' && l.ok) || u.lean ? '●' : 0,
    llm: u.llm.filter((l) => l.task !== 'lean').length, ana: u.analyses.length + u.openTexture.length,
  };
  let html = `<div class="ptitle">${esc(shortLabel(u.unit.label_ko, u.doc.title))} <code>${esc(u.unit.uid)}</code></div><div class="tabs">`;
  for (const [k, name] of TABS) html += `<button data-tab="${k}" class="${state.tab === k ? 'on' : ''}">${name}${counts[k] ? ` <small>${typeof counts[k] === 'number' ? fmt(counts[k]) : counts[k]}</small>` : ''}</button>`;
  html += '</div><div class="tabbody">';
  const T = state.tab;
  if (T === 'out') html += panelOut(u);
  else if (T === 'in') html += panelIn(u);
  else if (T === 'terms') html += panelTerms(u);
  else if (T === 'lean') html += panelLean(u);
  else if (T === 'llm') html += panelLlm(u);
  else if (T === 'ana') html += panelAna(u);
  $('#right').innerHTML = html + '</div>';
  for (const b of document.querySelectorAll('.tabs button')) {
    b.onclick = () => { state.tab = b.dataset.tab; localStorage.setItem('tab', state.tab); renderPanel(u); };
  }
}

function panelOut(u) {
  if (!u.out.length) return '<p class="muted">추출된 참조 없음</p>';
  const groups = new Map();
  for (const e of u.out) {
    const key = e.dst_doc === u.unit.doc_uid ? '같은 문서 안' : (e.dst_doc_title || (e.dst_doc ? e.dst_doc : '미해소'));
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(e);
  }
  let html = '';
  for (const [g, es] of groups) {
    const first = es[0];
    html += `<div class="grp"><div class="gh">${g === '같은 문서 안' || g === '미해소' ? esc(g) : corpusBadge(first.dst_corpus) + ' ' + dlink(first.dst_doc, g)} <small>${es.length}</small></div>`;
    for (const e of es) {
      const tgt = e.dst ? link(e.dst, shortLabel(e.dst_label || e.dst, e.dst_doc_title)) : e.dst_doc ? dlink(e.dst_doc, e.dst_doc_title || e.dst_doc) : `<span class="miss">${esc(e.extra?.law_name || e.extra?.to || '미해소')}</span>`;
      html += `<div class="eitem"><div>${badge(KIND[e.kind] || e.kind, 'k-' + e.kind)} <span class="surf">“${esc(e.surface)}”</span> → ${tgt}`
        + `${e.ambiguous ? badge('애매', 'warn') : ''}${e.missing ? badge('대상 없음', 'err') : ''}`
        + `${e.src !== u.unit.uid ? ` <span class="muted">(${esc(mark(e.src) || e.src.split('.').pop())})</span>` : ''}</div>`
        + (e.dst_text ? `<div class="snip">${esc(e.dst_text)}</div>` : '')
        + (e.kind === 'delegation' && e.extra?.candidates ? `<div class="snip">후보: ${esc(JSON.stringify(e.extra.candidates))}</div>` : '')
        + `<div class="via">via ${esc(e.via || '')}</div></div>`;
    }
    html += '</div>';
  }
  return html;
}

function panelIn(u) {
  if (!u.inc.length) return '<p class="muted">이 단위를 가리키는 참조 없음</p>';
  let html = u.incTotal > u.inc.length ? `<p class="muted">${fmt(u.incTotal)}건 중 ${fmt(u.inc.length)}건</p>` : '';
  const groups = new Map();
  for (const e of u.inc) {
    const key = e.src_doc;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(e);
  }
  for (const [docUid, es] of groups) {
    const f = es[0];
    const same = docUid === u.unit.doc_uid;
    html += `<details class="grp" ${groups.size <= 8 || same ? 'open' : ''}><summary class="gh">${corpusBadge(f.src_corpus)} ${same ? '같은 문서 안' : dlink(docUid, f.src_doc_title || docUid)} <small>${es.length}</small></summary>`;
    for (const e of es.slice(0, 200)) {
      html += `<div class="eitem"><div>${badge(KIND[e.kind] || e.kind, 'k-' + e.kind)} ${link(e.src, shortLabel(e.src_label || e.src, f.src_doc_title))} <span class="surf">“${esc(e.surface)}”</span>`
        + `${e.dst !== u.unit.uid ? ` <span class="muted">→ ${esc(e.dst.split('.').slice(1).join('.'))}</span>` : ''}${e.ambiguous ? badge('애매', 'warn') : ''}</div>`
        + (e.src_text ? `<div class="snip">${esc(e.src_text)}</div>` : '') + '</div>';
    }
    html += '</details>';
  }
  return html;
}

function panelTerms(u) {
  let html = '';
  if (u.termsDefined.length) {
    html += '<h4>여기서 정의하는 용어</h4>';
    for (const t of u.termsDefined) html += `<div class="eitem"><a href="#/t/${encodeURIComponent(t.id)}" class="term f-${esc(t.form)}">${esc(t.term)}</a> ${badge(t.form)} ${badge('범위 ' + (t.scope || '?'))}<div class="snip">${esc(t.definition_text || '')}</div></div>`;
  }
  if (u.termsUsed.length) {
    html += '<h4>쓰인 정의어</h4>';
    for (const t of u.termsUsed) html += `<div class="eitem"><a href="#/t/${encodeURIComponent(t.id)}" class="term f-${esc(t.form)}">${esc(t.term)}</a> <span class="muted">정의: ${link(t.defined_in, t.defined_in.split('.').slice(1).join('.'))}</span><div class="snip">${esc(t.definition_text || '(약칭/위임 채움)')}</div></div>`;
  }
  return html || '<p class="muted">정의어 없음</p>';
}

function panelLean(u) {
  const rec = u.llm.find((l) => l.task === 'lean');
  let html = `<p class="muted">LLM 작업 키: <code>${esc(u.llmKey)}</code> (Lean 은 조문 단위로 생성)</p>`;
  if (u.lean) {
    html += `<h4>컴파일된 파일 <span class="muted">${esc(u.lean.path)}:${u.lean.startLine}</span></h4>`;
    if (u.lean.errors.length) html += '<ul class="errs">' + u.lean.errors.map((e) => `<li class="${e.level}">${e.line - u.lean.startLine + 1}:${e.col} ${esc(e.msg)}</li>`).join('') + '</ul>';
    else html += `<p>${badge('이 구간 오류 없음', 'ok')}</p>`;
    html += `<pre class="lean">${window.leanHighlight(u.lean.code)}</pre>`;
  }
  if (rec && rec.ok) {
    const r = rec.result || {};
    html += `<h4>LLM 초안</h4><pre class="lean">${window.leanHighlight(r.lean_code || '')}</pre>`;
    if (r.primitives?.length) html += `<p><b>primitive</b> ${r.primitives.map((p) => badge(p)).join(' ')}</p>`;
    if (r.missing_names?.length) html += `<p><b>미해결 이름</b> ${r.missing_names.map((p) => badge(p, 'warn')).join(' ')}</p>`;
    if (r.notes) html += `<p class="snip">${esc(r.notes)}</p>`;
  } else if (rec) html += `<p class="err">실패: ${esc(rec.error)}</p>`;
  if (!rec && !u.lean) html += '<p class="muted">아직 Lean 결과 없음. (04_llm_batch --task lean → 05_lean_check 후 색인을 다시 만드세요)</p>';
  return html;
}

function panelLlm(u) {
  const rest = u.llm.filter((l) => l.task !== 'lean');
  if (!rest.length) return `<p class="muted">LLM 결과 없음 (키 ${esc(u.llmKey)})</p>`;
  let html = '';
  for (const l of rest) {
    html += `<details class="grp" open><summary class="gh">${esc(l.task)} ${l.ok ? '' : badge('실패', 'err')}</summary>`;
    if (!l.ok) { html += `<p class="err">${esc(l.error)}</p></details>`; continue; }
    const r = l.result || {};
    if (l.task === 'classify') html += `<p>${badge(r.category || '?')} 준비도 ${esc(r.lean_readiness ?? '')} · 확신 ${esc(r.confidence ?? '')}</p>`;
    if (l.task === 'ir' && Array.isArray(r.norms)) html += `<p>규범 ${r.norms.length}개: ${r.norms.map((n) => badge(n.kind || '?')).join(' ')}</p>`;
    html += `<pre class="json">${jsonHtml(r)}</pre></details>`;
  }
  return html;
}

// JSON 을 보기 좋게. 안에 나오는 단위 ID 는 링크로.
function jsonHtml(v) {
  return esc(JSON.stringify(v, null, 1)).replace(/\b([LROJ][0-9A-Za-z_]+(?:@\d+)?(?:\.[A-Z]\d+(?:_\d+)?)+)\b/g, (m) => `<a href="#/u/${m}">${m}</a>`);
}

function panelAna(u) {
  let html = '';
  if (u.openTexture.length) {
    html += '<h4>불확정 개념</h4>';
    for (const o of u.openTexture) html += `<div class="eitem">${badge(o.category || '')} <b>${esc(o.phrase)}</b> <code>${esc(o.lean || '')}</code> ${o.unit !== u.unit.uid ? link(o.unit, mark(o.unit)) : ''}`
      + (o.precedents?.length ? `<div class="snip">판례: ${o.precedents.slice(0, 10).map((p) => link(p, p)).join(', ')}</div>` : '') + '</div>';
  }
  if (u.analyses.length) {
    const byFile = new Map();
    for (const a of u.analyses) { if (!byFile.has(a.file)) byFile.set(a.file, []); byFile.get(a.file).push(a); }
    for (const [f, rows] of byFile) {
      html += `<details class="grp" open><summary class="gh">${esc(f)} <small>${rows.length}</small></summary>`;
      for (const r of rows) html += `<div class="eitem"><span class="muted">${esc(r.col)}</span> ${Object.entries(r.row).map(([k, v]) => `<b>${esc(k)}</b> ${jsonHtml(v).replace(/^"|"$/g, '')}`).join(' · ')}</div>`;
      html += '</details>';
    }
  }
  return html || '<p class="muted">분석 결과에 나오지 않음</p>';
}

// ---------------- 화면: 정의어 ----------------
async function viewTerm(id) {
  const t = await call('term', { id });
  if (!t) { $('#center').innerHTML = `<div class="page"><h2>없는 정의어: ${esc(id)}</h2></div>`; return; }
  await loadDoc(t.term.doc_uid);
  const d = state.docData.doc;
  let html = `<div class="page"><div class="crumbs">${dlink(d.uid, d.title)} › 정의어</div><h2>“${esc(t.term.term)}”</h2>
    <p>${badge(t.term.form)} ${badge('범위 ' + (t.term.scope || '?'))} 정의 위치 ${link(t.term.defined_in, t.term.defined_in)}</p>
    <div class="card">${esc(t.term.definition_text || '(정의문 없음: 약칭 또는 위임 채움)')}</div>
    <h3>쓰인 곳 ${fmt(t.uses.length)}</h3><ul class="list cols3">${t.uses.map((x) => `<li>${link(x.uid, shortLabel(x.label || x.uid, d.title))}</li>`).join('')}</ul>`;
  if (t.same.length) {
    html += `<h3>다른 문서의 같은 이름 정의 ${t.same.length}</h3><ul class="list">` +
      t.same.map((s) => `<li>${dlink(s.doc_uid, s.title)} — <a href="#/t/${encodeURIComponent(s.id)}">정의</a><div class="snip">${esc((s.definition_text || '').slice(0, 200))}</div></li>`).join('') + '</ul>';
  }
  $('#center').innerHTML = html + '</div>';
  $('#right').innerHTML = '';
}

// ---------------- 라우팅 ----------------
async function route() {
  const h = decodeURIComponent(location.hash.slice(1) || '/');
  const [, kind, ...rest] = h.split('/');
  const arg = rest.join('/');
  $('#suggest').hidden = true;
  try {
    if (kind === 'u' && arg) await viewUnit(arg);
    else if (kind === 'd' && arg) await viewDoc(arg);
    else if (kind === 't' && arg) await viewTerm(arg);
    else if (kind === 's' && arg) await viewSearch(arg);
    else await viewHome();
  } catch (e) {
    $('#center').innerHTML = `<div class="page"><h2>오류</h2><pre>${esc(e && e.stack || e)}</pre></div>`;
  }
}

// ---------------- 검색창 (자동완성) ----------------
let suggestTimer = null, suggestSeq = 0, suggestItems = [], suggestIdx = -1;
function renderSuggest(r) {
  const box = $('#suggest');
  suggestItems = [];
  const go = r.direct || r.citation;
  if (go) suggestItems.push({ href: go.uid.includes('.') ? `#/u/${go.uid}` : `#/d/${go.uid}`, html: `→ <b>${esc(go.label)}</b> <code>${esc(go.uid)}</code>` });
  for (const d of r.docs.slice(0, 10)) suggestItems.push({ href: `#/d/${d.uid}`, html: `${corpusBadge(d.corpus)} ${esc(d.title)} <span class="muted">${esc(d.kind || '')}</span>` });
  for (const u of r.units.slice(0, 6)) suggestItems.push({ href: `#/u/${u.uid}`, html: `${corpusBadge(u.corpus)} ${esc(u.label)} <div class="snip">${hl(u.text.slice(0, 120), r.q)}</div>` });
  suggestItems.push({ href: `#/s/${encodeURIComponent(r.q)}`, html: `<span class="muted">“${esc(r.q)}” 전체 결과 보기 ⏎</span>` });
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
