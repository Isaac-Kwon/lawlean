# SPDX-License-Identifier: Apache-2.0
"""Deontic accounting: which endings are norms of their own, who consumes them, unconsumed and doubly consumed apart."""
import pytest

from lawlean.corpus import slots
from lawlean.corpus.parse import parse_file
from lawlean.lean import symaccount as S

LAW = """---
제목: 시험법
법령ID: '000001'
법령구분: 법률
---
# 시험법

##### 제1조 (의무)

**①** 사업자는 신고하여야 한다. 다만, 급한 경우에는 사후에 신고할 수 있다.

**②** 장관은 조사할 수 있고 자료를 요구할 수 있다.

**③** 사업자는 다음 각 호의 조치를 하여야 한다.

  1\\. 기록의 보관

  2\\. 직원의 교육

**④** "할 수 있다"는 표시를 할 수 있는 사람(대신할 수 있다)은 열람할 수 있다고 인정되면 열람해서는 아니 된다.

**⑤** 사업자는 허가를 받을 수 없고 승계하지 못한 경우에는 폐업하여야 한다.
"""


@pytest.fixture
def art(tmp_path):
    f = tmp_path / "법률.md"
    f.write_text(LAW, encoding="utf-8")
    return "L000001", parse_file(f)["articles"][0]


def kinds(text):
    return [(e["cls"], e["kind"]) for e in S.endings(text)]


@pytest.mark.parametrize("text,want", [
    ("신고하여야 한다.", [("obligation", "final")]),
    ("신고해야 하며, 보고하여야 함", [("obligation", "connective"), ("obligation", "final")]),
    ("신고하여야 할 사람", [("obligation", "adnominal")]),
    ("할 수 있으며 할 수 없다.", [("may", "connective"), ("cannot", "final")]),
    ("할 수 있는 사람", [("may", "adnominal")]),
    ("할 수 있도록 하고 할 수 있음을 알린다", [("may", "embedded"), ("may", "embedded")]),
    ("받을 수 없으면", [("cannot", "embedded")]),
    ("해서는 아니 되며 아니 되는 일", [("prohibition", "connective"), ("prohibition", "adnominal")]),
    ("아니할 수 있다.", [("may+not", "final")]),
    ("\"할 수 있다\"는 표시(할 수 있다)", [("may", "quoted"), ("may", "parenthetical")]),
    ("민법에 따라 본다. 추정한다. 하지 아니한다.", []),                    # deeming, presumption, negation
])
def test_endings_by_themselves(text, want):
    assert kinds(text) == want


def test_every_ending_is_counted_not_the_inherited_class():
    """A condition clause does not take the later `may`: only the endings written count."""
    assert kinds("신청이 있는 경우에는 허가할 수 있다.") == [("may", "final")]


def answer(art, **extra):
    lid, node = art
    return [{"slot": s["slot"], "kind": "obligation", **extra} for s in slots.article_slots(lid, node)]


def by_ending(rows):
    return [(r["uid"].rsplit(".", 1)[1], r["ending"]) for r in rows]


def test_consumed_unconsumed_and_non_norm(art):
    res = S.account(*art, answer(art, exempt="급한(x)"))
    assert {r["by"] for r in res["consumed"]} == {"slot", "proviso", "list_items"}
    assert res["double"] == []
    # ②: the splitter keeps both duties of "있고 … 있다" in one slot, so the first is consumed by nothing
    assert by_ending(res["unconsumed"]) == [("P2", "수 있고")]
    assert res["unconsumed"][0]["reason"] == "second_ending_in_slot"
    assert res["non_norm"] == {"quoted": 1, "parenthetical": 1, "adnominal": 1, "embedded": 1, "condition": 1}


def test_proviso_needs_an_exception_in_the_norm(art):
    res = S.account(*art, answer(art))
    assert ("P1", "수 있다") in by_ending(res["unconsumed"])
    assert {r["reason"] for r in res["unconsumed"]} == {"proviso_not_carried", "second_ending_in_slot"}


def test_missing_and_double_are_apart(art):
    norms = answer(art, exempt="급한(x)")
    first = norms.pop(0)
    res = S.account(*art, norms)
    assert ("P1", "여야 한다") in by_ending(res["unconsumed"])
    assert "slot_not_answered" in {r["reason"] for r in res["unconsumed"]}
    res = S.account(*art, [first, dict(first), *norms])
    assert by_ending(res["double"]) == [("P1", "여야 한다")] and res["double"][0]["slot"] == "N1"


def test_skip_slots_consume_too(art):
    lid, node = art
    norms = [{"slot": s["slot"], "skip": "delegation"} for s in slots.article_slots(lid, node)]
    res = S.account(lid, node, norms)
    assert ("P1", "여야 한다") not in by_ending(res["unconsumed"])


def test_run_and_rerun_list(art):
    lid, node = art
    norms = answer(art, exempt="급한(x)")
    answers = {"L000001.A1": {"answer": {"norms": norms}}, "L000001.A9": {"answer": {"norms": []}}}
    res = S.account_run(answers, {"L000001.A1": [(lid, node)]})
    assert res["articles"] == 1 and res["skipped"] == [{"article": "L000001.A9", "reason": "article_not_found"}]
    rerun = S.rerun_list(res)
    assert [(r["uid"], r["unconsumed"], r["double"]) for r in rerun] == [("L000001.A1.P2", 1, 0)]
    assert "second_ending_in_slot" in rerun[0]["reason"]
