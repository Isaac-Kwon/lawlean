# SPDX-License-Identifier: Apache-2.0
"""SP1b: 부칙 ids, 헌법재판소 annotations resolved to 부칙 articles, references into a 부칙, X3 by cause."""
import json

from lawlean.corpus import buchik
from lawlean.graph import legal
from lawlean.lean import defects

LAW = """## 제1장 총칙

##### 제1조 (목적)

이 법은 목적이다.

## 부칙

부칙 <제5479호,1997.12.24>

제1조 (시행일) 이 법은 공포한 날부터 시행한다.

제2조 삭제 <2012.1.17>

[2012.1.17 법률 제11203호에 의하여 2011.6.30 헌법재판소에서 위헌결정된 이 조를 삭제함.]

부칙 <제11203호,2012.1.17>

제3조 (경과조치) 종전의 규정에 따른다.
"""


def test_scan_annotations_target_is_the_buchik_article():
    got = list(buchik.scan_annotations(LAW.splitlines(), "L000001", legal.cc_annotations))
    assert [t for t, _ in got] == ["L000001.B5479.A2"]
    assert got[0][1]["legislative_action"] == "삭제"


def test_scan_annotations_named_article_and_main_text():
    text = ("##### 제5조 (x)\n[2012.1.17 법률 제11203호에 의하여 2011.6.30 헌법재판소에서 위헌결정된 이 조를 삭제함.]\n"
            "## 부칙\n부칙 <제100호,2001.1.1>\n제1조 (a) x\n"
            "[2014.7.24. 헌법재판소에서 위헌 결정된 법인세법 부칙(2008.12.26 법률 제9267호) 제9조를 개정]\n")
    got = [t for t, _ in buchik.scan_annotations(text.splitlines(), "L000002", legal.cc_annotations)]
    assert got[0] == "L000002.A5"
    assert got[1:] and got[1].startswith("L000002.B")


def test_resolve_ref_into_buchik():
    laws = {"의료법": "001788"}
    blocks = {"001788": {10609: {(1, 0), (2, 0)}}}
    text = "다만, 법률 제10609호 의료법 일부개정법률 부칙 제2조제1항에 따라 신고한다."
    start = text.index("제2조")
    r = buchik.resolve_ref(text, start, "제2조제1항", laws.get, ["999999"], lambda l: blocks.get(l, {}))
    assert r and r["dst"] == "L001788.B10609.A2" and r["promulgation"] == 10609
    # an act number the law does not have, or an article the block does not have: no edge
    assert buchik.resolve_ref(text.replace("10609", "10600"), start, "제2조", laws.get, [], lambda l: blocks.get(l, {})) is None
    assert buchik.resolve_ref(text, start, "제9조", laws.get, [], lambda l: blocks.get(l, {})) is None
    # no act number: stays unresolved
    t2 = "법 부칙 제3조의 규정에"
    assert buchik.resolve_ref(t2, t2.index("제3조"), "제3조", laws.get, ["001788"], lambda l: blocks.get(l, {})) is None
    # a bare "법 제N호 부칙" is the host law
    t3 = "법 제10609호 부칙 제1조에 따른"
    r = buchik.resolve_ref(t3, t3.index("제1조"), "제1조", laws.get, ["001788"], lambda l: blocks.get(l, {}),
                           {"001788": "의료법"}.get)
    assert r and r["dst"] == "L001788.B10609.A1" and r["law_name"] == "의료법"
    assert buchik.parse_uid(r["dst"]) == ("L001788", 10609, (1, 0))
    assert buchik.parse_uid("L001788.B10609") == ("L001788", 10609, None) and buchik.parse_uid("L001788.A1") is None


# the 13 rows of cc_decisions.jsonl (run survey_legal_checks-8289) that lane L judged by hand: 12 obsolete, 1 active
REAL_ROWS = """L001327.B8793.A2 unconstitutional 삭제
L001718.B9402.A2 unconstitutional 삭제
L001781.B15267.A2 nonconforming 개정
L001706.B6591 nonconforming 개정
L001710.B10861.A1 limited_unconstitutional 개정
L001710.B10861.A2 limited_unconstitutional 개정
L001563.B9267.A9 unconstitutional -
L000311.B6225 nonconforming 개정
L011009.B15154.A2 unconstitutional 삭제
L001615.B9908.A1 unconstitutional 삭제
L000639.B6080 nonconforming 개정
L004787.B26626.A2 unconstitutional 삭제
L001692.B12575.A2 unconstitutional 개정"""


def test_thirteen_annotations_classified_as_lane_l_judged(tmp_path):
    rows = [r.split() for r in REAL_ROWS.splitlines()]
    p = tmp_path / "cc_decisions.jsonl"
    p.write_text("\n".join(json.dumps({"target": t, "kind": k, "legislative_action": None if a == "-" else a,
                                       "decided": "2011-06-30", "source": "law_text_annotation"}, ensure_ascii=False)
                           for t, k, a in rows) + "\n", encoding="utf-8")
    got = defects.cc_annotation_kinds(p)
    assert len(got["obsolete"]) == 12 and len(got["active"]) == 1
    assert got["active"][0]["target"] == "L001563.B9267.A9"
    assert all(buchik.parse_uid(r["target"]) for k in got.values() for r in k)
    # a 한정합헌 decision strikes nothing
    p.write_text(json.dumps({"target": "L1", "kind": "limited_constitutional", "legislative_action": None}) + "\n",
                 encoding="utf-8")
    assert defects.cc_annotation_kinds(p) == {"obsolete": [], "active": []}
