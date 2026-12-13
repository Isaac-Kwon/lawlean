// SPDX-License-Identifier: Apache-2.0
// Tiny Lean 4 syntax highlighter (no dependencies). For reading only, not a real parser.
'use strict';
(function () {
  const KW = new Set(('def theorem lemma structure inductive class instance namespace end open import example where fun λ let ' +
    'match with if then else by have show from at abbrev opaque axiom variable section noncomputable deriving ' +
    'Prop Type true false True False').split(' '));
  const esc = (s) => s.replace(/[&<>"]/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
  const TOKEN = /(\/-[\s\S]*?-\/)|(--[^\n]*)|("(?:[^"\\]|\\.)*")|(«[^»]*»)|([A-Za-z_][A-Za-z0-9_'.]*)|(\d+)|(:=|→|↔|∧|∨|¬|∀|∃|⟨|⟩|=>|<;>)/g;
  function highlight(code) {
    let out = '', last = 0, m;
    TOKEN.lastIndex = 0;
    while ((m = TOKEN.exec(code))) {
      out += esc(code.slice(last, m.index));
      const t = esc(m[0]);
      if (m[1] || m[2]) out += `<span class="lc">${t}</span>`;
      else if (m[3]) out += `<span class="ls">${t}</span>`;
      else if (m[4]) out += `<span class="lg">${t}</span>`;
      else if (m[5]) out += KW.has(m[5]) ? `<span class="lk">${t}</span>` : (/^[LROJ]\d/.test(m[5]) || /^[APIS]\d/.test(m[5]) ? `<span class="li">${t}</span>` : t);
      else if (m[6]) out += `<span class="ln">${t}</span>`;
      else out += `<span class="lo">${t}</span>`;
      last = TOKEN.lastIndex;
    }
    return out + esc(code.slice(last));
  }
  window.leanHighlight = highlight;
})();
