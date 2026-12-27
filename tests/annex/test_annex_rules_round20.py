# SPDX-License-Identifier: Apache-2.0
"""A rule about named items limits those items alone, and the range of an extra payment is no ceiling."""
from collections import Counter

from lawlean.annex import rules, rules_forms


def held(step, kind, text, params=None):
    record = rules._rec(kind, "must", **(params or {}))
    record.update(source=text, path=["1."], origin="model")
    got = {"segments": [{"path": ["1."], "text": text, "status": "full", "rules": [kind]}], "rules": [record]}
    step("A", got, Counter(), [])
    return got


def test_ceiling_of_one_item_is_held_to_it():
    got = held(rules_forms.hold_items, "cap", "제2호라목에 대한 과태료의 금액은 1천만원을 넘지 못한다.", {"value": "1천만원"})
    [r] = got["rules"]
    assert r["conditions"] == [{"mark": "", "text": "제2호라목", "of": "items"}] and not r["unparsed"]


def test_items_that_cannot_be_placed_refuse_the_record():
    got = held(rules_forms.hold_items, "cap",
               "과태료를 늘려 부과하더라도 제2호가목 및 나목에 대한 과태료의 금액은 1천만원을 넘지 못한다.", {"value": "1천만원"})
    assert got["rules"][0]["unparsed"].startswith("not held: items")
    assert got["segments"][0]["status"] == "partial"


def test_reference_to_a_sibling_sentence_is_no_item():
    got = held(rules_forms.hold_items, "cap", "다만, 가중하는 경우에도 가목 및 나목에 따른 기간은 1년을 넘지 못한다.", {"value": "1년"})
    assert not got["rules"][0]["conditions"] and not got["rules"][0]["unparsed"]


def test_range_of_an_extra_payment_is_no_ceiling():
    text = "해당 공무원에게는 월 300,000원의 범위에서 지방자치단체의 조례로 정하는 금액을 추가로 지급할 수 있다."
    got = held(rules_forms.drop_extra_ceilings, "cap", text, {"value": "300,000원"})
    assert got["rules"] == [] and got["segments"][0]["status"] == "partial" and got["segments"][0]["rules"] == []


def test_ceiling_of_an_addition_to_the_amount_stays():
    got = held(rules_forms.drop_extra_ceilings, "cap", "가산하는 경우에도 총액은 500만원을 넘을 수 없다.", {"value": "500만원"})
    assert len(got["rules"]) == 1


def under(lead, item, kind="aggravation"):
    record = rules._rec(kind, "must", object="처분")
    record.update(source=item, path=["1.", "라.", "1)"], origin="pattern")
    got = {"segments": [{"path": ["1.", "라."], "text": lead, "status": "full", "rules": []},
                        {"path": record["path"], "text": item, "status": "full", "rules": [kind]}], "rules": [record]}
    rules_forms.take_lead_modality("A", got, Counter(), [])
    return got["rules"][0]["modality"]


def test_item_under_a_power_is_a_power():
    assert under("처분을 다음의 구분에 따라 늘리거나 줄일 수 있다.", "처분기준일수의 2분의 1의 범위에서 늘리거나 줄일 것.") == "may"


def test_item_that_orders_stays_an_order():
    assert under("처분을 가중할 수 있다.", "고의로 위반한 경우에는 반드시 가중처분하여야 한다.") == "must"


def test_item_under_a_silent_lead_keeps_its_own():
    assert under("처분은 다음의 구분에 따른다.", "처분기준일수의 2분의 1을 가중한다.") == "must"


def test_heaviest_item_that_ends_the_licence():
    got = rules.parse_annex({"general_rules": [{"text": "1. 일반기준"}, {
        "text": "가. 가장 무거운 위반행위에 대한 처분기준이 등록말소인 경우에는 등록말소처분을 한다."}]})
    [r] = [r for r in got["rules"] if r["kind"] == "heaviest"]
    assert r["conditions"][0]["text"] == "가장 무거운 위반행위에 대한 처분기준이 등록말소인 경우"


def test_lead_read_by_its_items_keeps_no_record_of_its_own():
    lead = "같은 사업자가 둘 이상의 위반행위를 한 경우에는 다음의 기준에 따라 처분한다."
    other = rules._rec("other", "must", text=lead)
    other.update(source=lead, path=["1."], origin="model")
    got = {"segments": [{"path": ["1."], "text": lead, "status": "partial", "rules": ["other"]},
                        {"path": ["1.", "1)"], "text": "x", "status": "full", "rules": []}], "rules": [other]}
    rules_forms.drop_read_leads("A", got, Counter(), [])
    assert got["rules"] == [] and got["segments"][0]["status"] == "full"


def mended(kind, text, params, conditions=()):
    record = rules._rec(kind, "must", conditions=[{"mark": "", "text": x, "of": "inline"} for x in conditions], **params)
    record.update(source=text, path=["1."], origin="model")
    got = {"segments": [{"path": ["1."], "text": text, "status": "full", "rules": [kind]}], "rules": [record]}
    rules_forms.mend_forms("A", got, Counter(), [])
    return got


def test_share_for_each_ground_is_not_one_share():
    got = mended("reduction", "각 사유마다 제2호에서 정한 금액의 4분의 1씩 감경한다.", {"fraction": "1/4", "mode": "exact"})
    assert got["rules"][0]["params"]["mode"] == "per_ground"


def test_heaviest_and_a_share_of_each_of_the_rest():
    got = mended("aggravation", "중한 처분기준에 나머지 행정처분기준의 2분의 1씩을 더하여 처분한다.", {"fraction": "1/2", "mode": "exact"})
    assert got["rules"][0]["params"]["fraction_of"] == "each other standard"


def test_every_ending_of_the_list_is_replaced():
    text = "영업허가취소 또는 등록취소, 영업장 폐쇄 처분인 경우에는 6개월의 영업정지로 가볍게 할 수 있다."
    got = mended("replacement", text, {"from": "폐쇄", "to": "영업정지", "value": "6개월"})
    assert [r["params"]["from"] for r in got["rules"]] == ["폐쇄", "영업허가취소", "등록취소"]


def test_refusal_to_lift_is_no_exclusion():
    got = mended("exclusion", "정지처분 기간에 대하여는 집행을 면제하지 아니한다.", {"what": "excluded"})
    assert got["rules"] == [] and got["segments"][0]["status"] == "partial"


def test_choice_of_measure_is_no_heaviest_rule():
    got = mended("heaviest", "초과부과금은 두 항목별로 산정한 금액 중 높은 금액으로 한다.", {"by": "largest amount"})
    assert got["rules"] == []


def test_included_cases_are_no_condition():
    got = mended("repeat_window", "최근 5년간 처분을 받은 경우(신고를 위반한 경우를 포함하며)에 적용한다.", {"years": "5"},
                 ["신고를 위반한 경우를 포함하며"])
    assert got["rules"][0]["conditions"] == []


def test_substitute_in_brackets_does_not_confine_the_base():
    got = mended("base_amount", "금액은 연간매출액(제한을 받은 경우에는 지역 매출액으로 한다)을 기준으로 한다.",
                 {"basis": "연간매출액"}, ["제한을 받은 경우에는"])
    assert got["rules"][0]["conditions"] == [] and got["segments"][0]["status"] == "partial"


def test_both_tables_referred_to():
    text = "그 징계기준은 「가 규칙」 별표 1 또는 「나 규칙」 별표 1을 준용한다."
    got = mended("reference", text, {"ref": "「나 규칙」 별표 1"})
    assert [r["params"]["ref"] for r in got["rules"]] == ["「나 규칙」 별표 1", "「가 규칙」 별표 1"]


def test_arrears_inside_the_case_bar_the_reduction():
    text = "다음의 어느 하나에 해당하는 경우로서 위반행위자가 과태료를 체납하고 있지 않은 경우에는 그 금액을 줄일 수 있다."
    record = rules._rec("reduction", "may", conditions=[{"mark": "", "of": "inline", "text":
                        "다음의 어느 하나에 해당하는 경우로서 위반행위자가 과태료를 체납하고 있지 않은 경우에는"}])
    record.update(source=text, path=["1."], origin="pattern")
    got = {"segments": [{"path": ["1."], "text": text, "status": "full", "rules": ["reduction"]}], "rules": [record]}
    rules_forms.hold_arrears("A", got, Counter(), [])
    assert [c["text"] for c in record["conditions"]] == ["다음의 어느 하나에 해당하는 경우"]
    assert [c["text"] for c in record["unless"]] == ["과태료를 체납하고 있는 위반행위자"]


def test_arrears_sentence_of_its_own_bars_the_reduction_beside_it():
    record = rules._rec("reduction", "may")
    record.update(source="줄일 수 있다.", path=["1."], origin="pattern")
    bar = "다만, 과태료를 체납하고 있는 경우에는 그러하지 아니한다."
    got = {"segments": [{"path": ["1."], "text": bar, "status": "none", "rules": []}], "rules": [record]}
    rules_forms.hold_arrears("A", got, Counter(), [])
    assert record["unless"] and got["segments"][0]["status"] == "full"


def test_window_from_the_end_of_the_earlier_measure_is_typed_and_not_computed():
    got = rules.parse_annex({"general_rules": [{"text": "1. 일반기준"}, {"text":
        "가. 제2호나목의 참여제한 횟수 누적에 따른 참여제한 기간은 이전의 참여제한 기간이 끝난 날부터 5년 이내에 같은 참여제한 사유로 "
        "적발된 경우에 적용한다."}]})
    [r] = got["rules"]
    assert r["params"]["counted_from"] == "end_of_previous_measure" and r["unparsed"].startswith("not read by the calc")


def linked(first, second, value="6개월"):
    raise_ = rules._rec("aggravation", "may", fraction="1/2")
    cap = rules._rec("cap", "must", value=value)
    cap.update(limit={"kind": "fixed", "value": value})
    for r, text in ((raise_, first), (cap, second)):
        r.update(source=text, path=["1.", "가."], origin="pattern")
    got = {"segments": [{"path": ["1.", "가."], "text": t, "status": "full", "rules": []} for t in (first, second)],
           "rules": [raise_, cap]}
    rules_forms.link_ceilings("A", got, Counter(), [])
    return got["rules"]


RAISE = "둘 이상의 처분기준이 모두 사업정지인 경우에는 무거운 처분기준의 2분의 1 범위에서 가중할 수 있다."


def test_ceiling_with_this_case_limits_the_raise_before_it():
    assert linked(RAISE, "이 경우 각 처분기준을 합산한 기간은 6개월을 넘을 수 없다.")[1]["applies_to"] == 0


def test_ceiling_of_its_own_stays_unlinked():
    assert linked(RAISE, "사업정지 기간은 6개월을 넘을 수 없다.")[1].get("applies_to") is None


def test_sum_or_number_is_two_ceilings():
    got = linked(RAISE, "이 경우 각 처분기준을 합산한 기간이나 1년을 초과할 수 없다.", "1년")
    assert [r["limit"]["kind"] for r in got[1:]] == ["fixed", "sum_of_parts"]
    assert [r["applies_to"] for r in got[1:]] == [0, 0]


def test_lead_over_items_and_case_of_the_standard_are_two_conditions():
    text = "다음의 어느 하나에 해당하는 경우로서 처분기준이 사업정지인 경우에는"
    record = rules._rec("reduction", "may", fraction="1/2")
    record.update(source=text, path=["1."], origin="pattern", conditions=[{"mark": "", "text": text}])
    rules_forms.link_ceilings("A", {"segments": [], "rules": [record]}, Counter(), [])
    assert [c["text"] for c in record["conditions"]] == ["다음의 어느 하나에 해당하는 경우로서", "처분기준이 사업정지인 경우에는"]


def test_computed_amount_over_the_ceiling_of_the_act_is_that_ceiling():
    text = ("가목부터 사목까지의 규정에 따라 산정된 벌금상당액이 법에 따라 산정된 벌금액의 상한을 초과하는 경우에는 "
            "법에 따라 산정된 벌금액의 상한을 벌금상당액으로 본다.")
    got = rules.parse_annex({"general_rules": [{"mark": "1.", "text": text}], "notes": []})
    [r] = [r for r in got["rules"] if r["kind"] == "cap"]
    assert r["limit"] == {"kind": "statutory_maximum", "ref": "법에 따라 산정된 벌금액의 상한"} and not r["unparsed"]


def test_in_case_of_raising_is_no_condition_of_the_ceiling():
    text = "이 경우 늘릴 때에도 그 기간은 6개월을 초과할 수 없다."
    record = rules._rec("cap", "must", value="6개월")
    record.update(source=text, path=["1."], origin="model", conditions=[{"mark": "", "text": "이 경우 늘릴 때에도"}])
    rules_forms.link_ceilings("A", {"segments": [], "rules": [record]}, Counter(), [])
    assert record["conditions"] == []


def test_subject_of_the_sentence_is_no_factor():
    record = rules._rec("proportional_formula", "must", factor_a="과징금의 금액은 사용정지의 기간", factor_b="1일당 금액")
    record.update(source="x", path=["1."], origin="model")
    rules_forms.link_ceilings("A", {"segments": [], "rules": [record]}, Counter(), [])
    assert record["params"]["factor_a"] == "사용정지의 기간"


def test_disposition_for_each_is_no_added_period():
    got = held(rules_forms.say_how, "sum_of_several", "위반행위가 둘 이상인 경우에는 각 위반행위에 따라 각각 처분한다.")
    assert got["rules"][0]["params"]["how"] == "separately"


def test_stated_total_and_fines_imposed_each_are_added():
    for text in ("둘 이상의 처분기준이 모두 업무정지인 경우에는 그 정지기간을 합산한다.",
                 "위반행위가 둘 이상인 경우에는 각각 과태료를 부과한다."):
        assert held(rules_forms.say_how, "sum_of_several", text)["rules"][0]["params"]["how"] == "added"


def test_longer_measure_and_the_excess_is_no_sum():
    text = "업무정지기간이 품목업무정지 기간보다 길거나 같을 때에는 업무정지처분을 하고, 짧을 때에는 두 처분을 병과한다."
    got = held(rules_forms.say_how, "sum_of_several", text)
    assert got["rules"][0]["unparsed"].startswith("not held") and got["segments"][0]["status"] == "partial"


def read(*texts):
    return [r for t in texts for r in rules.parse_sentence(t)[1]]


def test_reduction_of_a_cancellation_to_a_range_is_read_beside_the_share():
    text = ("이 경우 그 처분기준이 운행 제한인 경우에는 그 처분기준의 2분의 1의 범위에서 줄일 수 있고, 승인 취소인 경우에는 "
            "6개월 이상 1년 이하의 운행 제한으로 줄일 수 있다.")
    assert rules.parse_sentence(text)[0] == "full"
    assert [r["kind"] for r in read(text)] == ["reduction", "replacement"]


def test_reduction_said_again_in_square_brackets_is_two_reductions():
    text = ("처분권자는 그 처분기준의 2분의 1 범위에서 감경[그 처분이 등록취소인 경우에는 6개월의 영업정지 처분으로의 감경을 "
            "말한다]할 수 있다.")
    assert rules.parse_sentence(text)[0] == "full"
    assert [r["kind"] for r in read(text)] == ["reduction", "replacement"]


def test_heaviest_and_up_to_a_share_of_each_other_is_no_plain_sum():
    text = ("위반사항이 둘 이상인 경우에는 그 중 무거운 행정처분의 기준에 따르되, 그 행정처분의 기준이 업무정지에 해당하는 경우에는 "
            "무거운 처분의 업무정지기간에 가벼운 처분의 업무정지기간별로 2분의 1 범위에서 합산·가중하여 행정처분을 한다.")
    got = read(text)
    assert [r["kind"] for r in got] == ["heaviest", "aggravation"]
    assert got[1]["params"]["fraction_of"] == "each other standard" and got[1]["params"]["mode"] == "up_to"


def test_items_that_are_weighed_are_grounds():
    got = rules.parse_annex({"general_rules": [
        {"mark": "1.", "text": "다음의 사유를 고려하여 과징금 금액의 2분의 1 범위에서 이를 감경할 수 있다."},
        {"mark": "1)", "text": "석탄의 수급 사정"}], "notes": []})
    [r] = got["rules"]
    assert [c["of"] for c in r["conditions"]] == ["listed"] and not r["unparsed"]


def limited(share):
    reduction = rules._rec("reduction", "may", fraction=share, mode="up_to")
    cap = rules._rec("cap", "must", value="1/2 of the standard reduction")
    cap.update(limit={"kind": "reduction_at_most", "value": "1/2"})
    for r, text in ((reduction, "줄일 수 있다."), (cap, "감경의 범위는 2분의 1을 넘을 수 없다.")):
        r.update(source=text, path=["1."], origin="pattern")
    got = {"segments": [{"path": ["1."], "text": cap["source"], "status": "full", "rules": ["cap"]}],
           "rules": [reduction, cap]}
    rules_forms.link_ceilings("A", got, Counter(), [])
    return got["rules"][1]["kind"]


def test_limit_on_reductions_that_cannot_bind_is_no_ceiling():
    assert limited("1/2") == "other" and limited("7/10") == "cap"


def test_notwithstanding_is_no_condition_of_a_ceiling():
    cap = rules._rec("cap", "must", value="10억원")
    cap.update(source="x", path=["1."], origin="pattern", conditions=[{"mark": "", "text": "나목에도 불구하고"}])
    rules_forms.link_ceilings("A", {"segments": [], "rules": [cap]}, Counter(), [])
    assert cap["conditions"] == []


def test_repeated_while_proceedings_run_is_heaviest_and_a_share_of_each_other():
    text = ("행정처분을 하기 위한 절차가 진행되는 기간에 반복하여 같은 사항을 위반한 경우에는 그 위반횟수를 기준으로 그 중 "
            "무거운 처분기준에 나머지 행정처분기준의 2분의 1씩을 더하여 처분한다.")
    assert [r["kind"] for r in read(text)] == ["heaviest", "aggravation"]


def test_amount_taken_off_is_no_exclusion():
    record = rules._rec("exclusion", "must", what="excluded")
    record.update(source="벌금을 부과받은 경우에는 과징금 금액에서 벌금에 해당하는 금액을 뺀 금액을 부과한다.", path=["1."], origin="model")
    rules_forms.link_ceilings("A", {"segments": [], "rules": [record]}, Counter(), [])
    assert record["unparsed"].startswith("not held")
