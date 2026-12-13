// SPDX-License-Identifier: Apache-2.0
// Quick check of the index and API (responses + timing): node src/selftest.js --db OUT/viewer.sqlite
'use strict';
const { openDb } = require('./core/db');
const { makeApi } = require('./core/api');
const i = process.argv.indexOf('--db');
const api = makeApi(openDb(i >= 0 ? process.argv[i + 1] : process.env.LAWLEAN_DB));
const t = (name, args, show) => {
  const t0 = performance.now();
  const r = api[name](args);
  console.log(`${name} ${JSON.stringify(args)}  ${(performance.now() - t0).toFixed(0)}ms  ${show ? show(r) : ''}`);
  return r;
};
t('meta', {}, (r) => JSON.stringify(r));
t('search', { q: '개인정보 보호법 제15조제1항제2호' }, (r) => JSON.stringify(r.citation));
t('search', { q: '민법 제14조의2' }, (r) => JSON.stringify(r.citation));
t('search', { q: '형법 283조' }, (r) => JSON.stringify(r.citation));
t('search', { q: '민법' }, (r) => r.docs.slice(0, 3).map((d) => d.title).join(' | '));
t('search', { q: '정당한 사유' }, (r) => `docs ${r.docsTotal}, units ${r.units.length}`);
t('doc', { uid: 'L011357' }, (r) => `outline ${r.outline.length}, out ${r.out.length}, in ${r.inc.length}, terms ${r.terms.length}`);
t('doc', { uid: 'L001706' }, (r) => `${r.doc.title} outline ${r.outline.length}, in ${r.inc.length}`);
t('unit', { uid: 'L011357.A15' }, (r) => `tree ${r.tree.length}, out ${r.out.length}, in ${r.incTotal}, termsUsed ${r.termsUsed.length}, llm ${r.llm.length}, lean ${!!r.lean}, ana ${r.analyses.length}, ot ${r.openTexture.length}`);
t('unit', { uid: 'L001706.A2' }, (r) => `in ${r.incTotal}`);
t('egoGraph', { uid: 'L001706' }, (r) => `nodes ${r.nodes.length}/${r.total}`);
t('term', { id: 'L011357#개인정보' }, (r) => `uses ${r.uses.length}, same ${r.same.length}`);
t('conflicts', {}, (r) => `total ${r.total}, buckets ${JSON.stringify(r.buckets)}`);
t('conflict', { id: 'C000001' }, (r) => r ? `${r.item.kind} A=${r.a && r.a.uid} B=${r.b && r.b.uid}` : 'none');
