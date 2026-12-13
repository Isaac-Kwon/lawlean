// SPDX-License-Identifier: Apache-2.0
// Article category v2 (role of the article; lawlean/llm/categories.py, gold/category_v2.md).
// A copy of CAT_V2 / convertV1 / catInfo also lives in viewer/review/index.html (standalone page): keep them in sync.
// [한국어] category = 조문의 역할. 규범의 성격은 norm 의 kind.
(function (g) {
  const CAT_V2 = {
    purpose: ['purpose', '목적', '#2b6cb0'],
    definition: ['definition', '정의', '#2c7a7b'],
    principle: ['principle', '원칙·책무', '#3182ce'],
    scope: ['scope', '적용범위', '#4a5568'],
    substantive: ['substantive', '실체', '#2f855a'],
    procedure: ['procedure', '절차', '#c05621'],
    organization: ['organization', '조직', '#6b46c1'],
    supervision: ['supervision', '감독', '#975a16'],
    sanction_criminal: ['criminal sanction', '벌칙', '#c53030'],
    sanction_admin: ['admin sanction', '과태료·과징금', '#b83280'],
    transitional: ['transitional', '경과조치', '#718096'],
    effective_date: ['effective date', '시행일', '#718096'],
    deleted: ['deleted', '삭제', '#a0aec0'],
    other: ['other', '그 밖', '#a0aec0'],
  };
  const AMBIG_MARGIN = 0.2, AMBIG_TOP = 0.5; // same as lawlean/llm/irfmt.py
  const SUPERVISION = ['자료제출', '자료의 제출', '조사', '검사', '시정', '중지', '명령', '권고', '의견', '평가', '인증', '감독'];
  const SANCTION = ['벌칙', '양벌', '벌금', '징역'];

  // Port of lawlean/llm/categories.py convert_v1 (best-effort v1 → v2).
  function convertV1(old, title = '') {
    if (CAT_V2[old] && old !== 'principle') return old;
    const t = title || '';
    if (['obligation', 'prohibition', 'permission', 'right', 'power', 'state_duty'].includes(old)) {
      if (old === 'power' && SUPERVISION.some((w) => t.includes(w))) return 'supervision';
      if (old === 'state_duty' && (t.includes('책무') || t.includes('노력'))) return 'principle';
      return 'substantive';
    }
    if (old === 'special_rule') return t.includes('적용') || t.includes('관계') ? 'scope' : 'substantive';
    if (['deeming', 'presumption', 'mutatis', 'delegation'].includes(old)) {
      return SANCTION.some((w) => t.includes(w)) || t.includes('의제') ? 'sanction_criminal' : 'substantive';
    }
    return CAT_V2[old] ? old : 'other';
  }

  // Normalise any stored shape: expanded ({category, category_score, category_v1}), compact ({category, cat2, cs})
  // or a v1 value. → {cat, v1, alt, scores, ambiguous} or null.
  function catInfo(r, title = '') {
    if (!r || !r.category) return null;
    let cat = r.category, v1 = r.category_v1 && r.category_v1 !== r.category ? r.category_v1 : null;
    if (!CAT_V2[cat]) { v1 = v1 || cat; cat = convertV1(cat, title); }
    let sc = r.category_score || null;
    if (!sc && Array.isArray(r.cs) && r.cs.length) {
      const s1 = +r.cs[0] || 0, s2 = +r.cs[1] || 0;
      sc = { scores: [s1, s2], ambiguous: s1 - s2 < AMBIG_MARGIN || s1 < AMBIG_TOP, alt: r.cat2 && r.cat2 !== cat ? r.cat2 : undefined };
    }
    return { cat, v1, alt: sc?.alt || null, scores: sc?.scores || null, ambiguous: !!sc?.ambiguous, derived: !!r.category_derived };
  }

  const escC = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const catLabel = (c) => (CAT_V2[c] ? `${CAT_V2[c][0]} ${CAT_V2[c][1]}` : c);

  // Badge HTML. opts.short → Korean label only (outline).
  function catBadge(info, opts = {}) {
    if (!info) return '';
    const m = CAT_V2[info.cat] || [info.cat, '', '#a0aec0'];
    const sc = info.scores ? ` ${info.scores[0].toFixed(2)}${info.alt ? ` / ${info.alt} ${info.scores[1].toFixed(2)}` : ''}` : '';
    const tip = [`category 분류: ${catLabel(info.cat)}`, info.scores ? `score${sc}` : '', info.ambiguous ? `ambiguous 애매 (runner-up 차순위: ${info.alt ? catLabel(info.alt) : '?'})` : '',
      info.v1 ? `converted from v1 "${info.v1}" (v1 값 자동 변환)` : '', info.derived ? 'derived from norm roles (규범 역할에서 집계)' : ''].filter(Boolean).join('\n');
    const text = opts.short ? m[1] : `${m[0]} ${m[1]}`;
    let html = `<span class="badge cat${info.ambiguous ? ' amb' : ''}" style="color:${m[2]};border-color:${m[2]}" title="${escC(tip)}">${escC(text)}${info.ambiguous ? ' ?' : ''}</span>`;
    if (!opts.short && info.ambiguous && info.alt) html += ` <span class="cat-alt" title="runner-up 차순위">≈ ${escC(catLabel(info.alt))}</span>`;
    if (!opts.short && info.v1) html += ` <span class="cat-alt" title="stored v1 value, converted">(v1: ${escC(info.v1)})</span>`;
    return html;
  }


  // ---------- v3 norm-level axes (gold/norm_axes.md; lawlean/llm/categories.py ROLES / TO_CLASSES / OBJ_CLASSES) ----------
  const ROLES = {
    purpose: ['purpose', '목적', '#2b6cb0'], principle: ['principle', '원칙·책무', '#3182ce'], definition: ['definition', '정의', '#2c7a7b'],
    scope: ['scope', '적용범위', '#4a5568'], establishment: ['establishment', '설치', '#553c9a'], composition: ['composition', '구성', '#6b46c1'],
    competence: ['competence', '권한·소관', '#805ad5'], conduct: ['conduct', '행위규범', '#2f855a'], entitlement: ['entitlement', '권리', '#38a169'],
    liability: ['liability', '배상·책임', '#276749'], procedure: ['procedure', '절차', '#c05621'], supervision: ['supervision', '감독', '#975a16'],
    sanction_criminal: ['criminal sanction', '벌칙', '#c53030'], sanction_admin: ['admin sanction', '과태료·과징금', '#b83280'],
    delegation: ['delegation', '위임', '#718096'], transitional: ['transitional', '경과조치', '#718096'], effective_date: ['effective date', '시행일', '#718096'],
    other: ['other', '그 밖', '#a0aec0'],
  };
  const TO_CLASSES = {
    state: '국가·지자체', agency: '행정기관·위원회', official: '공무원·위원 개인', court: '법원', constitutional: '헌법기관',
    designated: '지정 기관', private_entity: '사적 주체(사업자 측)', individual: '개인(권리 주체 측)', anyone: '누구든지',
    rulemaker: '하위법령 제정권자', mixed: '혼합', none: '수범자 없음',
  };
  const OBJ_CLASSES = {
    personal_data: '개인정보', record: '문서·계획·파일', body: '기관·직위', proceeding: '절차·사건', money: '금전',
    measure: '감독·집행 처분', right: '권리', rule: '법령·적용관계', act: '그 밖의 행위',
  };
  const ROLE_GROUP = { purpose: 'purpose', principle: 'principle', definition: 'definition', scope: 'scope',
    establishment: 'organization', composition: 'organization', competence: 'organization', conduct: 'substantive', entitlement: 'substantive',
    liability: 'substantive', procedure: 'procedure', supervision: 'supervision', sanction_criminal: 'sanction_criminal',
    sanction_admin: 'sanction_admin', transitional: 'transitional', effective_date: 'effective_date', other: 'other', delegation: null };
  const OBJ_GROUP = { proceeding: 'procedure', record: 'procedure', body: 'organization', money: 'sanction_admin', measure: 'supervision',
    rule: 'scope', personal_data: 'substantive', right: 'substantive', act: 'substantive' };

  const score = (label, alt, sc) => {
    // expanded {scores, ambiguous, alt} or compact (alt, [s1, s2]) → {alt, scores, ambiguous}
    if (sc && !Array.isArray(sc)) return { alt: sc.alt || null, scores: sc.scores || null, ambiguous: !!sc.ambiguous };
    if (Array.isArray(sc) && sc.length) {
      const s1 = +sc[0] || 0, s2 = +sc[1] || 0;
      return { alt: alt && alt !== label ? alt : null, scores: [s1, s2], ambiguous: s1 - s2 < AMBIG_MARGIN || s1 < AMBIG_TOP };
    }
    return { alt: alt && alt !== label ? alt : null, scores: null, ambiguous: false };
  };
  const list = (x) => (Array.isArray(x) ? x : x ? [x] : []);

  // One norm (compact or expanded) → axes, or null when it has no role.
  function normAxes(n) {
    if (!n || !n.role) return null;
    const rs = score(n.role, n.r2, n.role_score || n.rs);
    return { role: n.role, roleAlt: rs.alt, roleScores: rs.scores, roleAmb: rs.ambiguous,
      to: list(n.addressee ?? n.to), toAlt: list(n.addressee_alt ?? n.to2), toClass: n.addressee_class ?? n.to_class ?? '',
      obj: n.object ?? n.obj ?? '', objAlt: n.object_alt ?? n.obj2 ?? '', objClass: n.object_class ?? n.obj_class ?? '' };
  }

  // Port of categories.derive_categories (norm_axes.md §6). norms: [{role, object_class|obj_class, source}]
  function groupOf(norms) {
    const counted = norms.map((n) => ROLE_GROUP[n.role] === undefined ? 'other' : ROLE_GROUP[n.role]).filter(Boolean);
    if (!counted.length) { for (const n of norms) { const gg = OBJ_GROUP[n.object_class ?? n.obj_class]; if (gg) return gg; } return 'other'; }
    const cnt = (x) => counted.filter((y) => y === x).length;
    const best = Math.max(...counted.map(cnt));
    return counted.find((x) => cnt(x) === best);
  }
  function paragraphOf(uid, art) {
    const rest = uid.slice(art.length).replace(/^\./, ''); const first = rest ? rest.split('.')[0] : '';
    return first.startsWith('P') ? `${art}.${first}` : art;
  }
  function deriveCategories(art, norms, sourceOf = (n) => n.source) {
    const w = (norms || []).filter((n) => n && n.role);
    if (!w.length) return null;
    const paras = new Map(), profile = {};
    for (const n of w) {
      const p = paragraphOf(sourceOf(n) || art, art);
      if (!paras.has(p)) paras.set(p, []); paras.get(p).push(n);
      profile[n.role] = (profile[n.role] || 0) + 1;
    }
    const parts = [...paras].filter(([p]) => p !== art).map(([p, ns]) => ({ units: [p], category: groupOf(ns), derived: true }));
    return { category: groupOf(w), role_profile: profile, category_parts: parts.length > 1 ? parts : [] };
  }

  // Per-paragraph categories from a stored result: expanded category_parts or compact parts (short "P1" names).
  function partsOf(r, art) {
    const ps = r?.category_parts || r?.parts || [];
    return ps.filter((p) => p && p.category).map((p) => ({
      units: (p.units || []).map((u) => (u.startsWith(art) ? u : `${art}.${u}`)), derived: !!p.derived,
      info: { cat: CAT_V2[p.category] ? p.category : convertV1(p.category), ...(() => { const sc = score(p.category, p.cat2, p.category_score || p.cs); return { alt: sc.alt, scores: sc.scores, ambiguous: sc.ambiguous }; })(), v1: null } }));
  }

  const roleLabel = (r) => (ROLES[r] ? `${ROLES[r][0]} ${ROLES[r][1]}` : r);
  function roleBadge(ax, opts = {}) {
    if (!ax) return '';
    const m = ROLES[ax.role] || [ax.role, '', '#a0aec0'];
    const tip = [`role 역할: ${roleLabel(ax.role)}`, ax.roleScores ? `score ${ax.roleScores[0]}${ax.roleAlt ? ` / ${ax.roleAlt} ${ax.roleScores[1]}` : ''}` : '',
      ax.roleAmb ? `ambiguous 애매 (runner-up 차순위: ${ax.roleAlt ? roleLabel(ax.roleAlt) : '?'})` : ''].filter(Boolean).join('\n');
    let h = `<span class="badge cat${ax.roleAmb ? ' amb' : ''}" style="color:${m[2]};border-color:${m[2]}" title="${escC(tip)}">${escC(opts.short ? m[1] : `${m[0]} ${m[1]}`)}${ax.roleAmb ? ' ?' : ''}</span>`;
    if (!opts.short && ax.roleAmb && ax.roleAlt) h += ` <span class="cat-alt">≈ ${escC(roleLabel(ax.roleAlt))}</span>`;
    return h;
  }
  const clsLabel = (tbl, c) => (c ? `${c}${tbl[c] ? ' ' + tbl[c] : ''}` : '');
  // "개인정보처리자 · private_entity 사적 주체" (+ alt)
  function addresseeHtml(ax) {
    if (!ax) return '';
    const who = ax.to.length ? ax.to.join(', ') : '–';
    return `${escC(who)}${ax.toClass ? ` <span class="badge" title="addressee class 수범자 분류">${escC(clsLabel(TO_CLASSES, ax.toClass))}</span>` : ''}${ax.toAlt.length ? ` <span class="cat-alt" title="alternative reading 다른 해석">≈ ${escC(ax.toAlt.join(', '))}</span>` : ''}`;
  }
  function objectHtml(ax) {
    if (!ax) return '';
    return `${escC(ax.obj || '–')}${ax.objClass ? ` <span class="badge" title="object class 대상 분류">${escC(clsLabel(OBJ_CLASSES, ax.objClass))}</span>` : ''}${ax.objAlt ? ` <span class="cat-alt" title="alternative reading 다른 해석">≈ ${escC(ax.objAlt)}</span>` : ''}`;
  }
  // role profile: {role: n} → chips sorted by count
  function profileHtml(profile) {
    if (!profile) return '';
    return Object.entries(profile).sort((a, b) => b[1] - a[1]).map(([r, n]) => `${roleBadge({ role: r }, { short: true })}<small>×${n}</small>`).join(' ');
  }

  Object.assign(g, { CAT_V2, convertV1, catInfo, catBadge, catLabel, ROLES, TO_CLASSES, OBJ_CLASSES, normAxes, deriveCategories, partsOf, roleBadge, roleLabel, addresseeHtml, objectHtml, profileHtml, clsLabel });
})(typeof window !== 'undefined' ? window : globalThis);
