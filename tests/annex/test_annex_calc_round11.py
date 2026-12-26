# SPDX-License-Identifier: Apache-2.0
"""A sanction set for a numbered violation or as a multiple of the step before, a share of each standard, a ceiling of
each part, and a share a sentence names that no record holds."""
from fractions import Fraction

from lawlean.annex import calc_rules, calc_steps
from test_annex_calc import record, table


def susp(n, unit="개월", action="영업정지"):
    return {"type": "suspension", "action": action, "period": [{"value": str(n), "unit": unit}],
            "value": f"{action} {n}{unit}"}


CANCEL = {"type": "action", "action": "등록취소", "value": "등록취소"}
STEPS = record(table([(["가. 갑"], "1차", susp(1)), (["가. 갑"], "2차", susp(3)), (["가. 갑"], "3차", CANCEL),
                      (["나. 을"], "1차", susp(2)), (["나. 을"], "2차", susp(4)), (["나. 을"], "3차", CANCEL)]))


def ask(rec=STEPS, rules_=(), segments=(), row="가.", column="3차", unit="action", facts=None, **more):
    q = {"id": "q", "annex": "L000001.T0", "unit": unit, "row": [row], "column": [column], "facts": facts or {}, **more}
    return calc_rules.answer(q, rec, {"segments": list(segments), "rules": list(rules_)}, True)


def rule(kind, source, **params):
    return {"kind": kind, "params": params, "source": source, "origin": "pattern"}


TWICE = "등록취소인 경우에는 등록취소 전 차수의 행정처분이 영업정지이면 그 처분기준의 2배 이하의 영업정지로 감경할 수 있다."
STEP = {**rule("step_replacement", TWICE, to="영업정지", times="2", of_step="previous", previous="영업정지",
               mode="up_to", **{"from": "등록취소"}), "modality": "may",
        "conditions": [{"text": TWICE.split("할 수")[0], "of": "inline"}]}


def test_a_cancellation_is_replaced_by_a_multiple_of_the_step_before():
    held = {"status": "partial", "text": TWICE, "rules": ["step_replacement"]}
    got = ask(rules_=[STEP], segments=[held], facts={"reduce": True})
    assert (got["status"], got["value"], got["unit"], got["otherwise"]) == ("range", "0..6", "개월", "등록취소"), got
    assert ask(rules_=[STEP], segments=[held])["value"] == "등록취소"


AT_FOUR = "같은 위반행위로 최근 3년간 4회 위반인 경우에는 지정 취소한다."
FOUR = rule("step_sanction", AT_FOUR, count="4", years="3", sanction="지정 취소")


def test_a_sanction_of_a_later_violation_releases_an_earlier_one():
    released = calc_steps.released({"rules": [FOUR], "segments": [{"status": "partial", "text": AT_FOUR}]}, 2)
    assert released["segments"][0]["status"] == "full"
    kept = calc_steps.released({"rules": [FOUR], "segments": [{"status": "partial", "text": AT_FOUR}]}, 4)
    assert kept["segments"][0]["status"] == "partial"


def test_the_sanction_of_the_numbered_violation_needs_the_earlier_ones_in_time():
    priors = [{"years_ago": 1, "ordinal": 3}]
    got = ask(rules_=[FOUR], column="3차", facts={"offence": {"count": 4, "priors": priors}})
    assert got["status"] in ("value", "refused")
    old = ask(rules_=[FOUR], column="3차", facts={"offence": {"count": 4, "priors": [{"years_ago": 5, "ordinal": 3}]}})
    assert old["status"] == "refused"


def several(mode_of, f="1/2"):
    return [rule("heaviest", "무거운 처분기준에 따른다.", by="heaviest standard"),
            {**rule("aggravation", "무거운 기준에 각각의 처분기준의 2분의 1 범위에서 가중할 수 있다.", object="heaviest standard",
                    fraction=f, fraction_of=mode_of, mode="up_to"), "modality": "may", "scope": "several violations"}]


def test_a_share_of_each_standard_has_two_readings():
    got = ask(rules_=several("each standard"), column="1차", unit="susp", b={"row": ["나."]},
              facts={"combine": "heaviest", "combine_extra": True})
    assert got["status"] == "conditional", got
    assert sorted(c["value"] for c in got["cases"]) == ["2..5/2", "2..7/2"]     # the annex states no sum as a limit


def test_a_share_no_record_holds_refuses():
    lost = "둘 이상이면 무거운 기준에 나머지 기준의 2분의 1을 더하여 처분한다."
    got = ask(rules_=[rule("sum_of_several", lost, how="summed")], column="1차", unit="susp", b={"row": ["나."]},
              facts={"combine": "sum"})
    assert got["status"] == "refused" and "share" in got["reason"], got
    assert calc_steps.shares("100분의 50과 2분의 1") == {Fraction(1, 2)}


def test_a_ceiling_of_each_part_does_not_cut_a_sum():
    money = lambda n: record(table([(["가. 갑"], "금액", {"type": "money", "value": str(n), "unit": "원"})]))
    cap = {**rule("cap", "심사에 대한 것은 각각 190만원을 초과할 수 없다.", object="each part", each_of="심사에 대한 것은",
                  part_cap="190만원")}
    assert ask(money(1000), [cap], column="금액", unit="원")["value"] == "1000"
    assert ask(money(3000000), [cap], column="금액", unit="원")["status"] == "refused"


def test_how_violations_are_counted_is_named_with_earlier_ones():
    how = rule("repeat_count_basis", "분야별로 위반 횟수를 적용한다.", counted_per="분야")
    got = ask(rules_=[how, rule("repeat_window", "최근 1년간 적용한다.", years="1", same="same violation")], column="2차",
              facts={"offence": {"count": 2, "priors": [{"years_ago": 0.1, "ordinal": 1}]}})
    assert any("apart by field" in g["why"] for g in got["open_grounds"]), got


def test_a_ceiling_of_a_named_row_does_not_stand_over_another_row():
    money = {"type": "money", "value": "63000", "unit": "원"}
    rec = record(table([(["압력용기"], "금액", money), (["가열로"], "금액", money)]))
    cap = {"kind": "cap", "params": {}, "source": "10㎥ 이상인 압력용기의 검사수수료는 6만원에 1만원을 더하되, 25만원을 초과할 수 없다.",
           "unparsed": "not read", "origin": "mark"}
    other = ask(rec, [cap], row="가열로", column="금액", unit="원")
    assert (other["status"], other["value"]) == ("value", "63000"), other
    assert ask(rec, [cap], row="압력용기", column="금액", unit="원")["status"] == "refused"


def test_a_word_of_an_inner_item_picks_one_row_only():
    money = lambda n: {"type": "money", "value": str(n), "unit": "원"}
    rec = record(table([(["가. 시설 1) 세차장 설비"], "금액", money(10)), (["나. 장비 2) 정비소 설비"], "금액", money(20))]))
    assert ask(rec, column="금액", row="세차장 설비", unit="원")["value"] == "10"
    two = record(table([(["가. 시설 1) 세차장 설비"], "금액", money(10)), (["나. 장비 1) 세차장 설비"], "금액", money(10))]))
    assert ask(two, column="금액", row="세차장 설비", unit="원")["status"] == "refused"


def test_what_a_bare_value_leaves_out_is_named():
    rec = record(table([(["가. 액화가스(원/톤)", ""], "금액", {"type": "money", "value": "5", "unit": "원"})]))
    got = ask(rec, column="금액", row="가.", unit="원")
    assert any("원/톤" in d for d in got["doubts"]) and any("empty" in d for d in got["doubts"]), got
