# SPDX-License-Identifier: Apache-2.0
"""XK6 step 2: typed quantity predicates in the emitted norms, where the statute and the translation agree.

`TypedEmitter` is the symbol emitter plus one check. When a symbol name carries a number that the statute text of its
unit also carries (`quantity.text_quantities`), and value, comparison word, relation to an event and base are the same
(`quantity.agree`), the atom becomes a typed predicate of lean/Lawlean/Quantity.lean: `lead` for "N일 전까지",
`shareIs` for a share of a base ("재적의원 3분의 2 이상", "반수 이상", "3할"), `span` for "N일 이내/이상" only when the text has the same period and comparison word (XK6d). Otherwise the atom is exactly what the plain emitter makes of
it. Units are never converted (1년 is not 12개월). Each decision is recorded on the use record (`agree`) and counted
(`agree_<reason>`), so the review tables show what was typed and why the rest was kept.
"""
from __future__ import annotations

from lawlean.lean import quantity as QT
from lawlean.lean.symir import Emitter, var_ident


class TypedEmitter(Emitter):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self._agreed: tuple | None = None
        self._span_why: str | None = None

    def _unit_text_quantities(self) -> list[dict]:
        """The quantities of the statute text of the owning unit (the nearest ancestor with a text when it has none)."""
        uid = self.owner_src or ""
        while uid and not self.texts.get(uid):
            uid = uid.rpartition(".")[0]
        return QT.text_quantities(self.texts[uid]) if uid else []

    def _span_text_ok(self, stem, v) -> bool:
        """XK6d: `Quantity.span` for 30일 이내 / 30일 이상 only when the unit's statute text has the same period with the
        same comparison word (same logic as `agree`); otherwise the plain atom stays. Counted as `agree_span` or
        `agree_span_<reason>`. No text: no change."""
        if not self.texts:
            return True
        facts = QT.span_facts(stem, v)
        if facts is None:
            return True
        tv, why = QT.agree(facts, self._unit_text_quantities())
        self.qcount["agree_span" if tv else "agree_span_" + why] += 1
        self._span_why = "span" if tv else "span_" + why
        return bool(tv)

    def _q_lean(self, stem, vals, args, name):
        self._agreed = None
        self._span_why = None
        if self.texts and len(vals) == 1 and vals[0]["t"] != "ref":
            facts = QT.atom_facts(stem, vals[0])
            money = facts.value["t"] == "money" and stem == QT.SLOT and facts.cmp
            if facts.rel or facts.base or money:   # only atoms that say more than a bare value can disagree on it
                tv, why = QT.agree(facts, self._unit_text_quantities())
                out = QT.typed_predicate(facts, tv, len(args), " ".join(map(var_ident, args))) if tv else None
                if tv and not out:
                    why = "no_predicate"
                self.qcount["agree_" + (out[1] if out else why)] += 1
                self._agreed = (out[1] if out else why, tv)
                if out:
                    return out
        return super()._q_lean(stem, vals, args, name)

    def _majority_atom(self, name, args):
        """과반수 of 재적/출석 (no digit in the name): `shareIs .gt base 1 2` where the statute text says the same."""
        facts = QT.majority_facts(name) if self.texts and len(args) == 2 else None
        if not facts:
            return None
        tv, why = QT.agree(facts, self._unit_text_quantities())
        argv = " ".join(map(var_ident, args))
        out = QT.typed_predicate(facts, tv, len(args), argv) if tv else None
        self.qcount["agree_" + (out[1] if out else why)] += 1
        if not out:
            return None
        v = self.vocab.get(name)
        rec = {"owner": self.owner, "src": self.owner_src, "name": name, "kind": v["kind"] if v else "undeclared",
               "arity": len(args), "status": "typed", "stem": name, "values": [facts.value], "how": "share",
               "agree": "share"}
        self.qcount["typed"] += 1
        self.qcount["typed_share"] += 1
        self.quses.append(rec)
        return out[0]

    def _quantity_atom(self, name, args):
        n = len(self.quses)
        if not any(ch.isdigit() for ch in name):
            return self._majority_atom(name, args)
        lean = super()._quantity_atom(name, args)
        if len(self.quses) > n and self._agreed:
            self.quses[-1]["agree"] = self._agreed[0]
        elif len(self.quses) > n and self._span_why:
            self.quses[-1]["agree"] = self._span_why
        self._span_why = None
        self._agreed = None
        return lean
