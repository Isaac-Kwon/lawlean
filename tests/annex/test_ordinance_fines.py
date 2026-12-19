# SPDX-License-Identifier: Apache-2.0
"""N5a on a hand-made world: ordinance texts, annex list and annex files."""
import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent))
from test_readers import hwpx  # noqa: E402
from test_annex_stages import lines, link, put, rows_of, run, script, world  # noqa: E402,F401  (world is a fixture)


@pytest.fixture
def ordinances(world):
    g, cache = world / "graph", world / "cache"
    lines(g / "docs_ordinance.jsonl", [
        {"uid": "O1", "title": "갑시 시험 조례", "kind": "조례", "issuer": "갑시", "region": "갑도"},
        {"uid": "O2", "title": "갑시 시험 규칙", "kind": "규칙", "issuer": "갑시", "region": "갑도"},
        {"uid": "O3", "title": "을군 시험 조례", "kind": "조례", "issuer": "을군", "region": "을도"}])
    lines(g / "units_ordinance.jsonl", [
        {"uid": "O1.A5", "text": "이를 위반한 자에게는 이천만원 이하의 과태료를 부과한다.", "deleted": False},
        {"uid": "O1.A6", "text": "제5조를 위반한 자에게는 500만원 이하의 과태료를 부과한다.", "deleted": False},
        {"uid": "O1.A7", "text": "다음 각 호의 위반에는 1천만원 이하의 과태료를 부과한다.", "deleted": False},
        {"uid": "O1.A8", "text": "삭제된 조문에는 3천만원 이하의 과태료", "deleted": True},
        {"uid": "O1.A9", "text": "보조금 3천만원을 지급한다. 과태료는 따로 정한다.", "deleted": False},
        {"uid": "O1.A10", "text": "과태료 재원의 2억원 이내에서 기금으로 운용한다.", "deleted": False},
        {"uid": "O3.A5", "text": "기금의 재원은 다음과 같다. 장애인전용주차구역 위반 과태료 : 3억원", "deleted": False},
        {"uid": "O3.A4", "text": "「시험법」 제5조에 따라 3천만원 이하의 과태료를 부과한다.", "deleted": False},
        {"uid": "O2.A1", "text": "규칙은 5천만원 이하의 과태료를 정한다.", "deleted": False},
        {"uid": "O3.A3", "text": "과태료는 1억원을 부과한다.", "deleted": False}])
    table = [["위반행위", "과태료 금액"], ["가. 위반", "1,500만원"], ["나. 위반", "300만원"]]
    put(cache / "files/01/300001.hwpx", hwpx(["과태료 부과기준"], [table]))
    put(cache / "files/02/ELIS-300002.bin", "[별표 2]\n과태료 부과기준\n위반 시 삼천만원의 과태료를 부과한다.\n".encode("cp949"))
    put(cache / "files/03/300003.hwp", b"HWP Document File V3.00 old")
    (cache / "ordinbyl").mkdir()
    base = {"지자체기관명": "갑시", "관련자치법규명": "갑시 시험 조례", "자치법규시행일자": "20260101", "별표종류": "별표"}
    (cache / "ordinbyl/all.json").write_text(json.dumps({"licBylSearch": {"ordinbyl": [
        {**base, "관련자치법규일련번호": "9", "별표번호": "000100", "별표명": "별표 1", "별표서식파일링크": link(300001)},
        {**base, "관련자치법규일련번호": "9", "별표번호": "000200", "별표명": "별표 2", "별표서식파일링크": link(300002, True)},
        {**base, "관련자치법규일련번호": "9", "별표번호": "000300", "별표명": "별표 3", "별표서식파일링크": link(300003)},
        {**base, "자치법규시행일자": "20200101", "별표번호": "000100", "별표명": "old version", "별표서식파일링크": link(300001)},
        {"지자체기관명": "병시", "관련자치법규명": "병시 조례", "자치법규시행일자": "20260101", "별표번호": "000100", "별표명": "별표 1",
         "별표서식파일링크": link(300001)}]}}, ensure_ascii=False), encoding="utf-8")
    return world


def test_ordinance_fines_text_and_annexes(ordinances):
    rows, summary, dest = run(ordinances, "annex_ordinance_fines")
    text = {r["unit"]: r for r in rows if r["class"] == "text_over_cap"}
    assert set(text) == {"O1.A5", "O3.A3", "O3.A4"}     # not the fund sentence O1.A10, not the 보조금 in O1.A9
    assert text["O3.A4"]["statute_cited"] and not text["O1.A5"]["statute_cited"]                     # 이천만원 (Hangul) and 1억원; 1천만원 is at the ceiling, not over
    assert text["O1.A5"]["won"] == 20_000_000 and text["O1.A5"]["numerals"] == "hangul" and text["O1.A5"]["bound"] == "이하"
    annex = [r for r in rows if r["class"] == "annex_over_cap"]
    assert [(r["won"], r["annex"]) for r in annex] == [(15_000_000, "별표 1")]
    para = [r for r in rows if r["class"] == "annex_text_over_cap"]
    assert [(r["won"], r["numerals"]) for r in para] == [(30_000_000, "hangul")]
    c = summary["counts"]
    assert c["ordinances.조례"] == 2 and c["ordinances.with_fine_clause"] == 2 and c["rows.text_over_cap"] == 3
    assert c["files.hwp3.unsupported"] == 1 and c["annexes.of_fine_ordinances"] == 3
    assert c["rows.numerals.hangul"] == 2 and c["rows.numerals.unit_words"] == 3          # 이천만원, 삼천만원 / 1억원, 3천만원, 1,500만원
    assert {r["class"] for r in rows_of(dest / "sample.jsonl")} == set(summary["classes"])


def test_ordinance_fines_cap_option_and_scope(ordinances):
    rows, _, _ = run(ordinances, "annex_ordinance_fines", "--cap", "50000000")
    assert [r["won"] for r in rows] == [100_000_000]          # only 1억원 is above 5,000만원
    rows, _, _ = run(ordinances, "annex_ordinance_fines", "--laws", "O3")
    assert {r["ordinance"] for r in rows} == {"O3"}
