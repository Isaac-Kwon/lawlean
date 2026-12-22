# SPDX-License-Identifier: Apache-2.0
"""Join the term layer with the candidates of the holders survey (DESIGN section 5). Nothing is dropped.

Per candidate: resolve each holder to terms (anchors first, then the most specific scope: unit > law > family > all),
then 1. an open relation (disputed or unknown) whose scope holds at one side and whose ends match both sides gives
`open_relation`; 2. else, if every needed pair of terms has a known relation in the closure, `explained_by_relation`
(or `explained_inferred_provisional` when the relations used include an inferred one and the policy says so);
3. else `no_relation`, and the missing term pair goes to the worklist.

`explained_by_relation` says that the term relation the mismatch turns on is recorded and known, as written. It does not
say the narrower holder is intended and it does not validate the extraction of the holders (a row judged noise gets the tag
too). A relation is only used when the unit of at least one side lies inside its scope.

[한국어] 조사 후보(주체 변화)에 용어 관계를 붙인다. 어떤 후보도 버리지 않고 열을 더한다.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from itertools import product

from .closure import Closure, sd
from .load import Data
from .model import KNOWN, RANK, Scopes

COLUMNS = ["terms_a", "terms_b", "rel_outcome", "rel_status", "rel_effect", "rel_ids", "rel_why", "rel_queue", "sibling_outlier"]
EFFECT = {"subset": "narrower", "superset": "wider", "disjoint": "distinct", "overlap": "overlap", "equal": "same_class"}
OUTCOMES = ("explained_by_relation", "explained_inferred_provisional", "open_relation", "no_relation")


def lex_keys() -> dict[str, str]:
    """surface -> canonical of the holder survey's lexicon (read from lawlean.survey.holders)."""
    from lawlean.survey import holders
    return {k: v[0] for k, v in holders.LEX.items()}


class Judge:
    def __init__(self, data: Data, closure: Closure | None = None, lex: dict[str, str] | None = None) -> None:
        self.data, self.cl = data, closure or Closure(data)
        self.sc: Scopes = data.scopes
        self.lex = lex if lex is not None else lex_keys()
        self.terms = data.terms
        self.policy = data.policy
        self.keys = sorted(self.lex, key=len, reverse=True)
        self.anchors = {(a.unit_uid, a.surface): list(a.term_ids) for a in data.anchors}
        self.surface_lemma: dict[str, str] = {}
        for t in data.terms.values():          # a surface that a term lists names that term's lemma (no merge of 고용주 into 사업주)
            if t.kind == "lexeme":
                for s in t.surface:
                    if s in self.lex:
                        self.surface_lemma.setdefault(s, t.lemma)
        # Open relations stop an outcome: disputed rows, rows that need a relation and have none (type null), unknown treaty extensions.
        # An unknown subset record (the converse that is not known) records what is not known; it does not stop an outcome.
        self.open = [r for r in data.rels if r.status not in KNOWN and r.a is not None and r.b is not None
                     and (r.status == "disputed" or r.type in (None, "extended_by_treaty"))]
        self.treaty = [r for r in data.rels if r.type == "extended_by_treaty" and r.status in KNOWN]

    # ---------------------------------------------------------------- resolve
    def lexemes(self, surface: str) -> list[str]:
        out, s = [], surface
        for k in self.keys:
            if k in s:
                out.append(k)
                s = s.replace(k, " ")
        return out

    def resolve(self, uid: str, surface: str) -> list[str]:
        law = uid.split(".")[0]
        root = self.sc.root(law)
        out = []
        for lx in self.lexemes(surface):
            lemma = self.surface_lemma.get(lx) or self.lex[lx]
            hit = self.anchors.get((uid, lx)) or self.anchors.get((uid, lemma))
            if hit:
                out += hit
                continue
            can = (self.policy.get("default_sense") or {}).get(lemma, lemma)
            for cand in (f"{can}@{uid}", f"{can}@{law}", f"{can}@{root}", can):
                if cand in self.terms:
                    out.append(cand)
                    break
            else:
                out.append("?" + can)
        seen: list[str] = []
        for t in out:
            if t not in seen:
                seen.append(t)
        return seen

    # ---------------------------------------------------------------- open relations
    def open_hits(self, ua: str, ta: list[str], ub: str, tb: list[str], rels=None) -> list[str]:
        hits = []
        for r in (self.open if rels is None else rels):
            for u1, t1, t2 in ((ua, ta, tb), (ub, tb, ta)):
                for e1, e2 in ((r.a, r.b), (r.b, r.a)):
                    if self.sc.within(u1, r.scope) and any(x in self.terms and self.cl.is_equal(x, e1) for x in t1) \
                            and any(y in self.terms and self.cl.related(y, e2) for y in t2):
                        if not (e1 == r.b and r.type == "extended_by_treaty"):
                            hits.append(r.id)
        return sorted(set(hits))

    def usable(self, d, ua: str, ub: str) -> bool:
        """A derived relation counts when it holds at the unit of at least one side."""
        s = sd(d.path.scope)
        return self.sc.within(ua, s) or self.sc.within(ub, s)

    # ---------------------------------------------------------------- judge
    def judge(self, ua: str, sa: str, ub: str, sb: str, scope: str = "") -> dict:
        ta, tb = self.resolve(ua, sa), self.resolve(ub, sb)
        res = {"terms_a": " + ".join(ta), "terms_b": " + ".join(tb), "rel_status": "", "rel_effect": "", "rel_ids": "", "rel_why": "",
               "rel_queue": "yes", "sibling_outlier": "", "_missing": []}
        if any(t.startswith("?") for t in ta + tb):
            miss = [t for t in ta + tb if t.startswith("?")]
            return dict(res, rel_outcome="no_relation", rel_why="term not in the layer: " + ", ".join(miss), _missing=[("term", m[1:], "") for m in miss], _base="no_relation")
        oh = self.open_hits(ua, ta, ub, tb)
        tx = self.open_hits(ua, ta, ub, tb, self.treaty)        # treaty extensions of a known status (inferred): they mark the outcome, they do not open it
        if oh:
            st = sorted({r.status for r in self.data.rels if r.id in oh})
            return dict(res, rel_outcome="open_relation", rel_status="/".join(st), rel_ids="; ".join(oh), _base="open_relation")
        a_only = [x for x in ta if not any(self.cl.is_equal(x, y) for y in tb)]
        b_only = [y for y in tb if not any(self.cl.is_equal(x, y) for x in ta)]
        common = [x for x in ta if any(self.cl.is_equal(x, y) for y in tb)]
        used, effects, missing = [], [], []
        if not a_only and not b_only:
            for x in ta:
                for y in tb:
                    if self.cl.is_equal(x, y):
                        used += [(s.edge.id, s.edge.status) for s in self.cl.eq_path(x, y).steps]
            effects = ["same_class"]
        else:
            if a_only and b_only:
                pairs, pat = list(product(a_only, b_only)), ""
            else:
                pairs, pat = list(product(a_only or b_only, common)), "co_holder:"
            for x, y in pairs:
                d = self.cl.derive(x, y)
                if d is None:
                    missing.append(("pair", x, y))
                    continue
                if not self.usable(d, ua, ub):
                    missing.append(("scope", x, y))
                    continue
                used += [(s.edge.id, s.edge.status) for s in d.path.steps]
                effects.append(pat + EFFECT[d.type])
        if missing:
            why = "; ".join(f"{x} ? {y}" + (" (out of scope)" if k == "scope" else "") for k, x, y in missing)
            return dict(res, rel_outcome="no_relation", rel_why=why, _missing=missing, _base="no_relation")
        worst = max((RANK[s] for _, s in used), default=2)
        status = KNOWN[worst]
        ids: list[str] = []
        for i, _ in used:
            if i not in ids:
                ids.append(i)
        if tx:
            ids += [i for i in tx if i not in ids]
            effects.append("treaty_extension")
            status = KNOWN[max(worst, max(RANK[r.status] for r in self.treaty if r.id in tx))]
        effect = " ".join(sorted(set(effects)))
        provisional = status == "inferred" and self.policy.get("inferred_outcome", "provisional") == "provisional"
        queue = provisional and bool(self.policy.get("inferred_review_queue", True))
        outlier = ""
        if self.policy.get("sibling_outlier", "hint") == "hint" and status == "statutory" and scope in ("same_article", "same_unit") \
                and any(e in ("narrower", "wider") for e in effects):
            outlier = "candidate"
        return dict(res, rel_outcome="explained_inferred_provisional" if provisional else "explained_by_relation", rel_status=status,
                    rel_effect=effect, rel_ids="; ".join(ids), rel_queue="yes" if (queue or outlier) else "no", sibling_outlier=outlier,
                    _base="explained_by_relation")


def apply_rows(judge: Judge, rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """Rows with the new columns (every input column kept, order kept) and the missing term pairs (worklist rows)."""
    out, wl = [], defaultdict(lambda: {"n": 0, "examples": []})
    for r in rows:
        j = judge.judge(r["uid_a"], r["holder_a"], r["uid_b"], r["holder_b"], r.get("scope", ""))
        for k, a, b in j.pop("_missing"):
            e = wl[(k, a, b)]
            e["n"] += 1
            if len(e["examples"]) < 3:
                e["examples"].append(f"{r['uid_a']}|{r['uid_b']}")
        base = j.pop("_base")
        out.append({**r, **{c: j[c] for c in COLUMNS}, "_base": base})
    work = [{"kind": k, "term_a": a, "term_b": b, "candidates": v["n"], "examples": " ".join(v["examples"])} for (k, a, b), v in wl.items()]
    work.sort(key=lambda w: (-w["candidates"], w["term_a"], w["term_b"]))
    return out, work


def summarize(rows: list[dict], low: list[dict] | None = None) -> dict:
    """Counts of outcomes (and of the base outcome and status the outcome name folds together)."""
    key = lambda r: r["rel_outcome"] + ("/" + r["rel_status"] if r["rel_status"] else "")
    doc = {"candidates": dict(Counter(key(r) for r in rows)),
           "candidates_prototype_form": dict(Counter(r["_base"] + ("/" + r["rel_status"] if r["rel_status"] else "") for r in rows))}
    if low is not None:
        doc["low_priority_mechanical"] = {"|".join(k): v for k, v in sorted(Counter((r.get("low_reason", ""), r["_base"], r["rel_status"]) for r in low).items())}
    use = Counter()
    for r in rows:
        for i in filter(None, r["rel_ids"].split("; ")):
            use[i] += 1
    doc["relations_used"] = dict(use)
    doc["review_queue"] = sum(1 for r in rows if r["rel_queue"] == "yes")
    return doc
