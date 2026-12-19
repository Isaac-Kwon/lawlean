# SPDX-License-Identifier: Apache-2.0
"""XK19: a bold sub-heading between articles is not text of the article above (민법 제904조 case)."""
from pathlib import Path

import pytest

from lawlean.corpus import headings
from lawlean.corpus.parse import parse_file, parse_text

CORPUS = Path(__file__).resolve().parents[4] / "data" / "legalize-kr" / "kr" / "민법" / "법률.md"

SRC = """---
제목: 가법
법령ID: '000001'
---
##### 제904조 (준용규정)

사기 또는 강박으로 인한 파양 취소 청구권의 소멸에 관하여는 제823조를 준용한다.

**제2항 재판상 파양 <개정 2012.2.10>**

##### 제905조 (재판상 파양의 원인)

본문
"""


def art(doc, label):
    return next(a for a in doc["articles"] if a["label"] == label)


def test_bold_heading_not_absorbed():
    doc = parse_text(SRC)
    assert "재판상 파양" not in art(doc, "제904조")["text"]
    assert art(doc, "제905조")["text"] == "본문"
    assert any(d.get("bold") and d["label"] == "제2항" for d in doc["divisions"])


def test_detector_flags_absorbed_text():
    hits = list(headings.scan_units([{"uid": "L1.A904", "text": "준용한다. **제2항 재판상 파양 <개정 2012.2.10>**"},
                                     {"uid": "L1.A905", "text": "본문 제2항에 따른다"}]))
    assert [h["uid"] for h in hits] == ["L1.A904"]


@pytest.mark.skipif(not CORPUS.is_file(), reason="pinned corpus not available")
def test_pinned_minbeop_904():
    doc = parse_file(CORPUS)
    assert "제2항 재판상 파양" not in art(doc, "제904조")["text"]
    assert headings.scan_file(CORPUS) == []
