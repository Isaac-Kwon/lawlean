# SPDX-License-Identifier: Apache-2.0
"""Regression tests for reference-extraction defects found by scripts/verify_refs.py (review of statute text)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lawlean.corpus.ids import normalize_title  # noqa: E402
from lawlean.graph.refs import Ctx, iter_refs  # noqa: E402

NAMES = {"행정심판법": "H", "민사소송법": "M", "협동조합기본법": "C", "형법": "F"}


def A(n, b=0):
    return ("article", n, b)


def P(n):
    return ("paragraph", n, 0)


def refs(text, ctx=None):
    ctx = ctx or Ctx("SELF", "PARENT", "PARENT", (221, 0), 1)
    return [(r.law_id, r.parts) for r in iter_refs(text, ctx, lambda n: NAMES.get(normalize_title(n)))
            if r.kind == "ref" and r.parts]


def test_particle_after_a_parenthetical_is_not_this_law():
    text = '건강보험공단(이하 "공단"이라 한다)이 법 제4조에 따라'
    assert refs(text) == [("PARENT", [A(4)])]


def test_this_law_still_read():
    assert refs("이 법 제4조에 따라") == [("SELF", [A(4)])]
    assert refs("(이 법 제4조에 따른 것을 말한다)") == [("SELF", [A(4)])]


def test_list_goes_on_after_a_long_parenthetical():
    text = ('「행정심판법」 제10조(위원의 제척ㆍ기피ㆍ회피)(이 경우 "위원장"은 "중앙선거관리위원회 또는 시ㆍ도선거관리'
            '위원회"로 본다), 제15조(선정대표자), 제16조(청구인의 지위 승계)제2항부터 제4항까지')
    assert refs(text) == [("H", [A(10)]), ("H", [A(15)]), ("H", [A(16)]), ("H", [A(16), P(2)]), ("H", [A(16), P(4)])]


def test_reference_inside_a_parenthetical_does_not_change_the_list():
    text = "「행정심판법」 제10조(「형법」 제3조를 적용하는 경우를 포함한다) 및 제15조"
    assert refs(text) == [("H", [A(10)]), ("F", [A(3)]), ("H", [A(15)])]


def test_division_of_another_law_covers_the_parenthetical_range():
    text = "법 제4장(제22조부터 제29조까지)에 따른 치료명령에 관하여는 제7조를 준용한다."
    assert refs(text) == [("PARENT", [A(22)]), ("PARENT", [A(29)]), ("SELF", [A(7)])]


def test_among_needs_a_division_or_law_text_not_a_new_clause():
    text = "「협동조합 기본법」에 따라 설립된 낙농 관련 협동조합 중 제5조에 따른 낙농진흥회"
    assert refs(text) == [("SELF", [A(5)])]
    assert refs("「형법」 제2편제30장 협박의 죄 중 제283조") == [("F", [A(283)])]


def test_previous_article_counts_branch_articles():
    ctx = Ctx("SELF", None, None, (6, 0), None, articles=[(5, 0), (5, 2), (6, 0)])
    assert refs("전조의 규정", ctx) == [("SELF", [A(5, 2)])]
    assert refs("전조제1항", ctx) == [("SELF", [A(5, 2), P(1)])]
    assert refs("전2조", ctx) == [("SELF", [A(5)])]


def test_qualifiers_keep_a_list_together():
    assert refs("「형법」 제34조제1항 본문ㆍ제3항 및 같은 조 제4항") == [
        ("F", [A(34), P(1)]), ("F", [A(34), P(3)]), ("F", [A(34), P(4)])]


def test_declared_short_names():
    ctx = Ctx("SELF", None, None, (3, 0), None, aliases={"법": "L", "고용보험법": "E", "고용보험법 시행령": "ED"})
    assert refs("법 제5조 및 고용보험법 시행령 제10조, 제19조", ctx) == [
        ("L", [A(5)]), ("ED", [A(10)]), ("ED", [A(19)])]


def test_bare_mok_continues_a_list():
    ctx = Ctx("SELF", None, None, (3, 0), None)
    assert refs("제5조제1호가목 및 나목", ctx)[-1] == ("SELF", [A(5), ("item", 1, 0), ("subitem", 2, 0)])
    assert refs("같은 호 다목", ctx) == []
    assert refs("과목 및 품목의 다목적 이용", ctx) == []


def test_older_delegation_wording():
    found = [r.extra["to"] for r in iter_refs("대통령령이 정하는 바에 의하여 조례가 정한다. 이 규칙이 정하는",
                                               Ctx("S", None, None, (1, 0)), lambda n: None) if r.kind == "delegation"]
    assert found == ["대통령령", "조례"]


def test_quoted_this_law_and_crime_lists():
    assert refs('"이 법 제22조"로 본다') == [("SELF", [A(22)])]
    assert refs("「형법」 제2편제7장 공무원의 직무에 관한 죄 중 제122조") == [("F", [A(122)])]


# --- G7.4: a bare law name is a known title or ends in a law-name suffix; a free phrase never is ---
def _placeholder_resolve(name):
    """As Laws.resolve of the rule extractors: an unknown name stays as "X「name」", which is truthy."""
    return NAMES.get(normalize_title(name)) or f"X「{name}」"


def _named(text, resolve=_placeholder_resolve):
    ctx = Ctx("SELF", None, None, (5, 0), 1)
    return [(r.law_name, r.law_id, r.via) for r in iter_refs(text, ctx, resolve) if r.kind == "ref" and r.parts]


def test_free_phrases_before_an_article_are_no_law_name():
    for lead in ["정당한 사유 없이", "정당한 이유없이", "공정거래위원회는", "도시지역에서", "도시지역 밖에서", "과실로",
                 "보험회사가", "총포 및 화약류에 관하여", "거짓이나 그 밖의 부정한 방법으로", "관리권자는",
                 "제133조제3항을 준용하는", "근로자가 퇴직할 때에", "공인회계사로서"]:
        got = _named(f"{lead} 제5조를 위반한 자")
        assert got and all(x == (None, "SELF", "internal") for x in got), (lead, got)


def test_free_phrase_is_no_law_name_with_a_plain_resolver_either():
    assert _named("정당한 사유 없이 제5조를 위반한 자", lambda n: None) == [(None, "SELF", "internal")]


def test_known_title_and_suffix_names_still_read():
    assert _named("민사소송법 제5조") == [("민사소송법", "M", "ext")]
    assert _named("정당한 사유 없이 형법 제5조를 위반") == [("형법", "F", "ext")]
    got = _named("그 밖의 치료감호법 제5조")
    assert got[0][0] == "치료감호법" and got[0][2] == "ext"
