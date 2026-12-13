# SPDX-License-Identifier: Apache-2.0
"""Invented article text and answers; no statute text and no model output."""
from __future__ import annotations

import copy

from lawlean_ml import dataset, evaluate, load
from lawlean_ml.triage import triage

LAW = "000001"


def node(kind, num, text, children=()):
    return {"kind": kind, "num": num, "branch": 0, "text": text, "children": list(children)}


ARTICLE = node("article", 1, "", [
    node("paragraph", 1, "관리자는 장부를 보관하여야 한다. 다만, 장부가 소실된 경우에는 그러하지 아니하다."),
    node("paragraph", 2, "관리자는 다음 각 호의 어느 하나에 해당하는 경우에는 창고를 폐쇄할 수 있다.", [
        node("item", 1, "화재가 발생한 경우"),
        node("item", 2, "감염병이 유행하는 경우"),
    ]),
])

GOOD = {
    "vocab": [{"name": "소실", "arity": 1, "kind": "prim", "src": "L000001.A1.P1", "gloss": "장부가 소실됨"}],
    "norms": [
        {"slot": "N1", "kind": "obligation", "vars": ["x"], "subject": "관리자(x)", "cond": "⊤",
         "act": "보관(x)", "exempt": "∃ i. 소실(i)", "tgt": "장부", "tgt_class": "record", "obj": "장부",
         "obj_class": "record"},
        {"slot": "N2", "kind": "permission", "vars": ["x"], "subject": "관리자(x)",
         "cond": "화재발생(x) ∨ 감염병유행(x)", "act": "창고폐쇄(x)", "tgt": "창고", "tgt_class": "act", "obj": "창고",
         "obj_class": "act"},
    ],
    "sanctions": [], "deemings": [],
}


def status(answer, check, article=ARTICLE):
    return triage(LAW, article, answer)["checks"][check]["status"]


def test_complete_answer_passes():
    assert triage(LAW, ARTICLE, GOOD)["gate"] == "pass"


def test_missing_proviso():
    bad = copy.deepcopy(GOOD)
    del bad["norms"][0]["exempt"]
    assert status(bad, "proviso") == "fail"


def test_missing_item():
    bad = copy.deepcopy(GOOD)
    bad["norms"][1]["cond"] = "화재발생(x)"
    assert triage(LAW, ARTICLE, bad)["checks"]["items"]["detail"] == ["L000001.A1.P2.I2", "L000001.A1.P2: 2 items, 1 branches"]


def test_missing_slot_and_bad_formula():
    bad = copy.deepcopy(GOOD)
    bad["norms"].pop()
    assert status(bad, "slots") == "fail"
    bad = copy.deepcopy(GOOD)
    bad["norms"][0]["act"] = "보관(상자(x))("
    assert status(bad, "formula") == "fail"


def test_sanction_and_mutatis():
    art = node("article", 2, "", [
        node("paragraph", 1, "장부를 훼손한 자는 100만원 이하의 벌금에 처한다."),
        node("paragraph", 2, "창고의 관리에 관하여는 제1조를 준용한다."),
    ])
    empty = {"norms": [{"slot": "N1", "skip": "sanction"}, {"slot": "N2", "skip": "mutatis"}]}
    assert status(empty, "sanctions", art) == "fail"
    assert status(empty, "mutatis", art) == "deferred"
    assert status({"norms": []}, "mutatis", art) == "fail"
    full = dict(empty, sanctions=[{"id": "A2.P1", "src": "L000001.A2.P1", "sort": "형벌", "imposer": "법원",
                                   "subject": "자(x)", "trigger": "장부훼손(x)", "cap": []}])
    assert triage(LAW, art, full)["gate"] == "deferred"


def test_article_is_named_by_src():
    assert load.named_article(GOOD) == "L000001.A1"
    assert load.named_article({"norms": []}) is None


def test_example_and_eval():
    ex = dataset.example("L000001.A1", LAW, ARTICLE, GOOD, {}, {"frozen": False})
    assert ex["gate"]["gate"] == "pass" and ex["input"]["slots"][0]["proviso"]
    lookup = {"L000001.A1": (LAW, ARTICLE)}.get
    same = evaluate.evaluate([ex], {"L000001.A1": GOOD}, lookup)
    assert same["kind_accuracy"] == same["gate_pass"] == same["vocab_jaccard"] == 1
    none = evaluate.evaluate([ex], {}, lookup)
    assert none["answered"] == 0 and none["kind_accuracy"] == 0
    gold = {"key": "L000001.A1", "gold": {"ir": {"norms": [{"slot": "N1", "kind": "obligation"},
                                                          {"slot": "N2", "kind": "power"}]}}}
    assert evaluate.evaluate([gold], {"L000001.A1": GOOD}, lookup)["kind_accuracy"] == 0.5


def test_split_is_by_law_and_gold_is_held_out():
    assert dataset.split_of("L011357") == "gold"
    assert dataset.split_of("L000001") in ("train", "dev", "test")


def test_deeming_delegation_and_item_branches():
    art = node("article", 3, "", [
        node("paragraph", 1, "장부를 보관하지 아니한 관리인은 해임된 것으로 본다."),
        node("paragraph", 2, "장부의 서식은 총리령으로 정한다."),
    ])
    none = {"norms": [{"slot": "N1", "skip": "deeming"}, {"slot": "N2", "skip": "delegation"}]}
    assert status(none, "deeming", art) == "fail" and status(none, "delegation", art) == "fail"
    full = dict(none, deemings=[{"id": "A3.P1", "as": "해임", "who": "관리인(x)", "scope": {}}],
                vocab=[{"name": "서식위임", "arity": 1, "kind": "delegated"}])
    assert status(full, "deeming", art) == status(full, "delegation", art) == "ok"
    lex = {"delegated_src": {"L000001.A3"}}
    assert triage(LAW, art, none, lex)["checks"]["delegation"]["status"] == "deferred"
    one_of = node("article", 4, "관리자는 다음 각 호의 어느 하나에 해당하면 알려야 한다.", [
        node("item", 1, "화재가 발생한 경우"), node("item", 2, "감염병이 유행하는 경우")])
    lumped = {"norms": [{"slot": "N1", "cond": "화재감염병발생(x)"}]}
    assert status(lumped, "items", one_of) == "fail"
    split = {"norms": [{"slot": "N1", "cond": "화재발생(x) ∨ 감염병유행(x)"}]}
    assert status(split, "items", one_of) == "ok"
