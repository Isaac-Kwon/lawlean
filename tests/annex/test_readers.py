# SPDX-License-Identifier: Apache-2.0
"""Annex readers, the amount reader with Hangul numerals, citations and ceilings (lane NX, N4 N5a)."""
import io
import json
import sys
import zipfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.annex import amounts, caps, cfb, citations, readers, sanction_tables  # noqa: E402

FIX = Path(__file__).parent / "fixtures"
NS = ('xmlns:hs="http://www.hancom.co.kr/hwpml/2011/section" xmlns:hp="http://www.hancom.co.kr/hwpml/2011/paragraph"')


def hwpx(paragraphs=(), tables=()):
    """A minimal hwpx: paragraphs, then tables given as rows of cell texts (no merging)."""
    body = "".join(f'<hp:p><hp:run><hp:t>{t}</hp:t></hp:run></hp:p>' for t in paragraphs)
    for rows in tables:
        trs = "".join("<hp:tr>" + "".join(
            f'<hp:tc><hp:subList><hp:p><hp:run><hp:t>{c}</hp:t></hp:run></hp:p></hp:subList><hp:cellAddr colAddr="{j}" rowAddr="{i}"/>'
            f'<hp:cellSpan colSpan="1" rowSpan="1"/></hp:tc>' for j, c in enumerate(r)) + "</hp:tr>" for i, r in enumerate(rows))
        body += f'<hp:p><hp:run><hp:tbl>{trs}</hp:tbl></hp:run></hp:p>'
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("mimetype", "application/hwp+zip")
        z.writestr("Contents/section0.xml", f'<?xml version="1.0" encoding="UTF-8"?><hs:sec {NS}>{body}</hs:sec>')
    return buf.getvalue()


@pytest.mark.parametrize("text,won,kind", [
    ("2백만원", 2_000_000, "unit_words"), ("1천6백만원", 16_000_000, "unit_words"), ("4백 만원", 4_000_000, "unit_words"),
    ("이천만원", 20_000_000, "hangul"), ("일억오천만원", 150_000_000, "hangul"), ("천만원", 10_000_000, "hangul"),
    ("1,000만원", 10_000_000, "unit_words"), ("2천500만원", 25_000_000, "unit_words"), ("300,000원", 300_000, "arabic"),
    ("5천원", 5_000, "unit_words"), ("삼천만원", 30_000_000, "hangul"),
])
def test_amounts(text, won, kind):
    got = amounts.parse_won(f"위반 시 {text} 이하의 과태료")
    assert [(a.won, a.numerals) for a in got] == [(won, kind)]
    assert got[0].bound == "이하"


def test_words_that_end_in_won_are_not_amounts():
    assert amounts.parse_won("사원 일원 오원 공원 병원 회원") == []
    assert amounts.parse_won("등급 | 만원 | 억원") == []                  # a lone unit word is a header, not a sum
    assert [a.won for a in amounts.parse_won("제1호 100만원")] == [1_000_000]


def test_units_and_plain_numbers():
    assert amounts.unit_of("(단위: 만원)") == 10_000 and amounts.unit_of("금액(천원)") == 1_000 and amounts.unit_of("없음") is None
    assert amounts.plain("1,000", 10_000) == [10_000_000] and amounts.plain("100~200", 10_000) == [1_000_000, 2_000_000]
    assert amounts.plain("경고", 10_000) == []


def test_hwpx_fixture_reads_the_table_and_its_unit():
    doc = readers.read_bytes((FIX / "fine_standard.hwpx").read_bytes())
    assert (doc.format, doc.status) == ("hwpx", "ok") and len(doc.tables) == 1
    got = sanction_tables.analyse(doc, "과태료 부과 개별기준")
    assert got["sanction_tables"] == 1 and len(got["records"]) >= 5
    first = got["records"][0]
    assert [c.art for c in first["cites"]] == [34] and first["cites"][0].item == 16
    assert [a["won"] for a in first["amounts"]] == [700_000, 1_400_000, 2_800_000, 5_000_000]       # 단위: 만원, merged cells once
    assert {a["kind"] for a in first["amounts"]} == {"과태료"}


def test_hwp5_fixture_reads_a_table():
    doc = readers.read_bytes((FIX / "election_fine_standard.hwp").read_bytes())
    assert (doc.format, doc.status) == ("hwp5", "ok") and len(doc.tables) == 1
    rows = doc.tables[0]["rows"]
    assert any("과태료 부과기준" in c for c in rows[1]) and rows[2][:2] == ["위반행위 및 양태", "부과기준액"]
    assert all(len(r) == len(rows[0]) for r in rows)


def test_hwp5_broken_file_is_an_error_not_a_crash():
    data = (FIX / "election_fine_standard.hwp").read_bytes()
    for bad in (data[:700], data[:512] + b"\0" * 5000, b"\xd0\xcf\x11\xe0\xa1\xb1\x1a\xe1" + b"\0" * 600):
        doc = readers.read_bytes(bad)
        assert doc.format == "hwp5" and doc.status == "error"
    with pytest.raises(cfb.CfbError):
        cfb.Cfb(b"not a compound file" * 50)


def test_other_formats_are_sniffed():
    assert readers.read_bytes(b"%PDF-1.4 ...").status == "unsupported"
    assert readers.read_bytes(b"HWP Document File V2.00").format == "hwp3"
    text = readers.read_bytes("별표 1\n과태료 200만원".encode("cp949"))
    assert (text.format, text.status) == ("text", "ok") and len(text.blocks) == 2
    page = readers.read_bytes("<html><table><tr><td>가</td><td>10만원</td></tr></table></html>".encode("utf-8"))
    assert page.format == "html" and page.tables[0]["rows"] == [["가", "10만원"]]
    assert readers.read_bytes(b"GIF89a....").format == "image"
    assert readers.read_bytes((FIX / "ordinance_annex_text.bin").read_bytes()).format == "text"


def test_hwpx_with_a_dtd_is_refused():
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("Contents/section0.xml", '<?xml version="1.0"?><!DOCTYPE x [<!ENTITY a "b">]><hs:sec/>')
    assert readers.read_bytes(buf.getvalue()).status == "error"
    assert readers.read_bytes(b"PK\x03\x04 broken zip").status == "error"


def test_citations_parse_and_resolve(tmp_path):
    got = citations.parse("법 제34조 제1항 제16호 및 제17조의2, 「국세기본법」 제3조")
    assert [(c.pre, c.art, c.branch, c.para, c.item) for c in got] == [("법", 34, 0, 1, 16), ("법", 17, 2, 0, 0), ("「국세기본법」", 3, 0, 0, 0)]
    laws = {"L1": {"uid": "L1", "title": "시험법", "kind": "법률", "parent_uid": None},
            "L2": {"uid": "L2", "title": "시험법 시행령", "kind": "대통령령", "parent_uid": "L1"},
            "L3": {"uid": "L3", "title": "시험법 시행규칙", "kind": "부령", "parent_uid": "L2"}}
    units = tmp_path / "units.jsonl"
    units.write_text("".join(json.dumps(u) + "\n" for u in [
        {"uid": "L1.A34", "kind": "article"}, {"uid": "L1.A34.P1", "kind": "paragraph"}, {"uid": "L1.A34.P1.I16", "kind": "item"},
        {"uid": "L1.A9", "kind": "article", "deleted": True}, {"uid": "L2.A5", "kind": "article"}]), encoding="utf-8")
    r = citations.Resolver(laws, units)
    one = lambda s, own="L3": r.resolve(own, citations.parse(s)[0])
    assert one("법 제34조제1항제16호") == ("L1", "ok")
    assert one("법 제34조제2항") == ("L1", "no_such_paragraph") and one("법 제34조제1항제99호") == ("L1", "no_such_item")
    assert one("법 제9조") == ("L1", "deleted_article") and one("법 제77조") == ("L1", "missing_article")
    assert one("영 제5조") == ("L2", "ok") and one("제5조") == ("L2", "ok")
    assert one("「없는법」 제1조")[1].startswith("unresolved") and one("법 제1조", "L1") [1] == "missing_article"
    assert one("영 제5조", "L1")[1].startswith("unresolved")
    laws["L4"] = {"uid": "L4", "title": "단위 없는 법", "kind": "법률", "parent_uid": None}       # a pinned law with no units
    assert citations.Resolver(laws, units).resolve("L4", citations.parse("법 제1조")[0]) == ("L4", "unresolved:law_has_no_units")


def test_caps_prefer_the_cited_unit_then_the_duty():
    c = caps.Caps()
    c.add({"type": "sanction", "category": "과태료", "unit": "L1.A34.P1", "amounts": [{"kind": "won", "won": 5_000_000, "bound": "이하"}],
           "head_sentence": "500만원 이하의 과태료를 부과한다.", "breach": {"refs": [{"uid": "L1.A5"}]}})
    c.add({"type": "sanction", "category": "과징금", "unit": "L1.A35", "amounts": [{"kind": "won", "won": 10**9, "bound": "이하"}],
           "breach": {"refs": []}})
    c.add({"type": "sanction", "category": "형벌", "unit": "L1.A36", "amounts": [{"kind": "won", "won": 1, "bound": "이하"}]})
    assert c.lookup("L1.A34.P1.I16", "과태료")["cap"] == 5_000_000 and c.lookup("L1.A34", "과태료")["match"] == "penalty_below"
    assert c.lookup("L1.A5", "과태료")["match"] == "duty_ref" and c.lookup("L1.A34.P1", "과징금") is None
    assert c.lookup("L1.A35", "과징금")["cap"] == 10**9 and c.records == 2


@pytest.mark.parametrize("cell,won", [
    ("건별 500만원", [5_000_000]), ("가. 수입금액이 1,000억원 초과인 경우: 2,000만원", [20_000_000]),
    ("해외부동산등 취득가액의 10퍼센트 (1억원을 한도로 한다)", []), ("수입금액이 100억원 이하인 경우", []),
    ("500만원 이하", [5_000_000]), ("1,000만원 이하의 과태료", [10_000_000]), ("2천만원", [20_000_000]),
])
def test_cell_amounts_skip_thresholds_and_limits(cell, won):
    assert [a.won for a in sanction_tables.cell_amounts(cell)] == won


def test_caps_reread_the_head_sentence_for_unit_word_sums():
    c = caps.Caps()
    # the extraction stage read "1천500만원" as 500만원 (its money regex starts at the digits after the unit word)
    c.add({"type": "sanction", "category": "과태료", "unit": "L1.A175.P3.I1", "head_sentence": "1천500만원 이하의 과태료를 부과한다.",
           "amounts": [{"kind": "won", "won": 5_000_000, "bound": "이하"}], "breach": {"refs": []}})
    assert c.lookup("L1.A175.P3.I1", "과태료")["cap"] == 15_000_000
