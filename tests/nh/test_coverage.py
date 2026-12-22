# SPDX-License-Identifier: Apache-2.0
import json

from lawlean.nh import coverage as C

UNITS = [
    ("L1.A1", "article", "제1조", "", ["L1.A1.P1", "L1.A1.P2"]),
    ("L1.A1.P1", "paragraph", "제1항", "대한민국은 민주공화국이다.", []),
    ("L1.A1.P2", "paragraph", "제2항", "대한민국의 주권은 국민에게 있고, 모든 권력은 국민으로부터 나온다.", []),
    ("L1.A2", "article", "제2조", "", ["L1.A2.P1", "L1.A2.P2", "L1.A2.P3"]),
    ("L1.A2.P1", "paragraph", "제1항", "대한민국의 국민이 되는 요건은 법률로 정한다.", []),
    ("L1.A2.P2", "paragraph", "제2항", "국가는 법률이 정하는 바에 의하여 재외국민을 보호할 의무를 진다.", []),
    ("L1.A2.P3", "paragraph", "제3항", "누구든지 자신의 의사에 반하여 국적을 박탈당하지 아니한다.", []),
    ("L1.A3", "article", "제3조", "대한민국의 영토는 한반도와 그 부속도서로 한다.", []),
    ("L1.A4", "article", "제4조", "", ["L1.A4.P1"]),
    ("L1.A4.P1", "paragraph", "제1항", "국가는 통일을 지향하며 평화적 통일정책을 수립하고 추진한다.", []),
]

LEAN = '''
structure Polity where
  /-- 제1조 ① 대한민국은 민주공화국이다. -/
  art1_1 : Prop
  /-- the sovereignty clause -/
  art1_2 : Prop
  /-- 2① the requirements of nationality are fixed by statute -/
  nationality : Prop
  /-- 대한민국의 영토는 한반도와 그 부속도서로 한다 -/
  territory : Prop
  /-- 제2조 ② obligation to protect nationals abroad: 국가는 법률이 정하는 바에 의하여 재외국민을 보호할 의무를 진다. -/
  protect : Prop
-- see also (4①) for unification
'''


def listing(tmp_path, units=UNITS):
    p = tmp_path / "units.jsonl"
    p.write_text("".join(json.dumps({"unit_id": u, "kind": k, "label_ko": l, "text": t, "children": c, "deleted": False},
                                    ensure_ascii=False) + "\n" for u, k, l, t, c in units), encoding="utf-8")
    return p


def run(tmp_path, lean=LEAN):
    f = tmp_path / "F.lean"
    f.write_text(lean, encoding="utf-8")
    units = C.load_units(listing(tmp_path))
    return {r["unit_id"]: r for r in C.coverage(units, [f])}


def test_only_units_with_text_are_listed(tmp_path):
    ids = [u.unit_id for u in C.load_units(listing(tmp_path))]
    assert "L1.A1" not in ids and "L1.A3" in ids and len(ids) == 7
    assert [u.unit_id for u in C.load_units(listing(tmp_path), (2, 2))] == ["L1.A2.P1", "L1.A2.P2", "L1.A2.P3"]


def test_statuses_on_an_invented_file(tmp_path):
    r = run(tmp_path)
    assert r["L1.A1.P1"]["status"] == "covered"          # field name art1_1 and quoted text
    assert r["L1.A1.P2"]["status"] == "covered"          # field name art1_2, no text
    assert any(e["kind"] == "name" for e in r["L1.A1.P2"]["evidence"])
    assert r["L1.A2.P1"]["status"] == "covered"          # docstring leading with 2①
    assert r["L1.A2.P2"]["status"] == "covered"          # lead + quoted text
    assert r["L1.A2.P3"]["status"] == "missing"
    assert r["L1.A3"]["status"] == "covered"             # article without paragraphs: quoted
    assert r["L1.A4.P1"]["status"] == "likely"           # only a mention in a line comment


def test_partial_text_is_likely_and_unrelated_is_missing(tmp_path):
    lean = "/-- 국가는 통일을 지향하며 -/\ntheorem t : True := trivial\n"
    r = run(tmp_path, lean)
    assert r["L1.A4.P1"]["status"] in ("likely", "missing")
    assert r["L1.A4.P1"]["text_score"] > 0.3
    assert r["L1.A2.P3"]["status"] == "missing"


def test_article_level_name_does_not_cover_paragraphs(tmp_path):
    r = run(tmp_path, "def art2 : Prop := True\n")
    assert r["L1.A2.P1"]["status"] == "missing"
    assert any(e["kind"] == "article_name" for e in r["L1.A2.P1"]["evidence"])
    assert r["L1.A3"]["status"] == "missing"


def test_summary_lists_missing(tmp_path):
    f = tmp_path / "F.lean"
    f.write_text(LEAN, encoding="utf-8")
    units = C.load_units(listing(tmp_path))
    s = C.summarise(C.coverage(units, [f]))
    assert s["missing"] == ["L1.A2.P3"] and s["by_status"]["covered"] == 5 and s["by_article"]["A2"]["missing"] == 1


def test_normalise_ignores_layout_and_marks():
    assert C.normalise("제1조 ① 대한민국은,\n민주공화국이다.") == C.normalise("제1조대한민국은민주공화국이다")
    assert C.containment(C.shingles("가나다라마"), C.shingles("가나다라")) == 2 / 3
