# SPDX-License-Identifier: Apache-2.0
"""Stored answers without the code replay are refused, multiples are written as 배, and a review tranche stays shut."""
import json
from pathlib import Path

import pytest

from lawlean.corpus import slots
from lawlean.export import sym
from lawlean.lean import symir
from lawlean.llmops import irbatch as IB
from lawlean.llmops import penalty_read as PR

ROOT = Path(__file__).resolve().parents[2]
ART = {"law": "L1", "slots": [{"slot": "N1", "unit": "L1.A1", "tail": ""}],
       "penalties": {"N1": {"penalties": [{"kind": "벌금", "max": 5, "min": 2, "unit": "배"}]}}}


def answer(item):
    return {"sanctions": [{"id": "A1", "src": "L1.A1", "penalties": [dict({"kind": "벌금"}, **item)]}]}


def item(ans):
    return ans["sanctions"][0]["penalties"][0]


@pytest.mark.parametrize("given", [{"ratio": [5, 1], "min_ratio": [2, 1], "unit": "배"}, {"ratio": [5, 1], "min_ratio": [2, 1]},
                                   {"ratio": [5, 1], "max": 5, "min": 2, "unit": "배"}])
def test_a_certain_multiple_is_rewritten(given):
    ans = answer(given)
    PR.multiples(ans, ART)
    PR.multiples(ans, ART)
    assert item(ans) == {"kind": "벌금", "max": 5, "min": 2, "unit": "배"}


def test_what_is_not_certain_is_left_and_does_not_pass():
    ans = answer({"ratio": [3, 1], "max": 5, "unit": "배"})
    PR.multiples(ans, ART)
    assert item(ans)["ratio"] == [3, 1]
    assert any("배수" in e for e in symir.check_penalties(dict(ans["sanctions"][0], imposer="법원", combine="or")))
    plain = answer({"ratio": [3, 100]})
    assert PR.multiples(plain, ART) == 0


def test_a_fraction_without_a_decimal_keeps_its_ratio():
    ans = answer({"ratio": [1, 3], "unit": "배"})
    PR.multiples(ans, ART)
    assert item(ans) == {"kind": "벌금", "ratio": [1, 3]}


def test_an_answer_that_was_not_replayed_is_refused():
    for version in slots.PROVISO_VERSIONS:
        with pytest.raises(slots.NotReplayed):
            slots.segmentation({"prompt_version": version})
        assert slots.segmentation({"prompt_version": version, "replay": slots.REPLAY})["provisos"]


def test_no_review_tranche_is_enabled():
    entries = json.loads((ROOT / "configs" / "ir_batch_review.json").read_text(encoding="utf-8"))
    assert not any(v.get("enabled") for v in entries.values() if isinstance(v, dict))
    with pytest.raises(IB.Stop, match="not enabled"):
        IB.require_version({"review_tranche": "sym/p8-review", "prompt_version": "sym/p8"}, ROOT, ["L1.A1"])


def test_an_enabled_tranche_takes_its_list_only():
    keys = ["L1.A2", "L1.A1"]
    want = {"enabled": True, "code_commit": "abc", "reader": PR.VERSION, "prompts": [], "alts": False,
            "effect_marks": True, "penalty_read": True, "sha256": {}, "articles_sha256": IB.articles_sha256(keys),
            "max_articles": 2}
    cfg = dict({k: want[k] for k in ("code_commit", "prompts", "alts", "effect_marks", "penalty_read")},
               prompt_version="sym/p8", review_tranche="r")
    assert IB.review_problems(cfg, ROOT, {"r": want}, keys) == []
    assert IB.review_problems(cfg, ROOT, {"r": want}, keys + ["L1.A3"])


def test_the_mark_reaches_the_exported_record():
    rec = sym.record({"key": "L1.A1", "ok": True, "answer": {"review_candidate": "unread"}}, "r", [])
    assert rec["review_candidate"] == "unread"
    assert "review_candidate" not in sym.record({"key": "L1.A1", "ok": True}, "r", [])
