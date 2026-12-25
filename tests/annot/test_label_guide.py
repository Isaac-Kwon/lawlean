# SPDX-License-Identifier: Apache-2.0
"""The label guide: every entry has its four parts, points at known labels, and quotes the pinned text."""
import copy

import pytest

from lawlean.annot import label_guide as lg, readings
from lawlean.quality import runio

REPO = runio.workspace() / "data" / "legalize-kr"


def test_shipped_guide_is_complete_and_agrees_with_the_table():
    assert lg.problems(lg.load()) == []


def test_missing_parts_and_labels_are_named():
    guide = copy.deepcopy(lg.load())
    duty = guide["readings"][0]
    duty["applies"], duty["not_applies"] = [], []
    duty["meaning"]["ko"] = ""
    text = " ".join(lg.problems(guide))
    assert "duty: applies" in text and "duty: not_applies" in text and "duty: meaning" in text
    guide = copy.deepcopy(lg.load())
    guide["codebooks"] = [{"id": "hs2-cannot", "title": {"en": "t", "ko": "t"}, "intro": {"en": "t", "ko": "t"}, "labels": []}]
    assert "hs2-cannot/no_power: no entry" in lg.problems(guide)


def test_article_reference():
    assert lg.article("L001444.A37.P2") == "제37조제2항"
    assert lg.article("L000001.A5_2.P1.I3_2.S1") == "제5조의2제1항제3호의2가목"


@pytest.mark.skipif(not (REPO / "kr").is_dir(), reason="the pinned corpus is not here")
def test_quotes_are_the_pinned_text():
    guide = lg.load()
    assert lg.quote_problems(guide, REPO) == []
    first = copy.deepcopy(guide["readings"][0]["applies"][0])
    guide["readings"][0]["applies"][0]["start"] += 1
    assert lg.quote_problems(guide, REPO) and first
