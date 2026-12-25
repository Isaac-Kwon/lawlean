# SPDX-License-Identifier: Apache-2.0
"""The general-rule parser of the annexes, on constructed sentences: every kind, and what it must not claim."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
from lawlean.annex import rules  # noqa: E402


def one(sentence):
    status, got, rest = rules.parse_sentence(sentence)
    return status, [(r["kind"], r["modality"], r["params"]) for r in got], rest


CASES = [
    ("reduction", "may", {"fraction": "1/2", "object": "과태료 금액"},
     "부과권자는 다음의 어느 하나에 해당하는 경우에는 제2호의 개별기준에 따른 과태료 금액의 2분의 1 범위에서 그 금액을 줄일 수 있다."),
    ("aggravation", "may", {"fraction": "1/2", "object": "과태료"},
     "부과권자는 다음의 어느 하나에 해당하는 경우에는 제2호에 따른 과태료의 2분의 1 범위에서 그 금액을 늘려 부과할 수 있다."),
    ("repeat_window", "must", {"years": "2"},
     "위반행위의 횟수에 따른 과태료의 가중된 부과기준은 최근 2년간 같은 위반행위로 과태료 부과처분을 받은 경우에 적용한다."),
    ("repeat_count_basis", "must", {"start": "disposition_received", "end": "detected_again"},
     "이 경우 기간의 계산은 위반행위에 대하여 과태료 부과처분을 받은 날과 그 처분 후 다시 같은 위반행위를 하여 적발된 날을 기준으로 한다."),
    ("repeat_count_basis", "must", {"next": "highest_prior_in_window_plus_1", "window_item": "가목"},
     "가목에 따라 가중된 부과처분을 하는 경우 가중처분의 적용 차수는 그 위반행위 전 부과처분 차수(가목에 따른 기간 내에 과태료 부과처분이 "
     "둘 이상 있었던 경우에는 높은 차수를 말한다)의 다음 차수로 한다."),
    ("heaviest", "must", {"by": "heaviest standard"},
     "위반행위가 둘 이상인 경우로서 그에 해당하는 각각의 처분기준이 다른 경우에는 그 중 무거운 처분기준에 따른다."),
    ("sum_of_several", "must", {"mode": "imposed separately"},
     "위반행위가 둘 이상인 경우에는 각 위반행위에 따라 각각 처분한다."),
    ("cap", "must", {"ref": "법 제40조제1항"}, "다만, 늘리는 경우에도 법 제40조제1항에 따른 과태료 금액의 상한을 넘을 수 없다."),
    ("cap", "must", {"value": "6개월"}, "다만, 늘리는 경우에도 그 업무정지 기간은 6개월을 초과할 수 없다."),
    ("floor", "must", {"value": "10만원"}, "이 경우 과태료 금액은 10만원 미만으로 할 수 없다."),
    ("per_unit_addition", "must", {"per": "100", "unit": "제곱미터", "add": "5천원"},
     "면적이 1천제곱미터를 초과하는 경우에는 초과하는 100제곱미터마다 5천원을 가산한다."),
    ("unit_conversion", "must", {"month_days": "30"}, "업무정지 1개월은 30일을 기준으로 한다."),
    ("rounding", "must", {"below": "decimal point", "mode": "down"},
     "행정처분의 기간이 소수점 이하로 산출되는 경우에는 소수점 이하를 버린다."),
    ("proportional_formula", "must", {"factor_a": "업무정지 기간", "factor_b": "1일당 과징금의 금액"},
     "과징금의 금액은 업무정지 기간에 1일당 과징금의 금액을 곱하여 얻은 금액으로 한다."),
    ("exclusion", "must", {"what": "older disposition not counted", "years": "3"},
     "다만, 적발된 날부터 소급하여 3년이 되는 날 전에 한 부과처분은 가중처분의 차수 산정 대상에서 제외한다."),
    ("reference", "must", {"ref": "「시험법 시행규칙」 별표 11"}, "검사 수수료는 「시험법 시행규칙」 별표 11에 따른다."),
]


@pytest.mark.parametrize("kind,modality,params,sentence", CASES)
def test_kind(kind, modality, params, sentence):
    status, got, rest = one(sentence)
    assert status == "full" and not rest
    (k, m, p), = got
    assert (k, m) == (kind, modality) and {x: p.get(x) for x in params} == params


def test_every_kind_has_a_case():
    assert {c[0] for c in CASES} == set(rules.KINDS)


def test_compound_of_several_violations():
    status, got, rest = one(
        "위반행위가 둘 이상인 경우로서 그에 해당하는 각각의 처분기준이 다른 경우에는 그 중 무거운 처분기준에 따르고, 둘 이상의 "
        "처분기준이 모두 업무정지인 경우에는 각 처분기준을 합산한 기간을 넘지 않는 범위에서 무거운 처분기준에 그 처분기준의 2분의 1 범위에서 가중한다.")
    assert status == "full" and [g[0] for g in got] == ["heaviest", "aggravation", "cap"]
    assert got[1][2]["fraction_of"] == "heaviest standard"
    other = one("다만, 둘 이상의 처분기준이 모두 영업정지인 경우에는 각 처분기준을 합산한 기간을 넘지 않는 범위에서 무거운 처분기준에 "
                "각각 나머지 처분기준의 3분의 1을 가중한다.")
    assert other[1][0][2]["fraction_of"] == "each other standard"


@pytest.mark.parametrize("sentence", [
    # a second statement the parser does not know
    "부과권자는 제2호에 따른 과태료의 2분의 1 범위에서 그 금액을 줄일 수 있으며, 위반행위자에게 교육을 명한다.",
    "다만, 늘리는 경우에도 법 제40조에 따른 과태료의 상한을 넘을 수 없고, 분할 납부를 허용한다.",
    "업무정지 1개월은 30일을 기준으로 하되 공휴일은 뺀다.",
])
def test_an_unknown_part_is_never_full(sentence):
    status, got, rest = rules.parse_sentence(sentence)
    assert status != "full" and rest


def test_an_exception_without_its_rule_is_not_full():
    got = rules.parse(["다만, 과태료를 체납하고 있는 위반행위자에 대해서는 그렇지 않다."])
    assert got["segments"][0]["status"] == "partial"


def test_listed_grounds_become_conditions_and_the_exception_attaches():
    got = rules.parse([
        "1. 일반기준",
        "가. 부과권자는 다음의 어느 하나에 해당하는 경우에는 제2호에 따른 과태료의 2분의 1 범위에서 그 금액을 줄일 수 있다. "
        "다만, 과태료를 체납하고 있는 위반행위자에 대해서는 그렇지 않다.",
        "1) 위반행위가 사소한 부주의로 인한 것으로 인정되는 경우",
        "2) 위반상태를 시정한 경우",
        "나. 부과권자는 다음의 어느 하나에 해당하는 경우에는 제2호에 따른 과태료의 2분의 1 범위에서 그 금액을 늘릴 수 있다. "
        "다만, 늘리는 경우에도 법 제9조에 따른 과태료의 상한을 넘을 수 없다.",
        "1) 위반상태의 기간이 6개월 이상인 경우",
    ])
    assert [s["status"] for s in got["segments"]] == ["full", "full", "ground", "ground", "full", "full", "ground"]
    less, exception, more, cap = got["rules"]
    assert [c["mark"] for c in less["conditions"]] == ["1)", "2)"]
    assert exception["applies_to"] == 0 and less["unless"] == exception["conditions"]
    assert more["limit"] == {"kind": "statutory_maximum", "ref": "법 제9조"} == cap["limit"]
    assert rules.status_of(got["segments"]) == "full"


def test_an_announcement_without_items_is_not_full():
    got = rules.parse(["부과권자는 다음의 어느 하나에 해당하는 경우에는 제2호에 따른 과태료의 2분의 1 범위에서 그 금액을 줄일 수 있다."])
    assert got["segments"][0]["status"] == "partial"


def test_slot_terms():
    def term(sentence):
        return rules.slot_term(rules.parse_sentence(sentence)[1][0], 0)
    assert term(CASES[0][3]) == '.mitigate "reduction_ground_0" (1/2 : Rat)'
    assert term("다만, 늘려 부과하는 경우에도 그 금액은 1억 2천만원을 넘을 수 없다.") == ".cap 120000000"
    assert term(CASES[2][3]) is None and term(CASES[7][3]) is None


def test_the_stage_writes_the_records(tmp_path):
    from test_annex_stages import rows_of, script
    line = "위반행위가 둘 이상이면 그 중 무거운 처분기준에 따른다."
    head = {"law_uid": "L000001", "law": "갑법 시행령", "level": "대통령령", "mst": "1", "title": "행정처분 기준(제3조 관련)"}
    (tmp_path / "tables").mkdir()
    (tmp_path / "text").mkdir()
    (tmp_path / "tables/annex_tables.jsonl").write_text(json.dumps(
        {"id": "L000001.T0", **head, "tables": [], "notes": [],
         "general_rules": [{"block": 0, "row": None, "text": "1. 일반기준"}, {"block": 1, "row": None, "text": line}]},
        ensure_ascii=False) + "\n", encoding="utf-8")
    (tmp_path / "text/annexes.jsonl").write_text(json.dumps(
        {"id": "L000001.T0", **head, "blocks": [{"t": "p", "text": "1. 일반기준"}, {"t": "p", "text": line}]},
        ensure_ascii=False) + "\n", encoding="utf-8")
    assert script("annex_rules").main(["--tables", str(tmp_path / "tables"), "--text", str(tmp_path / "text"),
                                       "--cache", str(tmp_path), "--dest", str(tmp_path / "out"), "--plain"]) == 0
    (rec,) = rows_of(tmp_path / "out/annex_rules.jsonl")
    assert rec["status"] == "full" and [r["kind"] for r in rec["rules"]] == ["heaviest"]
    assert (tmp_path / "out/summary.json").is_file()


LESS = "부과권자는 다음의 어느 하나에 해당하는 경우에는 제2호에 따른 과태료의 2분의 1 범위에서 그 금액을 줄일 수 있다."


def grounds(*items):
    got = rules.parse([f"가. {LESS}", *items])
    return got["segments"][0]["status"], got["rules"][0]


@pytest.mark.parametrize("second", [
    "2) 위반상태를 시정한 경우. 다만, 최근 1년 이내에 2회 이상 위반한 자는 제외한다.",
    "2) 최근 1년간 2회 이상 위반한 경우. 이 경우 처분한 날을 기준으로 한다.",
])
def test_an_item_that_says_more_than_a_case_makes_the_rule_partial(second):
    status, rule = grounds("1) 사소한 부주의로 인한 경우", second)
    assert status == "partial" and rule["unparsed"]
    assert [c["of"] for c in rule["conditions"]] == ["listed", "unread"]


@pytest.mark.parametrize("marks", [("1)", "3)"), ("가)", "다)"), ("①", "③")])
def test_a_gap_in_the_numbering_makes_the_rule_partial(marks):
    status, rule = grounds(*[f"{m} 위반상태를 시정한 경우" for m in marks])
    assert status == "partial" and "2" in rule["unparsed"]


def test_a_deleted_item_is_recorded_and_fills_its_number():
    status, rule = grounds("1) 삭제 <2020. 6. 2.>", "2) 위반상태를 시정한 경우")
    assert status == "full" and not rule["unparsed"]
    assert [c["of"] for c in rule["conditions"]] == ["deleted", "listed"]


def test_an_unread_proviso_makes_the_rule_partial():
    got = rules.parse([f"가. {LESS[:LESS.index('다음의')]}제2호에 따른 과태료의 2분의 1 범위에서 그 금액을 줄일 수 있다. "
                       "다만, 분할 납부를 명한 때는 달리 정한다."])
    assert got["rules"][0]["unparsed"]


def test_a_reference_takes_no_earlier_clause():
    status, got, rest = one("갑 분야 기술인의 등급은 「갑법 시행령」 별표 1 제2호에 따르고, 을 분야 기술인의 등급은 「을법 시행령」 별표 5에 따른다.")
    assert status == "full" and [g[2]["ref"] for g in got] == ["「갑법 시행령」 별표 1 제2호", "「을법 시행령」 별표 5"]


def test_the_differing_standards_are_a_condition():
    got = rules.parse_sentence(CASES[5][3])[1][0]
    assert "처분기준이 다른 경우" in got["conditions"][0]["text"]


def test_highest_amount_and_next_step_without_aggravation():
    assert one("위반행위가 둘 이상인 경우에는 제2호에 따른 과태료 금액이 가장 높은 위반행위를 기준으로 부과한다.")[1][0][2]["by"] \
        == "largest amount"
    status, got, _ = one("라목에 따라 부과처분을 하는 경우 부과처분의 적용 차수는 그 위반행위 전 부과처분 차수(라목에 따른 기간 내에 "
                         "과태료 부과처분이 둘 이상 있었던 경우에는 높은 차수를 말한다)의 다음 차수로 한다.")
    assert status == "full" and got[0][2]["next"] == "highest_prior_in_window_plus_1"


@pytest.mark.parametrize("second", ["다만, 각 처분기준을 합산한 기간을 초과할 수 없다.",
                                    "이 경우 각 처분기준을 합산한 기간을 초과할 수 없다."])
def test_a_limit_on_an_unread_sentence_is_partial(second):
    got = rules.parse(["가. 처분권자는 사정에 맞추어 알맞게 정한다. " + second])
    assert [s["status"] for s in got["segments"]] == ["none", "partial"]
    assert got["rules"] and all(r["unparsed"] for r in got["rules"])
