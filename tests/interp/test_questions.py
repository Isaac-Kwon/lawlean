# SPDX-License-Identifier: Apache-2.0
import interp_fixtures as fx
import pytest
from interp_run import analyse, rows

from lawlean.interp import questions

SHEET = """# 개인정보 보호법 — review sheet

## 제1장

### 제15조 (수집ㆍ이용) — full

- reading (`A15.P1`): x
- **open question** (`A15.P1.I3`): 계약의 이행이란 무엇인지 해석상 어디까지인가?
- **open question** (`A15.P3.use`): 합리적 관련성의 범위는?

### 제17조 (제공) — full

- **open question** (`수탁자`): 수탁자는 제3자인가?

### 제18조 (목적 외) — full

- **open question** (`A18.P5.request`): 제한 요청의 방식은?

### 제28조의8 (국외 이전) — full

- **open question** (`A28_8.P1.I5`): 인정의 기준은?
- **open question** (`A28_8.P3`): 이전 중지 명령의 요건은?
"""


def test_parse_questions():
    qs = questions.parse(SHEET)
    assert [(q["id"], q["unit"], q["article"]) for q in qs] == [
        ("A15.P1.I3", "A15.P1.I3", "A15"), ("A15.P3.use", "A15.P3", "A15"), ("수탁자", "A17", "A17"),
        ("A18.P5.request", "A18.P5", "A18"), ("A28_8.P1.I5", "A28_8.P1.I5", "A28_8"),
        ("A28_8.P3", "A28_8.P3", "A28_8")]
    assert questions.sheet_law(SHEET) == "개인정보 보호법"


def test_questions_find_interpretations(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    sheet = tmp_path / "REVIEW.md"
    sheet.write_text(SHEET, encoding="utf-8")
    job, dest = analyse("questions", tmp_path, g, c, questions=sheet, top=1)
    rs = rows(dest)
    by = {r["id"]: r for r in rs}
    assert by["A15.P1.I3"]["class"] == "unit" and by["A15.P1.I3"]["interpretation"] == "expc:1001"      # exact unit and shared wording
    assert by["A15.P1.I3"]["answer"] == "회답입니다." and by["A15.P1.I3"]["path"] == "expc/1001.json"
    assert by["A15.P3.use"]["class"] == "unit" and by["A15.P3.use"]["cited"] == "L011357.A15"           # the article above is cited
    assert by["A28_8.P3"]["class"] == "article" and by["A28_8.P3"]["cited"] == "L011357.A28_8.P1.I5"  # another unit of the article
    assert by["수탁자"]["class"] == "unit" and by["A28_8.P1.I5"]["interpretation"] == "expc:1004"
    assert by["A18.P5.request"]["class"] == "none" and by["A18.P5.request"]["rank"] == 0
    assert len([r for r in rs if r["id"] == "A15.P1.I3"]) == 1                                          # --top 1


def test_questions_need_a_sheet(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    with pytest.raises(SystemExit):
        analyse("questions", tmp_path, g, c, questions=tmp_path / "missing.md")
