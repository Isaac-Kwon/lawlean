# SPDX-License-Identifier: Apache-2.0
"""XK1b: 항/호-level in-force dates from 부칙 clauses. Invented clauses in the style of 상법 and 국가공무원법 addenda."""
from lawlean.corpus import unitdates, unitdates_clause as uc

DATE = "20261212"


def one(line, prom="2026-03-10", law="L000001"):
    return uc.parse_clause(line, law, prom, "B100")


def paths(rows):
    return [".".join(r["path"]) for r in rows]


def test_paragraphs_and_absolute_date():
    rows = one("다만, 제9조제2항 및 제3항의 개정규정은 2027년 1월 1일부터 시행한다.")
    assert paths(rows) == ["A9.P2", "A9.P3"] and {r["date"] for r in rows} == {"2027-01-01"}
    assert not rows[0]["relative"]
    assert paths(one("제9조의2제1항ㆍ제4항의 개정규정은 2027. 3. 1.부터 시행한다.")) == ["A9_2.P1", "A9_2.P4"]


def test_items_ranges_siblings():
    rows = one("제5조제1항제2호부터 제4호까지의 개정규정은 2027년 7월 1일부터 시행한다.")
    assert paths(rows) == ["A5.P1.I2", "A5.P1.I3", "A5.P1.I4"]
    rows = one("제5조제1항제2호 및 제2항제1호의 개정규정은 2027년 7월 1일부터 시행한다.")
    assert paths(rows) == ["A5.P1.I2", "A5.P2.I1"]
    assert paths(one("제5조제1항제3호의2 및 제3호의3의 개정규정은 2027년 7월 1일부터 시행한다.")) == ["A5.P1.I3_2", "A5.P1.I3_3"]
    assert paths(one("제5조제1항제1호가목의 개정규정은 2027년 7월 1일부터 시행한다.")) == ["A5.P1.I1.S1"]


def test_two_markers_two_dates():
    rows = one("제5조제2항의 개정규정은 2027년 1월 1일부터, 제6조제1항의 개정규정은 2028년 1월 1일부터 시행한다.")
    assert [(".".join(r["path"]), r["date"]) for r in rows] == [("A5.P2", "2027-01-01"), ("A6.P1", "2028-01-01")]


def test_relative_dates():
    r = one("제5조제2항의 개정규정은 공포 후 6개월이 경과한 날부터 시행한다.", prom="2026-03-10")[0]
    assert r["date"] == "2026-09-11" and r["relative"]
    r = one("제5조제2항의 개정규정은 공포 후 1년이 경과한 날부터 시행한다.", prom="2026-03-10")[0]
    assert r["date"] == "2027-03-11"
    r = one("제5조제2항의 개정규정은 공포 후 30일이 경과한 날부터 시행한다.", prom="2026-03-10")[0]
    assert r["date"] == "2026-04-10"
    assert uc.resolve_relative("2026-08-31", 6, "개월") == "2027-03-01"          # clamped at month end, then the next day
    assert one("제5조제2항의 개정규정은 공포 후 6개월이 경과한 날부터 시행한다.", prom=None)[0]["date"] is None
    assert one("제5조제2항의 개정규정은 공포한 날부터 시행한다.", prom="2026-03-10")[0]["date"] == "2026-03-10"


def test_intro_and_non_clauses():
    r = one("제5조제1항 각 호 외의 부분의 개정규정은 2027년 1월 1일부터 시행한다.")
    assert paths(r) == ["A5.P1"] and r[0]["intro"]
    assert one("이 법은 공포한 날부터 시행한다.") == []
    assert one("제5조의 개정규정에 따른 경과조치는 따로 정한다.") == []          # no date


BUCHIK = """## 부칙
부칙 <제100호,2026.3.10>
제1조(시행일) 이 법은 공포한 날부터 시행한다. 다만, 제9조제2항의 개정규정은 2027년 1월 1일부터 시행한다.
제2조(경과조치) 제9조제2항의 개정규정에 따른다.
부칙 <제200호,2025.6.30>
제1조(시행일) 이 법은 공포 후 6개월이 경과한 날부터 시행한다. 다만, 제3조제1항제2호의 개정규정은 공포 후 1년이 경과한 날부터 시행한다.
"""


def test_parse_buchik_blocks():
    rows = uc.parse_buchik(BUCHIK, "L000001")
    assert [(r["block"], ".".join(r["path"]), r["date"]) for r in rows] == \
        [("B100", "A9.P2", "2027-01-01"), ("B200", "A3.P1.I2", "2026-07-01")]


UNITS = [{"uid": u} for u in ("L000001.A9", "L000001.A9.P1", "L000001.A9.P2", "L000001.A9.P2.I1", "L000001.A9.P3",
                              "L000001.A3.P1.I2", "L000001.A3.P1.I1", "L000001.B100.A1", "L000002.A9.P2")]


def test_flag_units_below_article():
    clauses = uc.parse_buchik(BUCHIK, "L000001")
    flags = unitdates.flag_units(UNITS, [{"uid": "L000001.A9", "effective": "20200101"}], None, DATE, clauses)
    assert flags["L000001.A9.P1"]["basis"] == "article" and flags["L000001.A9.P1"]["in_force"] is True
    for u in ("L000001.A9.P2", "L000001.A9.P2.I1"):
        f = flags[u]
        assert (f["in_force"], f["effective"], f["basis"]) == (False, "2027-01-01", "clause") and "2027" in f["clause"]
        assert unitdates.header_note(f) == "not yet in force (takes effect 2027-01-01)"
    assert flags["L000001.A9.P3"]["basis"] == "article"
    assert flags["L000001.A3.P1.I2"] == {**flags["L000001.A3.P1.I2"], "in_force": True, "effective": "2026-07-01"}
    assert "L000001.A3.P1.I1" not in flags and "L000001.B100.A1" not in flags and "L000002.A9.P2" not in flags


def test_most_specific_then_later_date():
    cl = [{"law_uid": "L1", "path": ["A9", "P2"], "date": "2027-01-01", "relative": False, "intro": False, "block": None, "raw": "x"},
          {"law_uid": "L1", "path": ["A9", "P2", "I1"], "date": "2026-01-01", "relative": False, "intro": False, "block": None, "raw": "y"},
          {"law_uid": "L1", "path": ["A9", "P2"], "date": "2028-01-01", "relative": False, "intro": False, "block": None, "raw": "z"}]
    f = uc.flag_clause_units([{"uid": "L1.A9.P2.I1"}, {"uid": "L1.A9.P2.I2"}], cl, DATE)
    assert f["L1.A9.P2.I1"]["effective"] == "2026-01-01" and f["L1.A9.P2.I2"]["effective"] == "2028-01-01"


def test_intro_dates_only_the_paragraph():
    cl = [{"law_uid": "L1", "path": ["A5", "P1"], "date": "2027-01-01", "relative": False, "intro": True, "block": None, "raw": "x"}]
    f = uc.flag_clause_units([{"uid": "L1.A5.P1"}, {"uid": "L1.A5.P1.I1"}], cl, DATE)
    assert list(f) == ["L1.A5.P1"]


def test_clauses_of_doc_from_parsed_buchik():
    doc = {"buchik": [
        {"name": "", "promulgation": "제100호,2026.6.30", "text": "", "articles": [
            {"label": "제1조", "title": "시행일", "text": "이 법은 공포한 날부터 시행한다. 다만, 제9조제2항의 개정규정은 2027년 1월 1일부터 시행한다."}]}]}
    rows = uc.clauses_of_doc(doc, "L000001")
    assert [(r["block"], ".".join(r["path"]), r["date"]) for r in rows] == [("B100", "A9.P2", "2027-01-01")]
    flags = unitdates.flag_units([{"uid": "L000001.A9.P2"}], [{"uid": "L000001.A9", "effective": "20200101"}], None, DATE, rows)
    assert flags["L000001.A9.P2"]["basis"] == "clause"
    assert uc.clauses_of_doc({"buchik": []}, "L1") == []
