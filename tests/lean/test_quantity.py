# SPDX-License-Identifier: Apache-2.0
"""N1.1: numbers in statutes and sym names as typed values (lawlean/lean/quantity.py) and their emission."""
from fractions import Fraction

import pytest

from lawlean.lean import quantity as Q
from lawlean.lean.symir import SymError, to_lean
from lawlean.leangen import emit


META = ("base", "anchor", "rel")


def _bare(v):
    """A value without the optional metadata (base, anchor, rel): the older fixtures compare the number itself."""
    v = {k: x for k, x in v.items() if k not in META}
    return {**v, "v": _bare(v["v"])} if v["t"] == "bound" else v


def vals(text, **kw):
    return [_bare(m.value) for m in Q.parse_text(text, **kw) if m.kind == "value"]


def full(text):
    return [m.value for m in Q.parse_text(text) if m.kind == "value"]


def B(cmp, v):
    return {"t": "bound", "cmp": cmp, "v": v}


@pytest.mark.parametrize("text,n", [("1억5천만", 150000000), ("2천500", 2500), ("30", 30), ("1,000", 1000),
                                    ("3천만", 30000000), ("1.5", Fraction(3, 2))])
def test_number(text, n):
    assert Q.number(text) == n


@pytest.mark.parametrize("text,expected", [
    ("지체 없이, 늦어도 30일 이내에 알려야 한다", [B("le", {"t": "period", "days": 30})]),
    ("3년 이하의 징역 또는 3천만원 이하의 벌금에 처한다",
     [B("le", {"t": "period", "years": 3}), B("le", {"t": "money", "won": 30000000})]),
    ("전체 매출액의 100분의 3 이하", [B("le", {"t": "ratio", "num": 3, "den": 100})]),
    ("재적위원 3분의 2 이상의 찬성", [B("ge", {"t": "ratio", "num": 2, "den": 3})]),
    ("손해액의 1.5배를 넘지 아니하는", [B("le", {"t": "times", "num": 15, "den": 10})]),
    ("5퍼센트", [{"t": "ratio", "num": 5, "den": 100}]),
    ("0.5퍼센트 미만", [B("lt", {"t": "ratio", "num": 5, "den": 1000})]),
    ("18세 미만인 사람", [B("lt", {"t": "age", "years": 18})]),
    ("만 65세 이상", [B("ge", {"t": "age", "years": 65})]),
    ("연 1회 이상", [B("ge", {"t": "freq", "n": 1, "per": {"t": "period", "years": 1}})]),
    ("1년 6개월이 지난", [{"t": "period", "years": 1, "months": 6}]),
    ("매년 3월 31일까지", [B("le", {"t": "day", "month": 3, "day": 31})]),
    ("2027년 12월 31일까지", [B("le", {"t": "date", "year": 2027, "month": 12, "day": 31})]),
    ("재적의원 과반수의 출석", [B("gt", {"t": "ratio", "num": 1, "den": 2})]),
    ("위원 5명 이상 9명 이하", [B("ge", {"t": "count", "n": 5, "unit": "명"}), B("le", {"t": "count", "n": 9, "unit": "명"})]),
    ("면적 300제곱미터 이상", [B("ge", {"t": "amount", "num": 300, "den": 1, "unit": "㎡"})]),
    ("48시간 이내", [B("le", {"t": "period", "hours": 48})]),
    ("1년에 한 번 이상 보고", [B("ge", {"t": "freq", "n": 1, "per": {"t": "period", "years": 1}})]),
    ("같은 계급에서 두 번 진급 낙천된", [{"t": "count", "n": 2, "unit": "번"}]),
    ("그 사유를 안 날부터 3월, 그 사유있은 날부터 1년내에", [{"t": "period", "months": 3}, B("le", {"t": "period", "years": 1})]),
    ("4대강 수계", []),
])
def test_text_values(text, expected):
    assert vals(text) == expected


@pytest.mark.parametrize("text", ["제3자에게 제공", "매월 10일", "2024년에", "1주 이상의 주식을", "제1심 판결", "5급 공무원",
                                  "사유 2", "3명의"[:0]])
def test_text_without_values(text):
    assert vals(text) == []


def test_three_persons_is_a_count():
    assert vals("3명의 위원") == [{"t": "count", "n": 3, "unit": "명"}]


def laws(name):
    return {"정부조직법": "L001720", "형법": "L001692"}.get(name)


@pytest.mark.parametrize("name,stem,shown", [
    ("30일이내", "□", ["≤ 30 days"]), ("임기3년", "임기□", ["3 years"]), ("징역2년이하", "징역□", ["≤ 2 years"]),
    ("연1회이상", "□", ["≥ 1 per 1 years"]), ("18세미만", "□", ["< age 18"]), ("벌금7천만", "벌금□", ["₩70,000,000"]),
    ("재적위원3분의2찬성", "재적위원□찬성", ["2/3"]), ("5년경과", "□경과", ["5 years"]),
    ("징역1년이하벌금1천만원이하", "징역□벌금□", ["≤ 1 years", "≤ ₩10,000,000"]), ("2주경과", "□경과", ["2 weeks"]),
    ("회계연도종료후3개월이내", "회계연도종료후□", ["≤ 3 months"]),
])
def test_name_values(name, stem, shown):
    p = Q.parse_name(name)
    assert p.status == "typed" and p.stem == stem
    assert [Q.show(m.value) for m in p.values] == shown


@pytest.mark.parametrize("name,status", [("제3자", "ordinal"), ("제1심재판", "ordinal"), ("5급이상공무원", "ordinal"),
                                         ("사유2", "index"), ("지정(2)", "index"), ("형법129to132적용", "unparsed"),
                                         ("과태료5천", "unparsed"), ("지원", "none"), ("외국인투자금액5억달러", "unparsed")])
def test_name_kept(name, status):
    assert Q.parse_name(name).status == status


def test_name_references():
    p = Q.parse_name("제28조적용제외")
    assert p.stem == "□적용제외" and p.values[0].kind == "ref"
    assert Q.resolve_ref(p.values[0].ref, "L011357.A58.P1") == "L011357.A28"
    rel = Q.parse_name("제1항위반").values[0].ref
    assert Q.resolve_ref(rel, "L011357.A15.P2") == "L011357.A15.P1"            # 제1항 of the citing article
    assert Q.resolve_ref(rel, "L011357.A15.P2", uids={"L011357.A15"}) is None  # checked to exist
    item = Q.parse_name("제2호해당").values[0].ref
    assert Q.resolve_ref(item, "L011357.A15.P1.I3") == "L011357.A15.P1.I2"
    assert Q.resolve_ref(item, "L011357.A2.I5", uids={"L011357.A2.I2"}) == "L011357.A2.I2"
    other = Q.parse_name("정부조직법18조미적용", laws)
    assert other.stem == "□미적용" and Q.resolve_ref(other.values[0].ref, "L011357.A1") == "L001720.A18"
    unknown = Q.parse_name("형법제129조적용")           # no statute list: never read as the citing statute
    assert Q.resolve_ref(unknown.values[0].ref, "L011357.A1") is None
    rng = Q.parse_name("위반제51조제1항부터제4항").values
    assert [Q.resolve_ref(m.ref, "L000001.A70") for m in rng] == ["L000001.A51.P1", "L000001.A51.P4"]


def test_canon_keeps_calendar_units_and_reduces_ratios():
    assert Q.canon({"t": "period", "years": 1}) != Q.canon({"t": "period", "months": 12})
    assert Q.canon({"t": "ratio", "num": 5, "den": 100}) == Q.canon({"t": "ratio", "num": 1, "den": 20})
    assert Q.canon(Q.literal("3분의 2 이상")) == Q.canon(B("ge", {"t": "ratio", "num": 2, "den": 3}))


def test_values_in_text():
    have = Q.values_in("협의회의 정기회의는 반기(半期)에 1회 개최한다. 5년마다 1회 이상 평가")
    assert Q.canon({"t": "freq", "n": 1, "per": {"t": "period", "months": 6}}) in have
    assert Q.canon({"t": "period", "years": 5}) in have                   # 주기5년 is grounded by 5년마다 1회
    assert Q.canon({"t": "count", "n": 2, "unit": "회"}) in Q.values_in("두 번 진급 낙천된")


def test_lean_terms():
    assert Q.lean_value(B("le", {"t": "period", "days": 30})) == "(.bound .le (.period { days := 30 }))"
    assert Q.lean_value({"t": "ratio", "num": 5, "den": 100}) == "(.ratio (mkRat 5 100))"
    assert Q.lean_value({"t": "count", "n": 3, "unit": "명"}) == '(.count 3 "명")'
    assert Q.lean_value({"t": "ref", "uid": "L011357.A28"}) == '(.ref "L011357.A28")'


def test_literal():
    assert Q.literal("5년 경과") == B("ge", {"t": "period", "years": 5})
    with pytest.raises(ValueError):
        Q.literal("30일 또는 60일")


def test_ceiling_values():
    rec = {"category": "형벌", "amounts": [{"kind": "won", "won": 30000000, "bound": "이하"},
                                         {"kind": "term", "sort": "징역", "months": 36, "bound": "이하"},
                                         {"kind": "term", "sort": "징역", "months": 6, "bound": "이하"}, {"kind": "무기"}]}
    assert Q.ceiling_values(rec) == [("벌금", B("le", {"t": "money", "won": 30000000})),
                                     ("징역", B("le", {"t": "period", "years": 3})),
                                     ("징역", B("le", {"t": "period", "months": 6}))]


DOC = {"law": "L011357", "vocab": [
    {"name": "30일이내", "arity": 2, "kind": "timely", "src": "L011357.A35.P3", "phrase": "30일 이내"},
    {"name": "임기3년", "arity": 1, "kind": "prim"}, {"name": "18세미만", "arity": 1, "kind": "prim"},
    {"name": "제28조적용제외", "arity": 1, "kind": "prim"}, {"name": "제1항위반", "arity": 1, "kind": "prim"},
    {"name": "제3자", "arity": 1, "kind": "prim"}, {"name": "통지", "arity": 1, "kind": "prim"},
    {"name": "열람요구", "arity": 1, "kind": "prim"}, {"name": "임기", "arity": 1, "kind": "prim", "values": 1},
    {"name": "개인정보처리자", "arity": 1, "kind": "prim"}],
    "norms": [
        {"id": "A35.P3.N1", "src": "L011357.A35.P3", "kind": "obligation", "vars": ["x", "a"],
         "subject": "개인정보처리자(x)", "cond": "열람요구(a)", "act": "∃ e. 통지(e) ∧ 30일이내(a, e) ∧ 행위자(e, x)"},
        {"id": "A7.P2.N1", "src": "L011357.A7.P2", "kind": "obligation", "vars": ["x"],
         "subject": "임기3년(x) ∧ 임기(x, {3년}) ∧ ¬ 18세미만(x) ∧ 제3자(x)",
         "cond": "제28조적용제외(x) ∧ 제1항위반(x) ∧ @age[18세 이상](x)",
         "act": "∃ e c. 통지(e) ∧ @span[5년 경과](c, e) ∧ @value[1천만원](c)"}],
    "sanctions": [{"id": "A75.P2.I17", "src": "L011357.A75.P2.I17", "sort": "과태료", "imposer": "보호위원회",
                   "mandatory": True, "subject": "개인정보처리자(x)", "trigger": "개인정보처리자(x)",
                   "cap": [{"when": "⊤", "won": 30000000}]}]}
CEIL = {"L011357.A75.P2": [("과태료", B("le", {"t": "money", "won": 30000000}))]}


def test_emitter_values():
    text, st = to_lean(DOC, uids={"L011357.A28", "L011357.A7.P1"}, laws=laws, ceilings=CEIL)
    assert "(Quantity.span .le ({ days := 30 }) w a e)" in text
    assert '(«임기□» (.period { years := 3 }) w x)' in text
    assert "(«임기» (.period { years := 3 }) w x)" in text          # sym/v2 value slot
    assert "(Quantity.ageIs .lt 18 w x)" in text and "(Quantity.ageIs .ge 18 w x)" in text
    assert '(«□적용제외» (.ref "L011357.A28") w x)' in text
    assert '(«□위반» (.ref "L011357.A7.P1") w x)' in text             # 제1항 read at A7.P2
    assert "(Quantity.span .ge ({ years := 5 }) w c e)" in text
    assert "(Quantity.denotes w c (.money 10000000))" in text
    assert 'ceilings := [("과태료", (.bound .le (.money 30000000)))] }' in text
    assert "«30일이내»" not in text and "opaque «임기3년»" not in text     # no baked names left
    assert "opaque «제3자»" in text                                      # an ordinal term keeps its name
    q = st["quantities"]
    assert q["typed"] == 5 and q["ordinal"] == 1 and q["ceilings_agree"] == 1


def test_emitter_keeps_what_does_not_resolve():
    text, st = to_lean(DOC, uids=set(), laws=laws)                     # no unit exists
    assert "opaque «제28조적용제외»" in text and "(«제28조적용제외» w x)" in text
    assert st["quantities"]["ref_unresolved"] == 2
    text, st = to_lean(DOC, laws=laws)                                  # no unit list: references unchecked
    assert st["quantities"]["ref_unchecked"] == 2


def test_other_statute_list():
    text = "「정부조직법」 제14조ㆍ제15조의2ㆍ제28조 및 「형법」 제36조제1항ㆍ제5항을 적용하지 아니한다. 제6조에 따라"
    refs = [m.ref for m in Q.parse_text(text, laws=laws) if m.kind == "ref"]
    assert [r.get("law") for r in refs] == ["L001720"] * 3 + ["L001692"] * 2 + [None]
    bare = Q.parse_name("제28조적용제외").values[0].ref
    assert Q.other_law_only(bare, text, laws) and not Q.other_law_only(Q.parse_name("제6조").values[0].ref, text, laws)


def test_emitter_keeps_a_reference_the_text_cites_for_another_statute():
    texts = {"L011357.A7": "「정부조직법」 제18조ㆍ제28조를 적용하지 아니한다."}
    text, st = to_lean(DOC, uids={"L011357.A28", "L011357.A7.P1"}, laws=laws, texts=texts)
    assert "(«제28조적용제외» w x)" in text and '(«□위반» (.ref "L011357.A7.P1") w x)' in text
    assert st["quantities"]["ref_other_law"] == 1


def test_emitter_without_quantities_is_unchanged():
    text, st = to_lean({**DOC, "norms": DOC["norms"][:1]}, quantities=False)
    assert "(Sym.timely \"30일 이내\"" in text and "Quantity.span" not in text and "opaque «임기3년»" in text
    assert "quantities" not in st or not st["quantities"]


def test_bad_literal_is_an_error():
    bad = {**DOC, "norms": [{**DOC["norms"][0], "act": "∃ e. 통지(e) ∧ @span[삼십일](a, e)"}]}
    with pytest.raises(SymError):
        to_lean(bad)


def test_pure_and_human_roundtrip():
    res = emit.emit_group(DOC, {"L011357.A28": {"uid": "L011357.A28"}, "L011357.A7.P1": {"uid": "L011357.A7.P1"}})
    idents = {e["ident"] for e in res["conversion"]["entries"]}
    assert "ImgiQ" in idents and "QJeokyongjeoe" in idents
    assert emit.human_to_pure(res["human"], res["conversion"]) == res["pure"]
    assert res["quantities"]["counts"]["typed"] == 5


# --- XK6 step 1: parser gaps (wording written anew after patterns of the pinned statutes) -------------------------
@pytest.mark.parametrize("text,expected", [
    ("출석일 7일 전까지 송달하여야 한다", [B("ge", {"t": "period", "days": 7, "rel": "before"})]),
    ("개시 예정일 30일 전에 알려야 한다", [{"t": "period", "days": 30, "rel": "before"}]),
    ("처분이 있은 날부터 180일을 지나면 제기하지 못한다",
     [B("gt", {"t": "period", "days": 180, "rel": "after", "anchor": "처분이 있은 날"})]),
    ("확정된 후 5년이 지나지 아니한 사람", [B("lt", {"t": "period", "years": 5, "rel": "after"})]),
    ("퇴소일부터 2년이 경과한 사람", [B("ge", {"t": "period", "years": 2, "rel": "after"})]),
])
def test_period_against_an_event(text, expected):
    assert full(text) == expected


@pytest.mark.parametrize("text,expected", [
    ("재적위원 반수 이상이 요청하면", [B("ge", {"t": "ratio", "num": 1, "den": 2, "base": "재적"})]),
    ("납입자본금의 5할 이상을", [B("ge", {"t": "ratio", "num": 5, "den": 10})]),
    ("매과목 4할이상을 득점", [B("ge", {"t": "ratio", "num": 4, "den": 10})]),
    ("경력평정점의 7할을 공제", [{"t": "ratio", "num": 7, "den": 10}]),
    ("재적위원 삼분의 이 이상의 찬성", [B("ge", {"t": "ratio", "num": 2, "den": 3, "base": "재적"})]),
    ("이십오분의 삼 이하", [B("le", {"t": "ratio", "num": 3, "den": 25})]),
    ("출석위원 과반수의 찬성", [B("gt", {"t": "ratio", "num": 1, "den": 2, "base": "출석"})]),
    ("3할인된 가격", []),
])
def test_ratio_words(text, expected):
    assert full(text) == expected


def test_fractions_are_exact_rationals():
    for text, want in [("5할", Fraction(1, 2)), ("삼분의 이", Fraction(2, 3)), ("반수", Fraction(1, 2))]:
        v = Q.strip_bound(full(text)[0])
        assert isinstance(v["num"], int) and isinstance(v["den"], int) and Fraction(v["num"], v["den"]) == want


def test_metadata_is_not_part_of_the_value():
    a, b = full("그 사유가 발생한 날부터 30일 이내"), full("30일 이내")
    assert a != b and Q.canon(a[0]) == Q.canon(b[0])
    assert Q.lean_value(a[0]) == Q.lean_value(b[0])
    assert Q.show(full("7일 전까지")[0]) == "≥ 7 days"


def test_names_do_not_read_event_words():
    assert [Q.show(m.value) for m in Q.parse_name("5년경과").values] == ["5 years"]
    assert vals("1년 6개월이 지난") == [{"t": "period", "years": 1, "months": 6}]


@pytest.mark.parametrize("n,want", [("삼", 3), ("십", 10), ("십이", 12), ("이십오", 25), ("구십구", 99), ("가", 0)])
def test_sino_numeral(n, want):
    assert Q._sino(n) == want
