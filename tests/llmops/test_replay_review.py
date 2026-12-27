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


def test_an_unknown_review_tranche_is_refused():
    with pytest.raises(IB.Stop, match="not enabled"):
        IB.require_version({"review_tranche": "none", "prompt_version": "sym/p8"}, ROOT, ["L1.A1"])


def tranche():
    keys = ["L1.A2", "L1.A1"]
    settings = {k: 1 for k in IB.REVIEW_SETTINGS}
    bodies = {k: IB.body_sha256({"m": k}) for k in keys}
    want = {"settings": settings, "max_usd": 10, "bodies_sha256": IB.bodies_sha256(bodies),
            "enabled": True, "code_commit": "abc", "reader": PR.VERSION, "prompts": [], "alts": False,
            "effect_marks": True, "penalty_read": True, "sha256": {}, "articles_sha256": IB.articles_sha256(keys),
            "max_articles": 2}
    cfg = dict({k: want[k] for k in ("code_commit", "prompts", "alts", "effect_marks", "penalty_read")},
               prompt_version="sym/p8", review_tranche="r", max_usd=10, body_sha256=bodies, **settings)
    return keys, want, cfg


def test_an_enabled_tranche_takes_its_list_only():
    keys, want, cfg = tranche()
    assert IB.review_problems(cfg, ROOT, {"r": want}, keys) == []
    assert IB.review_problems(cfg, ROOT, {"r": want}, keys + ["L1.A3"])


@pytest.mark.parametrize("change", [{"model": 2}, {"canary_requests": 2}, {"max_usd": 11}, {"max_usd": None},
                                    {"body_sha256": {}}])
def test_an_enabled_tranche_takes_its_settings_cap_and_bodies_only(change):
    keys, want, cfg = tranche()
    assert IB.review_problems(dict(cfg, **change), ROOT, {"r": want}, keys)


def test_the_tracked_tranche_is_the_one_its_entry_names():
    entry = json.loads((ROOT / "configs" / "ir_batch_review.json").read_text(encoding="utf-8"))["sym/p8-review"]
    if not entry["enabled"]:
        return
    rows = [ln.split("\t") for ln in (ROOT / "configs" / "ir_p8_tranche1.tsv").read_text(encoding="utf-8").splitlines()[1:]]
    assert len(rows) == entry["max_articles"] == 1000 and sum(r[1] == "1" for r in rows) == 200 and entry["max_usd"] == 10
    assert IB.articles_sha256(r[0] for r in rows) == entry["articles_sha256"]
    assert IB.bodies_sha256({r[0]: r[2] for r in rows}) == entry["bodies_sha256"]


def test_the_mark_reaches_the_exported_record():
    rec = sym.record({"key": "L1.A1", "ok": True, "answer": {"review_candidate": "unread"}}, "r", [])
    assert rec["review_candidate"] == "unread"
    assert "review_candidate" not in sym.record({"key": "L1.A1", "ok": True}, "r", [])


def test_the_batch_job_does_not_take_the_local_model_slot(monkeypatch):
    from lawlean.daemon.manager import llm_endpoint
    from lawlean.platform import stages
    monkeypatch.delenv("LAWLEAN_BACKENDS", raising=False)
    monkeypatch.delenv("LAWLEAN_BACKEND", raising=False)
    assert llm_endpoint(stages.get("tool_llm_ir_batch_run"), {}) == ("anthropic", False)
