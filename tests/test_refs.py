"""참조 추출기 회귀 테스트. 실행: python -m pytest tests  (또는 python tests/test_refs.py)"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from lawlean.graph.refs import Ctx, iter_definitions, iter_refs  # noqa: E402

NAMES = {"개인정보보호법": "P", "개인정보보호법시행령": "PV", "형법": "C"}


def refs(text, ctx=None):
    from lawlean.corpus.ids import normalize_title
    ctx = ctx or Ctx("SELF", "PARENT", "PARENT", (10, 0), 2)
    return [(r.law_id, r.parts) for r in iter_refs(text, ctx, lambda n: NAMES.get(normalize_title(n))) if r.kind == "ref"]


def A(n, b=0):
    return ("article", n, b)


def P(n):
    return ("paragraph", n, 0)


def I(n, b=0):
    return ("item", n, b)


def test_external_and_list():
    assert refs("「개인정보 보호법」 제15조제1항제2호 또는 제3호") == [
        ("P", [A(15), P(1), I(2)]), ("P", [A(15), P(1), I(3)])]


def test_internal_fill_current_position():
    assert refs("제2항에 따른") == [("SELF", [A(10), P(2)])]
    assert refs("제3호에 해당하는") == [("SELF", [A(10), P(2), I(3)])]


def test_same_law_subordinate():
    r = refs("「개인정보 보호법」 제23조에 따른 정보나 같은 법 시행령 제19조제1호")
    assert r[1] == ("PV", [A(19), I(1)])


def test_same_paragraph_follows_last_ref():
    r = refs("법 제17조제1항제2호에 해당하지 아니함에도 같은 항 제1호를 위반하여")
    assert r == [("PARENT", [A(17), P(1), I(2)]), ("PARENT", [A(17), P(1), I(1)])]


def test_not_refs():
    assert refs("별지 제2호서식의 신고서") == []
    assert refs("법률 제20427호 특별법") == []
    assert refs("영 별표 4 제3호 및 제4호에 따른") == []


def test_relative():
    r = refs("전조제1항의 규정을 준용한다")
    assert r == [("SELF", [A(9), P(1)])]


def test_division_then_among():
    r = refs("「형법」 제2편제30장 협박의 죄 중 제283조제1항ㆍ제2항")
    assert r[1:] == [("C", [A(283), P(1)]), ("C", [A(283), P(2)])]


def test_definitions():
    d = list(iter_definitions('"개인정보"란 살아 있는 개인에 관한 정보로서 (이하 이 조에서 "가명정보"라 한다)'))
    assert [(x["term"], x["form"], x["scope_hint"]) for x in d] == [
        ("개인정보", "main", None), ("가명정보", "abbr", "article")]





# ---- 판례 참조조문 / 참조판례 ----
from lawlean.corpus.precedent_refs import parse_ref_articles, parse_ref_cases  # noqa: E402


def test_precedent_old_version():
    r = list(parse_ref_articles("구 예금자보호법(1997. 12. 31. 법률 제5492호로 개정되어 1998. 9. 16. "
                                "법률 제5556호로 개정되기 전의 것) 제2조 제2호 (라)목"))
    assert (r[0].law_name, r[0].old, r[0].cutoff, r[0].cutoff_mode) == ("예금자보호법", True, "1998-09-16", "before")
    assert r[0].parts == [A(2), I(2), ("subitem", 4, 0)]


def test_precedent_groups_and_inherit():
    r = list(parse_ref_articles("가.소득세법 제4조 제3항 / 나. 소득세법시행령 제45조 제1항, 제46조"))
    assert [(x.group, x.law_name, x.parts[0][1]) for x in r] == [
        (1, "소득세법", 4), (2, "소득세법시행령", 45), (2, "소득세법시행령", 46)]


def test_precedent_cases():
    c = list(parse_ref_cases("대법원 1986.1.21 선고 85도2514 판결, 1986.6.10 선고 86도700 판결"))
    assert [(x["court"], x["date"], x["case_no"]) for x in c] == [
        ("대법원", "1986-01-21", "85도2514"), ("대법원", "1986-06-10", "86도700")]


if __name__ == "__main__":
    for k, v in list(globals().items()):
        if k.startswith("test_"):
            v()
            print("ok", k)
