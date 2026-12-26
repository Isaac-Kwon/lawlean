# SPDX-License-Identifier: Apache-2.0
"""The importer of model readings, on constructed sentences and records."""
import json
import sys
from collections import Counter
from fractions import Fraction
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lawlean.annex import rules, rules_model  # noqa: E402


def raw(kind, quote, number=(), conditions=(), except_=(), limit="", of=""):
    return {"kind": kind, "effect": "x", "number": list(number), "of": of, "conditions": list(conditions),
            "except": list(except_), "limit": limit, "modality": "must", "quote": quote}


def one(text, *records, left=""):
    return rules_model.map_sentence(text, {"rules": list(records), "left": left})


@pytest.mark.parametrize("text,number", [("100분의 50을 감경한다.", "1/2"), ("50퍼센트를 감경한다.", "50%"),
                                         ("2분의 1을 감경한다.", "50/100"), ("3천만원을 넘을 수 없다.", "30000000 won"),
                                         ("수수료는 무료로 한다.", "0 won"), ("1천분의 12를 곱한다.", "12/1000"),
                                         ("두 배로 한다.", "2 times")])
def test_the_same_number_in_other_words(text, number):
    assert rules_model.record_number(number) in rules_model.sentence_numbers(text)


def test_a_number_of_a_citation_is_not_stated():
    assert Fraction(2) not in rules_model.sentence_numbers("법 제2조 및 별표 2에 따라 늘릴 수 있다.")


def test_a_wrong_number_refuses_the_record():
    text = "다만, 늘리는 경우에도 법 제9조에 따른 과태료의 상한을 넘을 수 없다."
    records, reasons, refused = one(text, raw("cap", text, ["2 times"], ["늘리는 경우에도"]))
    assert not records and refused[0]["check"] == "number" and reasons


def test_unknown_kind_and_uncopied_words_are_refused():
    text = "사정에 따라 줄일 수 있다."
    assert one(text, raw("bonus", text))[2][0]["check"] == "unknown_kind"
    assert one(text, raw("reduction", "늘릴 수 있다."))[2][0]["check"] == "not_copied"


def test_a_clause_no_record_holds_is_reported():
    text = ("그 처분이 정지일 때에는 2분의 1 범위에서 줄일 수 있고, 취소(가목의 경우는 제외한다)인 경우에는 "
            "전 처분이 정지일 경우 감경할 수 있다.")
    records, reasons, _ = one(text, raw("reduction", text, ["1/2"], ["그 처분이 정지일 때"],
                                        ["가목의 경우는 제외한다"]))
    assert records and [c for c, _ in reasons] == ["clause", "clause"]


def test_left_makes_the_sentence_partial():
    text = "2분의 1 범위에서 줄일 수 있으며 따로 정한다."
    assert one(text, raw("reduction", text, ["1/2"]), left="따로 정한다")[1] == [("left", "따로 정한다")]


@pytest.mark.parametrize("kind,text,want", [
    ("reduction", "그 금액의 2분의 1 범위에서 줄일 수 있다.", {"object": "그 금액", "fraction": "1/2", "mode": "up_to"}),
    ("reduction", "과태료를 100분의 50을 감경한다.", {"fraction": "50/100", "mode": "exact"}),
    ("repeat_window", "최근 3년간 같은 위반행위에 적용한다.", {"years": "3", "same": "same violation"}),
    ("repeat_count_basis", "가목에 따라 처분하는 경우 그 전 차수의 다음 차수로 한다.",
     {"next": "prior_plus_1", "window_item": "가목"}),
    ("unit_conversion", "1개월은 30일로 본다.", {"month_days": "30"}),
    ("rounding", "100원 미만은 버린다.", {"below": "100원", "mode": "down"}),
    ("cap", "가중한 기간은 6개월을 초과할 수 없다.", {"object": "기간", "value": "6개월"}),
    ("replacement", "허가취소인 경우에는 3개월 이상의 영업정지 처분으로 감경할 수 있다.",
     {"from": "허가취소", "to": "영업정지 처분", "value": "3개월", "mode": "at_least",
          "upper": "not stated"}),
    ("base_amount", "1일당 과징금의 금액은 직전 3개 사업연도의 평균 매출액을 기준으로 정한다.",
     {"of": "1일당 과징금의 금액", "basis": "직전 3개 사업연도의 평균 매출액", "years": "3", "average": "yes"}),
    ("per_unit_addition", "초과하는 매 1장당 100원을 가산한다.", {"per": "1", "unit": "장", "add": "100원"}),
    ("proportional_formula", "과징금은 1일당 금액에 정지 일수를 곱하여 산정한다.",
     {"factor_a": "1일당 금액", "factor_b": "정지 일수"}),
])
def test_parameters_come_from_the_korean_words(kind, text, want):
    records, _, refused = one(text, raw(kind, text))
    assert not refused and records[0]["params"] == want and not records[0]["_note"]


@pytest.mark.parametrize("kind,text", [
    ("repeat_window", "최근 1년(가목의 것은 5년)간의 것에 적용한다."),
    ("sum_of_several", "무거운 처분기준에 나머지 각각의 처분기준의 2분의 1을 더하여 처분한다."),
    ("exclusion", "지정취소를 할 수 있다."),
    ("other", "따로 계산한다."),
])
def test_what_cannot_be_mapped_is_partial(kind, text):
    records, _, _ = one(text, raw(kind, text))
    assert records[0]["_note"]


@pytest.mark.parametrize("thing", ["처분기준", "과태료 금액", "영업정지 기간", "기간"])
def test_an_addition_to_the_heaviest_is_marked_so(thing):
    head = "긴" if thing == "기간" else "무거운"
    text = f"가장 {head} {thing}의 2분의 1까지 늘릴 수 있다."
    assert one(text, raw("aggravation", text, ["1/2"]))[0][0]["params"]["object"] == "heaviest standard"


def test_must_and_may_from_the_korean():
    text = "가장 중한 처분기준에 따르며, 2분의 1 범위에서 가중할 수 있다."
    records, _, _ = one(text, raw("heaviest", "가장 중한 처분기준에 따르며"),
                        raw("aggravation", "2분의 1 범위에서 가중할 수 있다.", ["1/2"]))
    assert [r["modality"] for r in records] == ["must", "may"]


# ---- reading runs and the merge --------------------------------------------------------------------------------------
READ = "처분권자는 사정을 보아 그 기간의 2분의 1까지만 덜어 줄 수 있다."
PATTERN = "1개월은 30일로 본다."
UNREAD = "처분권자는 형편에 맞추어 알맞게 정한다."
PROVISO = "다만, 과태료 총액은 법 제84조제1항에 따라 1억원을 초과할 수 없다."
CEILING = "다만, 늘리는 경우에도 법 제9조에 따른 과태료의 상한을 넘을 수 없다."


def reading_run(tmp_path, entries):
    (tmp_path / "out").mkdir(parents=True)
    keys = [{"id": i, "annex": "A", "text": t} for i, (t, _) in enumerate(entries)]
    outs = [{"id": i, "calc": True, "rules": r, "left": "", "sure": 0.9} for i, (_, r) in enumerate(entries)]
    for path, rows in ((tmp_path / "key.jsonl", keys), (tmp_path / "out" / "part1.jsonl", outs)):
        path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows), encoding="utf-8")
    return rules_model.Readings([tmp_path])


def merged(tmp_path, lines, entries):
    got = rules.parse(lines)
    for x in got["segments"] + got["rules"]:
        x["where"] = "general_rules"
    stats, log = Counter(), []
    rules_model.merge("A", got, reading_run(tmp_path, entries), stats, log)
    return got, stats, log


def test_model_records_are_added_and_pattern_sentences_kept(tmp_path):
    got, stats, _ = merged(tmp_path, ["가. " + READ, "나. " + PATTERN],
                           [(READ, [raw("reduction", READ, ["1/2"])]), (PATTERN, [raw("reduction", PATTERN)])])
    assert [(r["kind"], r["origin"]) for r in got["rules"]] == [("unit_conversion", "pattern"), ("reduction", "model")]
    model = got["rules"][1]
    assert model["source"] == READ and model["sentence_id"] == 0 and not model["unparsed"]
    assert got["segments"][0]["status"] == "full" and stats["model.sentences.kept_pattern"] == 1


def test_a_proviso_needs_the_sentence_before_it(tmp_path):
    entries = [(READ, [raw("reduction", READ, ["1/2"])])]
    got, _, _ = merged(tmp_path / "read", ["가. " + READ + " " + PROVISO], entries)
    assert [s["status"] for s in got["segments"]] == ["full", "full"] and not any(r["unparsed"] for r in got["rules"])
    got, _, _ = merged(tmp_path / "unread", ["가. " + UNREAD + " " + PROVISO], entries)
    assert got["segments"][1]["status"] == "partial"
    for x in got["segments"] + got["rules"]:
        x["where"] = "general"


def test_a_ceiling_on_a_raise_needs_no_sentence_before_it(tmp_path):
    got, _, _ = merged(tmp_path, ["가. " + UNREAD + " " + CEILING], [(READ, [raw("reduction", READ, ["1/2"])])])
    assert [s["status"] for s in got["segments"]] == ["none", "full"]


def test_listed_grounds_are_joined_and_a_gap_is_partial(tmp_path):
    lead = "처분권자는 다음 각 목의 어느 하나에 해당하면 그 기간의 2분의 1까지만 덜어 줄 수 있다."
    entries = [(lead, [raw("reduction", lead, ["1/2"])])]
    got, _, _ = merged(tmp_path / "all", ["가. " + lead, "1) 실수인 경우", "2) 고친 경우"], entries)
    assert [c["of"] for c in got["rules"][0]["conditions"]] == ["listed", "listed"]
    assert [s["status"] for s in got["segments"]] == ["full", "ground", "ground"]
    got, _, _ = merged(tmp_path / "gap", ["가. " + lead, "1) 실수인 경우", "3) 고친 경우"], entries)
    assert got["rules"][0]["unparsed"] and got["segments"][0]["status"] == "partial"


# ---- faults found by reading fully read records ----------------------------------------------------------------------
def test_a_fraction_of_the_increase_is_not_the_reductions():
    text = "그 금액을 감경 또는 면제하거나 2분의 1의 범위에서 늘릴 수 있다."
    for quote in ("그 금액을 감경 또는 면제하거나", text):
        records, _, _ = one(text, raw("reduction", quote), raw("aggravation", "2분의 1의 범위에서 늘릴 수 있다", ["1/2"]))
        assert "fraction" not in records[0]["params"] and records[0]["_note"]
        assert records[1]["params"]["fraction"] == "1/2" and not records[1]["_note"]


def test_a_coordinated_fraction_is_shared():
    text = "2분의 1 범위에서 가중하거나 감경할 수 있다."
    records, _, _ = one(text, raw("aggravation", "2분의 1 범위에서 가중", ["1/2"]), raw("reduction", "감경할 수 있다"))
    assert [r["params"]["fraction"] for r in records] == ["1/2", "1/2"] and not any(r["_note"] for r in records)


@pytest.mark.parametrize("bound", ["이하의 범위에서", "이내에서", "범위에서"])
def test_a_bounded_amount_is_up_to(bound):
    text = f"과징금의 100분의 50 {bound} 감액할 수 있다."
    assert one(text, raw("reduction", text, ["50/100"]))[0][0]["params"]["mode"] == "up_to"


def test_an_exact_amount_beside_a_bound_is_partial():
    text = "정한 범위를 보아 과징금의 100분의 50을 감액한다."
    records, _, _ = one(text, raw("reduction", text, ["50/100"]))
    assert records[0]["params"]["mode"] == "exact" and records[0]["_note"]


def test_a_replacement_by_a_range():
    text = "지정취소인 경우에는 3개월 이상 1년 이하의 업무정지로 감경할 수 있다."
    record = one(text, raw("replacement", text, ["3 months", "1 year"], ["지정취소인 경우"]))[0][0]
    assert (record["params"]["min"], record["params"]["max"], record["params"]["mode"]) == ("3개월", "1년", "range")
    assert not record["_note"]


@pytest.mark.parametrize("kind,text", [
    ("replacement", "허가취소는 3개월을 더한 뒤의 영업정지로 감경할 수 있다."),
    ("reduction", "처분을 감경할 수 있고, 따로 3개월의 기간을 더할 수 있다."),
])
def test_a_number_that_reaches_no_parameter_is_partial(kind, text):
    assert one(text, raw(kind, text, ["3 months"]))[0][0]["_note"]


@pytest.mark.parametrize("named", ["제1호", "제1호와 제2호", "제1호 및 제3호"])
def test_setting_a_provision_aside_is_not_a_reference(named):
    text = f"{named}에도 불구하고 따로 계산한다."
    records, _, refused = one(text, raw("reference", f"{named}에도 불구하고"), raw("other", "따로 계산한다"))
    assert [r["kind"] for r in records] == ["other"] and records[0]["sets_aside"] == f"{named}에도 불구하고"
    assert refused[0]["check"] == "derogation"


def test_an_aside_does_not_lend_its_number():
    text = "그 기간의 2분의 1 범위에서 가중(가중한 영업정지 기간은 6개월을 초과할 수 없다)하거나 감경할 수 있다."
    record = one(text, raw("reduction", text, ["1/2"]))[0][0]
    assert record["params"]["fraction"] == "1/2" and record["params"]["object"] != "heaviest standard"
    assert record["_note"]                                        # the 6개월 of the aside has no record of its own


def test_a_subtraction_takes_its_share():
    text = "평균액의 100분의 30에 해당하는 금액을 뺀다."
    assert one(text, raw("reduction", text, ["30/100"]))[0][0]["params"]["fraction"] == "30/100"


def test_a_percent_step_is_in_its_own_words():
    text = "초과 1%마다 업무정지기간을 3일씩 가산한다."
    record = one(text, raw("per_unit_addition", text, ["3 days"]))[0][0]
    assert record["params"]["per"] == "1" and not record["_note"]


def test_a_replacement_value_before_the_name_of_the_licence():
    text = "면허취소인 경우에는 6개월의 면허정지 처분으로 감경할 수 있다."
    assert one(text, raw("replacement", text, ["6 months"]))[0][0]["params"]["value"] == "6개월"


# ---- faults found by the graded sample --------------------------------------------------------------------------------
def test_the_lesser_of_two_ceilings_is_partial():
    text = "각 기간을 합산한 기간과 6개월 중 짧은 기간을 한도로 영업정지를 늘릴 수 있다."
    record = one(text, raw("cap", text, ["6 months"]))[0][0]
    assert record["_note"] and record["params"].get("ref") != "영"


def test_a_sum_of_pay_items_is_not_a_sum_over_violations():
    text = "이 경우에는 기본급과 가산금을 합산한 총액을 지급한다."
    assert one(text, raw("sum_of_several", text))[0][0]["_note"]


def test_the_heaviest_named_before_the_quote():
    text = "그 중 무거운 처분의 기준에 따르되 2분의 1의 범위에서 가중하여 처분한다."
    record = one(text, raw("aggravation", "2분의 1의 범위에서 가중하여 처분한다", ["1/2"]))[0][0]
    assert record["params"]["object"] == "heaviest standard"


def test_up_to_a_period_of_that_share():
    text = "그 처분기준의 2분의 1 기간까지 경감할 수 있다."
    assert one(text, raw("reduction", text, ["1/2"]))[0][0]["params"]["mode"] == "up_to"


@pytest.mark.parametrize("name", ["활동정지", "허가취소"])
def test_the_whole_name_of_the_new_sanction(name):
    text = f"위반이 되풀이되면 {name}로 한다."
    assert one(text, raw("replacement", text))[0][0]["params"]["to"] == name


def test_a_cap_keeps_its_limit_and_its_condition():
    text = "업무정지인 경우에는 그 기간은 1년을 초과할 수 없다."
    reading = {"rules": [{"kind": "cap", "number": [], "quote": text, "conditions": ["업무정지인 경우에는"]}]}
    (got,), _, _ = rules_model.map_sentence(text, reading)
    assert got["limit"] == {"kind": "fixed", "value": "1년"} and got["conditions"][0]["text"] == "업무정지인 경우에는"


@pytest.mark.parametrize("text, what", [
    ("특정지역의 경우에는 감경할 수 없다.", "no reduction"), ("이 경우에는 줄일 수 없다.", "no reduction"),
    ("2분의 1 미만으로 줄일 수 없다.", "excluded")])
def test_no_reduction_is_read_from_the_words(text, what):
    reading = {"rules": [{"kind": "exclusion", "number": [], "quote": text}]}
    (got,), _, _ = rules_model.map_sentence(text, reading)
    assert got["params"]["what"] == what


def test_a_bar_on_one_ground_does_not_bar_every_reduction():
    text = "이 경우에는 초범을 사유로 감경할 수 없다."
    got = one(text, raw("exclusion", text, conditions=["이 경우에는"]))[0]
    assert got[0]["params"] == {"what": "no reduction on one ground", "ground": "초범"}
    text = "체납한 경우에는 줄일 수 없다."
    got = one(text, raw("exclusion", text, conditions=["체납한 경우"]))[0]
    assert got[0]["params"] == {"what": "no reduction"}


class _Reading:
    """The readings of two constructed sentences."""

    def __init__(self, by_text):
        self.by_text = by_text

    def get(self, annex, text):
        records = self.by_text.get(text)
        return records and {"run": "r", "id": text[:2], "reading": {"rules": records, "left": ""}}


def test_a_clause_the_patterns_did_not_read_keeps_the_model_record_of_it():
    first = "100원 미만의 끝자리 금액은 이를 세지 아니하고 버린다 할 것이다."
    second = "다만, 각 부과금액을 합한 금액을 넘을 수 없으며, 법 제9조에 적힌 만큼까지만 부과한다."
    got = rules.parse([f"{first} {second}"])
    assert got["segments"][1]["status"] == "partial"
    for x in got["segments"] + got["rules"]:
        x["where"] = "general"
    readings = _Reading({first: [raw("exclusion", first, conditions=["100원 미만의 끝자리 금액은"])],
                         second: [raw("cap", second, limit="법 제9조에 적힌 만큼까지만")]})
    rules_model.merge("A", got, readings, Counter(), [])
    assert got["segments"][0]["status"] == "full"
    assert any(r["origin"] == "model" and r["source"] == second for r in got["rules"])


def test_the_disposition_of_an_earlier_offence_is_not_what_is_replaced():
    text = "등록취소인 경우 전 차수의 처분이 영업정지일 경우 영업정지 처분으로 감경할 수 있다."
    records, reasons, _ = one(text, raw("replacement", text, conditions=["등록취소인 경우"]))
    assert ("params", "what is replaced depends on an earlier disposition") in records[0]["_note"]
