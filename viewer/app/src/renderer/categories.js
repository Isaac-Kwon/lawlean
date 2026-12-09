// Article category v2 (role of the article; lawlean/categories.py, gold/category_v2.md).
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
  const AMBIG_MARGIN = 0.2, AMBIG_TOP = 0.5; // same as lawlean/irfmt.py
  const SUPERVISION = ['자료제출', '자료의 제출', '조사', '검사', '시정', '중지', '명령', '권고', '의견', '평가', '인증', '감독'];
  const SANCTION = ['벌칙', '양벌', '벌금', '징역'];

  // Port of lawlean/categories.py convert_v1 (best-effort v1 → v2).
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
    return { cat, v1, alt: sc?.alt || null, scores: sc?.scores || null, ambiguous: !!sc?.ambiguous };
  }

  const escC = (s) => String(s ?? '').replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const catLabel = (c) => (CAT_V2[c] ? `${CAT_V2[c][0]} ${CAT_V2[c][1]}` : c);

  // Badge HTML. opts.short → Korean label only (outline).
  function catBadge(info, opts = {}) {
    if (!info) return '';
    const m = CAT_V2[info.cat] || [info.cat, '', '#a0aec0'];
    const sc = info.scores ? ` ${info.scores[0].toFixed(2)}${info.alt ? ` / ${info.alt} ${info.scores[1].toFixed(2)}` : ''}` : '';
    const tip = [`category 분류: ${catLabel(info.cat)}`, info.scores ? `score${sc}` : '', info.ambiguous ? `ambiguous 애매 (runner-up 차순위: ${info.alt ? catLabel(info.alt) : '?'})` : '',
      info.v1 ? `converted from v1 "${info.v1}" (v1 값 자동 변환)` : ''].filter(Boolean).join('\n');
    const text = opts.short ? m[1] : `${m[0]} ${m[1]}`;
    let html = `<span class="badge cat${info.ambiguous ? ' amb' : ''}" style="color:${m[2]};border-color:${m[2]}" title="${escC(tip)}">${escC(text)}${info.ambiguous ? ' ?' : ''}</span>`;
    if (!opts.short && info.ambiguous && info.alt) html += ` <span class="cat-alt" title="runner-up 차순위">≈ ${escC(catLabel(info.alt))}</span>`;
    if (!opts.short && info.v1) html += ` <span class="cat-alt" title="stored v1 value, converted">(v1: ${escC(info.v1)})</span>`;
    return html;
  }

  Object.assign(g, { CAT_V2, convertV1, catInfo, catBadge, catLabel });
})(typeof window !== 'undefined' ? window : globalThis);
