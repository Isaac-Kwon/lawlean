# SPDX-License-Identifier: Apache-2.0
"""Other readings and certainty figures of a slot: bad ones are dropped, the first reading is never rejected."""
from lawlean.lean.symir import check_alts, check_effects
from lawlean.llmops import certainty as CT

VOCAB = [{"name": "점검원", "arity": 1, "kind": "prim"}, {"name": "반출", "arity": 2, "kind": "prim"},
         {"name": "반출불가", "arity": 1, "kind": "prim"}]
NORM = {"id": "A1.N1", "slot": "N1", "src": "L000000.A1", "kind": "prohibition", "vars": ["x"], "subject": "점검원(x)",
        "cond": "⊤", "act": "∃ e. 반출(e, x)", "p": 0.6}


def test_alt_takes_over_the_other_fields():
    entry = dict(NORM, alts=[{"p": 0.3, "kind": "constitutive", "act": "반출불가(x)", "why": "w"}])
    kept, problems = check_alts(entry, VOCAB, "L000000")
    assert len(kept) == 1 and not problems


def test_bad_alts_are_dropped():
    entry = dict(NORM, alts=[{"p": 0.2, "kind": "constitutive", "act": "반출불가(x"}, {"p": 0.5, "skip": "deeming"},
                             {"p": 0.1, "kind": "prohibition"}])
    kept, problems = check_alts(entry, VOCAB, "L000000")
    assert kept == [] and len(problems) == 3


def test_effect_may_carry_p():
    e = {"slot": "N1", "effect": [{"kind": "end", "what": "권리", "span": "소멸한다", "p": 0.9}]}
    assert check_effects(e, "권리는 소멸한다.") == []
    e["effect"][0]["p"] = 2
    assert check_effects(e)


def test_choices_refs_and_fit_are_checked():
    n = {"slot": "N1", "choices": {"items": [{"v": "any", "p": 0.7}, {"v": "some", "p": 0.2}], "other": []},
         "fit": 0.8, "weak": ["cond", "x"]}
    got, problems = CT.check_choices(n, set(), {"N1"}, set())
    assert got == {"items": [{"v": "any", "p": 0.7}]} and len(problems) == 2
    assert CT.check_fit(n)[:2] == (0.8, ["cond"])
    refs = CT.open_refs([{"kind": "ref", "src": "L000000.A1", "surface": "제2조", "dst": "L000000.A2", "ambiguous": True}])
    out, problems = CT.check_refs({"refs": [{"r": "R1", "choices": [{"v": "L000000.A3", "p": 0.9}]}]}, refs, {"L000000.A3"})
    assert out[0]["choices"] == [{"dst": "L000000.A3", "p": 0.9}] and not problems


def test_auc():
    assert CT.auc([0.9, 0.8], [0.1])["auc"] == 1.0
    assert CT.auc([0.5], [0.5])["auc"] == 0.5
    assert CT.auc([], [1.0])["auc"] is None
