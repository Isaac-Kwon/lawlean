# SPDX-License-Identifier: Apache-2.0
"""The longer sentence forms of the general rules, each with a near miss that must not be read."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lawlean.annex import rules  # noqa: E402


def read(sentence):
    status, got, rest = rules.parse_sentence(sentence)
    assert status == "full", (status, rest)
    return got


def brief(got):
    return [(r["kind"], r["modality"], r["params"].get("fraction_of"), r["params"].get("mode"),
             r["params"].get("fraction") or r["params"].get("value") or r["params"].get("ref")) for r in got]


def not_read(sentence, *kinds):
    """The sentence is not read in full, and no record of these kinds comes out of it."""
    status, got, _ = rules.parse_sentence(sentence)
    assert status != "full", [r["kind"] for r in got]
    if kinds:
        assert not {r["kind"] for r in got} & set(kinds)


def phrases(rec, key="conditions"):
    return [c["text"] for c in rec.get(key) or []]


# ---- several violations: the heaviest standard raised -----------------------------------------------------------
SAME = "다만, 둘 이상의 처분기준이 모두 업무정지인 경우에는 "


def test_each_other_standard_added_with_a_ceiling_in_front():
    got = read(SAME + "6개월의 범위에서 무거운 처분기준에 나머지 처분기준의 2분의 1을 더하여 처분한다.")
    assert brief(got) == [("aggravation", "must", "each other standard", "add", "1/2"),
                          ("cap", "must", None, None, "6개월")]
    assert got[0]["scope"] == "several violations all 업무정지"


@pytest.mark.parametrize("head", [
    "각 처분기준을 합산한 기간과 1년을 넘지 않는 범위에서 ",
    "각 처분기준을 합산한 기간(1년을 초과하는 경우에는 1년을 말한다)을 넘지 않는 범위에서 ",
    "각 처분기준을 합산한 기간과 1년 중 짧은 기간을 한도로 "])
def test_two_ceilings_of_the_raised_standard(head):
    got = read(SAME + head + "무거운 처분기준의 2분의 1 범위에서 가중할 수 있다.")
    assert brief(got) == [("aggravation", "may", "heaviest standard", "up_to", "1/2"),
                          ("cap", "must", None, None, "sum of the separate standards"),
                          ("cap", "must", None, None, "1년")]
    assert got[1]["limit"] == {"kind": "sum_of_parts"}


def test_a_bracket_that_names_another_ceiling_is_not_read():
    not_read(SAME + "각 처분기준을 합산한 기간(1년을 초과하는 경우에는 6개월을 말한다)을 넘지 않는 범위에서 "
             "무거운 처분기준의 2분의 1 범위에서 가중할 수 있다.", "aggravation", "cap")


@pytest.mark.parametrize("target", ["가벼운 처분기준의"])
def test_a_fraction_of_something_else_is_not_read(target):
    head = "무거운 처분기준에 " if target.startswith("가벼운") else ""
    not_read(SAME + head + target + " 2분의 1 범위에서 가중할 수 있다.", "aggravation")


def test_a_kind_of_sanction_outside_the_list_is_not_read():
    not_read("다만, 둘 이상의 처분기준이 모두 경고인 경우에는 무거운 처분기준의 2분의 1 범위에서 가중할 수 있다.", "aggravation")


def test_money_that_stands_in_for_a_period_is_not_read():
    not_read(SAME + "각 처분기준에 따른 과징금을 합산한 금액을 넘지 않는 범위에서 무거운 처분기준에 해당하는 과징금 금액의 "
             "2분의 1 범위에서 가중할 수 있다.", "aggravation", "cap")


def test_heaviest_then_raised_with_a_ceiling_in_the_next_clause():
    got = read("위반행위가 둘 이상인 경우에는 그 중 무거운 처분기준에 따르며, 둘 이상의 처분기준이 같은 영업정지인 경우에는 "
               "무거운 처분기준의 2분의 1까지 가중할 수 있되, 각 처분기준을 합산한 기간이나 1년을 초과할 수 없다.")
    assert [r["kind"] for r in got] == ["heaviest", "aggravation", "cap", "cap"]
    assert [r["params"].get("value") for r in got[2:]] == ["sum of the separate standards", "1년"]


def test_the_same_standard_is_a_condition():
    got = read("위반행위가 둘 이상인 경우로서 그에 해당하는 각각의 처분기준이 같은 경우에는 무거운 처분기준의 2분의 1까지 "
               "가중할 수 있다.")
    assert got[0]["scope"] == "several violations with the same standard" and phrases(got[0])


def test_ceiling_given_by_the_statute_after_the_raise():
    got = read("다만, 둘 이상의 처분기준이 같은 자격정지인 경우에는 무거운 처분기준의 2분의 1까지 늘려 처분할 수 있되, "
               "법 제11조의3에 따른 자격정지 기간의 상한을 넘을 수 없다.")
    assert got[1]["limit"] == {"kind": "statutory_maximum", "ref": "법 제11조의3"}


def test_heaviest_and_raised_in_one_clause():
    got = read("하나의 행위로 둘 이상의 위반행위가 발생한 경우 그 중 무거운 처분의 기준에 따르되, 2분의 1의 범위에서 가중하여 처분한다.")
    assert [r["kind"] for r in got] == ["heaviest", "aggravation"]
    not_read("하나의 행위로 둘 이상의 위반행위가 발생한 경우 그 중 무거운 처분의 기준에 따르되, 2분의 1의 범위에서 감경하여 처분한다.",
             "aggravation", "reduction")


def test_a_proviso_about_a_warning_leaves_the_sentence_partial():
    status, got, rest = rules.parse_sentence(
        "다만, 둘 이상의 처분기준이 모두 업무정지인 경우에는 무거운 처분기준의 2분의 1 범위에서 가중할 수 있고, "
        "둘 이상의 처분기준 중 경고가 포함되어 있는 경우에는 경고를 따로 정하여 부과할 수 있다.")
    assert status == "partial" and "경고" in rest and all(r["unparsed"] for r in got)


# ---- floors and ceilings of an increase or a reduction ----------------------------------------------------------
@pytest.mark.parametrize("sentence, ref", [
    ("다만, 가중하는 경우에도 법 제32조 각 항에서 정한 최고액을 넘을 수 없다.", "법 제32조"),
    ("이 경우 늘리는 경우에도 영업정지의 총 기간은 법 제49조제1항에서 정한 기간을 초과할 수 없다.", "법 제49조제1항"),
    ("다만, 늘려 부과하는 경우에도 과태료 금액의 총액은 법 제30조제1항에 따른 과태료 금액의 상한을 넘을 수 없다.", "법 제30조제1항")])
def test_statutory_ceiling_of_a_raise(sentence, ref):
    got = read(sentence)
    assert [(r["kind"], r["limit"]["kind"], r["limit"]["ref"]) for r in got] == [("cap", "statutory_maximum", ref)]


def test_a_ceiling_from_the_annex_itself_is_not_a_statutory_maximum():
    not_read("다만, 가중하는 경우에도 부당이득금의 3배를 초과할 수 없다.", "cap")
    status, got, _ = rules.parse_sentence("다만, 가중하는 경우에도 제2호에 따른 금액을 넘을 수 없다.")
    assert not [r for r in got if (r.get("limit") or {}).get("kind") == "statutory_maximum"]


def test_period_ceiling_of_a_raise_but_not_of_the_increment():
    assert brief(read("이 경우 늘릴 때에도 그 기간은 6개월을 초과할 수 없다.")) == [("cap", "must", None, None, "6개월")]
    not_read("이 경우 늘리는 경우에도 그 늘리는 기간은 6개월을 초과할 수 없다.", "cap")


def test_reductions_together():
    got = read("이 경우 감경 사유를 여러 개 적용하는 경우에도 총감경액은 그 과태료 금액의 100분의 75를 넘을 수 없다.")
    assert got[0]["limit"] == {"kind": "reduction_at_most", "value": "75/100"}
    got = read("위반행위에 대하여 다목 및 라목에 따른 과태료 감경사유가 중복되는 경우에도 감경되는 과태료 금액의 총액은 "
               "제2호의 개별기준에 따른 과태료 금액의 2분의 1을 넘을 수 없다.")
    assert phrases(got[0]) and got[0]["limit"]["kind"] == "reduction_at_most"
    not_read("위반행위에 대하여 다목에 따른 과태료 감경사유가 중복되는 경우에도 감경되는 과태료 금액의 총액은 "
             "100만원을 넘을 수 없다.", "cap")


def test_floor_after_reduction_needs_the_same_amount():
    assert read("감경 후의 과태료 금액이 100만원 미만이 된 경우에는 100만원으로 부과한다.")[0]["kind"] == "floor"
    not_read("감경 후의 과태료 금액이 100만원 미만이 된 경우에는 50만원으로 부과한다.", "floor")


def test_floor_and_ceiling_of_the_amount():
    assert read("이 경우 과태료 금액의 하한은 10만원으로 한다.")[0]["kind"] == "floor"
    assert read("이 경우 과징금의 총액의 상한은 1억원으로 한다.")[0]["kind"] == "cap"
    not_read("이 경우 과태료 금액의 하한은 다음과 같이 한다.", "floor")


def test_a_floor_or_ceiling_word_that_was_not_read_is_marked():
    got = rules.parse(["다만, 과태료의 하한은 따로 정한다."])
    n = rules.mark_limits(got["segments"], got["rules"])
    assert n == 1 and [r["kind"] for r in got["rules"]] == ["floor"] and got["rules"][0]["unparsed"]
    fine = rules.parse(["상한일수는 30일로 한다."])
    assert rules.mark_limits(fine["segments"], fine["rules"]) == 0


# ---- other forms ------------------------------------------------------------------------------------------------
def test_part_of_a_day_is_dropped():
    got = read("업무정지 처분기간을 산정할 때 1일 미만은 처분기간에서 제외한다.")
    assert (got[0]["kind"], got[0]["params"]["below"], got[0]["params"]["mode"]) == ("rounding", "1일", "down")
    not_read("업무정지 처분기간을 산정할 때 1일 미만은 1일로 본다.", "rounding")


def test_raise_or_lower_a_suspension_without_naming_the_object():
    got = read("처분이 업무정지인 경우에는 그 2분의 1 범위에서 가중하거나 감경할 수 있다.")
    assert sorted(r["kind"] for r in got) == ["aggravation", "reduction"]
    not_read("처분이 경고인 경우에는 그 2분의 1 범위에서 가중하거나 감경할 수 있다.", "aggravation", "reduction")


# ---- carried conditions -----------------------------------------------------------------------------------------
def test_announced_grounds_keep_the_case_named_before():
    got = read("처분권자는 위반행위가 고의가 아닌 경우로서 다음의 사유를 고려하여 그 처분기준의 2분의 1의 범위에서 감경할 수 있다.")
    assert [t for t in phrases(got[0]) if "고려" in t] == []


def test_a_lead_that_admits_the_case_is_a_condition_of_the_next_clause():
    got = read("위반행위가 사소한 부주의로 인한 것으로 인정되는 경우에는 그 처분이 업무정지인 경우에는 그 2분의 1 범위에서 "
               "감경할 수 있다.")
    assert phrases(got[0])[0].endswith("인정되는 경우") and len(phrases(got[0])) == 2


def test_the_second_sentence_takes_the_conditions_of_the_reduction_before():
    got = rules.parse(["위반행위가 사소한 부주의로 인한 경우에는 과태료 금액의 2분의 1 범위에서 감경할 수 있다. 이 경우 그 처분이 "
                       "업무정지인 경우에는 그 처분기준의 2분의 1 범위에서 감경할 수 있다."])
    rules.qualify(got["segments"], got["rules"])
    second = got["rules"][-1]
    assert any("사소한 부주의" in t for t in phrases(second))


@pytest.mark.parametrize("text", ["신체장해가 둘 이상 있는 경우에는 한 등급 높게 배상한다.", "그 비용은 따로 계상한다.",
                                  "표를 투하한 후 끌줄을 잡는다."])
def test_a_verb_with_the_same_syllables_is_no_floor_or_ceiling(text):
    got = rules.parse([text])
    assert rules.mark_limits(got["segments"], got["rules"]) == 0


def test_the_sum_as_ceiling_of_a_raise():
    got = read("다만, 가중하는 경우에도 각 처분기준을 합산한 기간을 초과할 수 없다.")
    assert got[0]["limit"] == {"kind": "sum_of_parts"}
    not_read("다만, 가중하는 경우에도 각 처분기준을 곱한 기간을 초과할 수 없다.", "cap")


def test_a_share_of_each_standard_is_kept_as_written():
    got = read(SAME + "무거운 처분기준에 각각의 처분기준의 2분의 1 범위에서 가중할 수 있다.")
    assert got[0]["params"]["fraction_of"] == "each standard"
