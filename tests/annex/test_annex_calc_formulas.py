# SPDX-License-Identifier: Apache-2.0
"""What a query computes itself (its operators and constants), alternatives it lists, and the newer cell types.
Hand-made tables only."""
from lawlean.annex import calc_rules
from test_annex_calc import FINES, cond, rec, record, table, won
from test_annex_calc_queries import susp

PROSE = "과징금은 위반금액의 100분의 30에 365일 중 위반일수의 비율을 곱한 금액으로 하되, 1개월은 30일을 기준으로 한다."
TEXT = {"id": "L000001.T0", "blocks": [{"t": "p", "text": PROSE}]}
SHARE = {"quote": "위반금액의 100분의 30", "value": 0.3}
YEAR = {"quote": "365일 중 위반일수의 비율", "value": 365}


def ask(query, rows=FINES, rules_=(), segments=(), text=TEXT, given=True):
    q = {"id": "q", "annex": "L000001.T0", **query}
    return calc_rules.answer(q, record(table(rows)), {"segments": list(segments), "rules": list(rules_)}, given,
                             text=text)


def formula(compute, **more):
    return ask({"compute": compute, **more})


def test_numbers_and_signs_are_taken():
    got = ask({"unit": "원", "row": ["가."], "column": ["1차"], "compute": ["*", ["/", "a", 4], 2.5]})
    assert (got["status"], got["value"]) == ("value", "625000")
    assert [c["from"] for c in got["constants"]] == ["query, not checked"] * 2


def test_a_shape_that_is_not_known_is_refused_in_words():
    for bad, words in (((["pow", "a", 2]), "unknown operator"), (["div", "a"], "takes 2"), (5 == 5, "not a number"),
                       (["mul", "a", {"n": 1}], "given"), ([], "operation is"), (["mul", "a", "x"], "not a number")):
        got = ask({"unit": "원", "row": ["가."], "column": ["1차"], "compute": bad})
        assert got["status"] == "refused" and words in got["reason"] and "Error" not in got["reason"], got["reason"]


def test_a_formula_from_the_text_with_every_constant_quoted():
    got = formula(["*", ["*", {"given": 100_000_000, "unit": "원"}, SHARE], ["/", {"given": 73, "unit": "일"}, YEAR]])
    assert (got["status"], got["value"], got["unit"]) == ("value", "6000000", "원")
    assert got["formula_from_text"] and got["review_candidate"]
    assert [c["from"] for c in got["constants"]] == ["the question", "quoted from the annex", "the question",
                                                     "quoted from the annex"]


def test_a_constant_is_refused_without_its_quote():
    base = {"given": 100, "unit": "원"}
    for bad, words in ((0.3, "bare number"), ({"quote": "위반금액의 100분의 40", "value": 0.4}, "not in the text"),
                       ({"quote": "위반금액의 100분의 30", "value": 0.4}, "does not state"),
                       ({"quote": "30", "value": 30}, "too short")):
        got = formula(["*", base, bad])
        assert got["status"] == "refused" and words in got["reason"], got["reason"]
    assert "not in the text" in ask({"compute": ["*", base, SHARE]}, text=None)["reason"]
    assert formula(["*", "a", SHARE])["status"] == "refused"              # "a" is a looked-up value, not a formula


def test_an_alternative_lists_each():
    got = formula(["*", {"given": 100, "unit": "원"},
                   {"either": [{"given": 1}, {"given": 2}, {"given": 3}], "name": "the number of months"}])
    assert got["status"] == "conditional" and [c["value"] for c in got["cases"]] == ["100", "200", "300"]
    assert got["cases"][1]["assume"][0]["condition"] == "the number of months is 2"


def test_an_amount_not_stated_leaves_the_upper_end_open():
    got = formula(["+", {"given": 100, "unit": "원"}, ["unstated", "성과보수"]])
    assert (got["value"], got["open_above"]) == ("100..", True)
    assert formula(["*", {"given": 100, "unit": "원"}, ["unstated", "x"]])["status"] == "refused"


def test_an_unknown_count_of_one_of_two_violations():
    rows = [(["가. 갑"], "1차", susp(1)), (["가. 갑"], "2차", susp(2)), (["나. 을"], "1차", susp(3)),
            (["나. 을"], "2차", susp(4))]
    window = rec("repeat_window", params={"years": "1"})
    heaviest = rec("heaviest", "무거운 처분기준에 따른다.")
    got = ask({"unit": "susp", "row": ["가."], "column": ["1차"], "b": {"row": ["나."], "column": ["1차"]},
               "facts": {"combine": "heaviest", "offence": {"count": "unknown", "of": "b",
                                                            "priors": [{"years_ago": "unknown"}]}}},
              rows=rows, rules_=[window, heaviest])
    assert got["status"] == "conditional", got["reason"]
    assert [c["value"] for c in got["cases"]] == ["4", "3"]


def test_a_warning_beside_a_suspension():
    warn = {"type": "action", "value": "경고"}
    rows = [(["가. 갑"], "1차", warn), (["가. 갑"], "2차", susp(1)), (["나. 을"], "1차", susp(3))]
    query = {"unit": "susp", "row": ["가."], "column": ["1차"], "b": {"row": ["나."]},
             "facts": {"combine": "heaviest"}}
    heaviest = rec("heaviest", "무거운 처분기준에 따른다.")
    got = ask(query, rows=rows, rules_=[heaviest])
    assert (got["status"], got["value"], got["unit"]) == ("value", "3", "개월"), got["reason"]
    got = ask(query, rows=rows[::2], rules_=[heaviest])          # nothing grades a warning below a suspension
    assert got["status"] == "refused" and "heavier" in got["reason"]


def test_days_and_months():
    rows = [(["가. 갑"], "1차", susp(15, unit="일")), (["나. 을"], "1차", susp(1))]
    query = {"unit": "susp", "row": ["가."], "column": ["1차"], "b": {"row": ["나."]}, "facts": {"combine": "heaviest"}}
    heaviest = rec("heaviest", "무거운 처분기준에 따른다.")
    got = ask(query, rows=rows, rules_=[heaviest])
    assert (got["value"], got["unit"]) == ("1", "개월"), got["reason"]
    rows[0] = (["가. 갑"], "1차", susp(30, unit="일"))
    assert "days of a month" in ask(query, rows=rows, rules_=[heaviest])["reason"]


def test_brackets_that_were_not_read_are_named():
    rows = [(["1억원 이하"], "1차", won(1)), (["1억원 초과"], "1차", won(2))]
    got = ask({"unit": "원", "column": ["1차"], "num": {"원": 5}}, rows=rows)
    assert "not read as ranges" in got["reason"]


def test_a_charge_per_unit_and_a_charge_by_steps():
    per = {"type": "per_unit", "of": "생산능력 (톤)", "factor": "1500", "unit": "원"}
    steps = {"type": "stepped", "base": "100000", "from_day": 11, "per_day": "20000", "cap": "150000", "unit": "원"}
    query = {"unit": "원", "row": ["가."], "column": ["1차"], "of": 30}
    assert ask(query, rows=[(["가. 갑"], "1차", per)])["value"] == "45000"
    assert ask(query, rows=[(["가. 갑"], "1차", steps)])["value"] == "150000"
    assert ask({**query, "of": 11}, rows=[(["가. 갑"], "1차", steps)])["value"] == "120000"
    assert "under it" in ask({**query, "of": 3}, rows=[(["가. 갑"], "1차", steps)])["reason"]
    floor = {"status": "partial", "text": "과징금 하한은 150만원으로 한다."}
    got = ask(query, rows=[(["가. 갑"], "1차", per)], segments=[floor])
    assert got["status"] == "refused" and "floor that is not read" in got["reason"]
    assert ask(query, rows=[(["가. 갑"], "1차", per)], given=False)["status"] == "refused"


def test_alternatives_are_named_and_none_chosen():
    both = {"type": "alternatives", "value": "영업정지 6개월 또는 영업폐쇄", "options": []}
    query = {"unit": "action", "row": ["가."], "column": ["1차"]}
    got = ask(query, rows=[(["가. 갑"], "1차", both)])
    assert got["value"] == "영업정지 6개월 또는 영업폐쇄" and any("neither" in d for d in got["doubts"])
    assert "two sanctions" in ask({**query, "unit": "susp"}, rows=[(["가. 갑"], "1차", both)])["reason"]
    glued = susp(10, "경고영업정지", "일")
    assert "is two" in ask({**query, "unit": "susp"}, rows=[(["가. 갑"], "1차", glued)])["reason"]


def test_a_phrase_that_only_sets_a_provision_aside_is_no_condition():
    cap = rec("cap", "나목에도 불구하고 3만원을 초과하면 3만원으로 한다.", params={"value": "30000", "unit": "원"},
              conditions=[cond("나목에도 불구하고")])
    got = ask({"unit": "원", "row": ["가."], "column": ["1차"]}, rules_=[cap])
    assert got["status"] != "conditional", got["cases"]
