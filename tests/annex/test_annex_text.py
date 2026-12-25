# SPDX-License-Identifier: Apache-2.0
"""Pinned annexes (AX): matching, text, typed tables, the check sample and the fetch of missing files, on made-up data."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
from lawlean.annex import pinned, readers, tables, text, values  # noqa: E402
from test_annex_stages import lines, put, rows_of, script  # noqa: E402
from test_readers import hwpx  # noqa: E402


@pytest.mark.parametrize("cell,expect", [
    ("500만원", ("money", "5000000", "원")), ("1억 2천만원", ("money", "120000000", "원")), ("2만2,500원", ("money", "22500", "원")),
    ("5%", ("rate", "5", "%")), ("100분의 14", ("rate", "14", "%")), ("1천분의 3", ("rate", "3", "‰")),
    ("2분의 1", ("rate", "0.5", "ratio")), ("6개월", ("duration", "6", "개월")), ("10점", ("quantity", "10", "점")),
    ("1,000", ("number", "1000", None)),
])
def test_values(cell, expect):
    v = values.parse(cell)
    assert (v["type"], v["value"], v["unit"]) == expect


def test_ranges_keep_their_ends():
    v = values.parse("10억원 초과 50억원 이하")
    assert v["lower"] == {"value": "1000000000", "closed": False, "word": "초과"}
    assert v["upper"] == {"value": "5000000000", "closed": True, "word": "이하"}
    assert values.parse("150V 이상")["upper"] is None and values.parse("300V 미만")["upper"]["closed"] is False
    assert values.parse("≤ 20 %")["upper"]["closed"] is True
    assert values.parse("3∼5일")["lower"]["closed"] is None


@pytest.mark.parametrize("cell", ["-2%이상", "1조", "2025년", "법 제5조", "명예퇴직수당 × 월수", "100만원 또는 200만원", ""])
def test_doubtful_cells_stay_untyped(cell):
    assert values.parse(cell) is None


def test_sanctions():
    assert values.parse("등록취소") == {"type": "action", "value": "등록취소"}
    v = values.parse("영업정지 1개월 15일")
    assert v["action"] == "영업정지" and [p["value"] for p in v["period"]] == ["1", "15"]


def table(rows, merged=()):
    """Blocks of one table; `merged` cells (r, c) continue the cell to their left or above."""
    anchor = [[(i, j) not in merged for j in range(len(r))] for i, r in enumerate(rows)]
    return {"t": "tbl", "rows": rows, "anchor": anchor}


def test_fine_table_with_header_unit_rules_and_keys():
    w = "1. 일반기준 가. 위반행위가 둘 이상이면 감경할 수 있다. 2. 개별기준"
    rows = [[w] * 4,
            ["위반행위", "근거 법조문", "과태료 금액(만원)", "과태료 금액(만원)"],
            ["위반행위", "근거 법조문", "1차 위반", "2차 위반"],
            ["가. 신고하지 않은 경우", "법 제5조", "100", "200"],
            ["비고: 끝수는 버린다"] * 4]
    merged = {(0, 1), (0, 2), (0, 3), (1, 3), (2, 0), (2, 1), (4, 1), (4, 2), (4, 3)}
    got = tables.type_annex([table(rows, merged)])
    (part,) = got["tables"]
    assert part["header_rows"] == [1, 2]
    cell = next(c for c in part["cells"] if c["literal"] == "200")
    assert cell["value"]["value"] == "2000000" and cell["value"]["unit_from"]["source"] == "header"
    assert cell["row_key"] == ["가. 신고하지 않은 경우", "법 제5조"] and cell["columns"] == ["과태료 금액(만원)", "2차 위반"]
    assert (cell["r"], cell["c"]) == (3, 3)
    assert got["general_rules"][0]["rules"] == ["mitigation"] and got["notes"][0]["rules"] == ["rounding"]
    assert tables.summary_of(got)["typed_value_cells"] == 2


def test_a_total_row_is_data_and_code_columns_are_not_values():
    got = tables.type_annex([table([["총계", "67"], ["일반직 계", "66"]])])
    assert got["tables"][0]["header_rows"] == [] and tables.summary_of(got)["typed_value_cells"] == 2
    got = tables.type_annex([table([["구분", "세번 번호", "세율"], ["명태", "0303", "22%"]])])
    assert [c["value"]["type"] for c in got["tables"][0]["cells"] if c["value"]] == ["rate"]


def test_unit_at_the_end_of_a_long_cell_and_a_label_row_before_data():
    w = "1. 일반기준 " + "가" * 300 + " 2. 개별기준 (단위: 만원)"
    got = tables.type_annex([table([[w, w, w], ["위반행위", "과태료 금액", "과태료 금액"], ["위반행위", "1차 위반", "2차 위반"],
                                    ["가. 다음의 경우", "", ""], ["1) 미신고", "30", "50"]],
                                   {(0, 1), (0, 2), (1, 2), (2, 0)})])
    cells = [c for t in got["tables"] for c in t["cells"] if c["role"] == "value"]
    assert [c["value"]["value"] for c in cells] == ["300000", "500000"]
    assert cells[0]["columns"] == ["과태료 금액", "1차 위반"]


def test_equations_are_marked_not_read():
    ns = 'xmlns:hs="a" xmlns:hp="b"'
    xml = f'<hs:sec {ns}><hp:p><hp:run><hp:t>산식 </hp:t><hp:equation><hp:script>a over b</hp:script></hp:equation></hp:run></hp:p></hs:sec>'
    import io, zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("Contents/section0.xml", xml)
    doc = readers.read_bytes(buf.getvalue(), marks=True)
    assert doc.objects == {"equation": 1} and "⟦equation: a over b⟧" in doc.text()
    assert "⟦" not in readers.read_bytes(buf.getvalue()).text()


def md(law_id, title, kind, mst, annexes):
    out = ["---", f"제목: {title}", f"법령MST: {mst}", f"법령ID: '{law_id}'", f"법령구분: {kind}", "첨부파일:"]
    for no, name, seq in annexes:
        out += [f"- 별표번호: '{no:04d}'", "  별표가지번호: '00'", "  별표구분: 별표", f"  제목: {name}",
                f"  파일링크: https://www.law.go.kr/LSW/flDownload.do?flSeq={seq}"]
    return "\n".join(out + ["---", "", "본문"]) + "\n"


FINE = "과태료의 부과기준(제5조 관련)"


@pytest.fixture
def world(tmp_path):
    corpus, cache, g = tmp_path / "corpus", tmp_path / "cache", tmp_path / "graph"
    put(corpus / "kr/시험법/시행령.md", md("000002", "시험법 시행령", "대통령령", 7, [
        (1, FINE, 900001), (2, "삭제 &lt;2020. 1. 1.&gt;", 900002), (3, "다른 표(제5조 관련)", 900003),
        (4, "없는 표(제6조 관련)", 900004)]))
    listed = [{"관련법령일련번호": "7", "별표번호": n, "별표종류": "별표", "별표명": t, "별표서식파일링크": f"/LSW/flDownload.do?flSeq={s}"}
              for n, t, s in [("000100", FINE, 100001), ("000300", "전혀 상관없는 수수료 규정", 100003)]]
    put(cache / "licbyl/all.json", json.dumps({"licBylSearch": {"licbyl": listed}}, ensure_ascii=False))
    put(cache / "files/01/100001.hwpx", hwpx(["[별표 1]", FINE, "(단위: 만원)"], [[["위반행위", "금액"], ["가. 미신고", "300"]]]))
    lines(g / "laws.jsonl", [{"uid": "L000001", "title": "시험법", "kind": "법률", "parent_uid": None},
                             {"uid": "L000002", "title": "시험법 시행령", "kind": "대통령령", "parent_uid": "L000001"}])
    lines(g / "units.jsonl", [{"uid": "L000002.A5", "kind": "article", "text": "별표 1에 따른다. 법 별표 2를 본다."}])
    lines(g / "edges.jsonl", [{"src": "L000002.A5", "kind": "attachment", "surface": s, "dst_law": "L000002"}
                              for s in ("별표 1", "별표 2")])
    return tmp_path


def test_matching_statuses_and_links(world):
    found = {a.number: a for a in pinned.pinned_annexes(world / "corpus")}
    index = pinned.licbyl_index(world / "cache")
    status = {n: text.read_annex(a, index, world / "cache/files")["status"] for n, a in found.items()}
    assert status == {1: "ok", 2: "deleted", 3: "title_mismatch", 4: "file_missing"}
    one = text.read_annex(found[1], index, world / "cache/files")
    assert one["id"] == "L000002.T1" and one["belongs_to"]["citations"][0]["uid"] == "L000002.A5"
    assert one["title_in_file"] is True and len(one["sha256"]) == 64


def test_stages_from_text_to_check(world):
    args = ["--cache", str(world / "cache"), "--plain"]
    assert script("annex_text").main(["--units", str(world / "graph"), "--graph", str(world / "graph"), "--corpus",
                                      str(world / "corpus"), "--workers", "1", "--dest", str(world / "t"), *args]) == 0
    rows = {r["id"]: r for r in rows_of(world / "t/annexes.jsonl")}
    assert len(rows) == 4 and rows["L000002.T1"]["referred_by"] == ["L000002.A5"]
    assert rows["L000002.T2"]["referred_by"] == []                       # "법 별표 2" is the act's annex, not this one
    assert script("annex_tables").main(["--text", str(world / "t"), "--dest", str(world / "tb"), *args]) == 0
    (rec,) = rows_of(world / "tb/annex_tables.jsonl")
    cell = next(c for c in rec["tables"][0]["cells"] if c["literal"] == "300")
    assert cell["value"]["value"] == "3000000" and cell["value"]["unit_from"]["source"] == "caption"
    assert script("annex_check").main(["--tables", str(world / "tb"), "--dest", str(world / "c"), *args]) == 0
    assert [r["class"] for r in rows_of(world / "c/cells.jsonl")] == ["found"]


def test_fetch_takes_only_what_is_not_held(world, capsys):
    fetch = script("annex_fetch")
    seen = []

    def get(url):
        seen.append(url)
        return b"\xd0\xcf\x11\xe0 made up"

    base = ["--corpus", str(world / "corpus"), "--cache", str(world / "cache"), "--plain"]
    assert fetch.main([*base, "--dry-run"], get=get) == 0 and not seen and "would fetch 2 files" in capsys.readouterr().out
    assert fetch.main([*base, "--dest", str(world / "f")], get=get) == 0
    assert sorted(u.rsplit("=", 1)[1] for u in seen) == ["900003", "900004"]
    assert (world / "cache/files/04/900004.hwp").is_file()
    got = json.loads((world / "f/annex_fetch.json").read_text(encoding="utf-8"))
    assert got["counts"]["held"] == 2 and all(r["status"] == "held" for r in got["files"])
    seen.clear()
    assert fetch.main([*base, "--dest", str(world / "f2")], get=get) == 0 and not seen          # nothing asked twice
