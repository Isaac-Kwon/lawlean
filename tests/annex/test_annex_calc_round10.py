# SPDX-License-Identifier: Apache-2.0
"""Sentences that say which case they are about, a ceiling of a base amount, a window lengthened by a suspension, a
suspension asked as words and reduced, a sum that adds only a share, and exceptions written beside the table."""
from lawlean.annex import calc_except, calc_rules
from test_annex_calc import record, table


def susp(n, unit="일", action="면허정지"):
    return {"type": "suspension", "action": action, "period": [{"value": str(n), "unit": unit}],
            "value": f"{action} {n}{unit}"}


def ask(value, rules_=(), segments=(), unit="action", column="2차", facts=None, rec=None, **more):
    q = {"id": "q", "annex": "L000001.T0", "unit": unit, "row": ["가."], "column": [column], "facts": facts or {},
         **more}
    found = {"segments": list(segments), "rules": list(rules_)}
    return calc_rules.answer(q, rec or record(table([(["가. 갑"], column, value)])), found, True)


def half(source="감경", **more):
    return {"kind": "reduction", "params": {"fraction": "1/2", "mode": "up_to"}, "source": source, **more}


def test_a_suspension_asked_as_words_and_reduced_is_cut_as_a_period():
    got = ask(susp(180), [half()], facts={"reduce": True})
    assert (got["status"], got["value"], got["unit"]) == ("range", "90..180", "일"), got["reason"]
    assert got["disposition"] == "면허정지"


LATER = "1년 내에 같은 내용을 5차 이상 위반하는 경우의 처분기준은 4차의 2배로 한다."


def later(column):
    partial = {"kind": "aggravation", "params": {}, "source": LATER, "unparsed": "no fraction"}
    return ask(susp(10), [half(), partial], [{"status": "partial", "text": LATER, "rules": ["aggravation"]}],
               unit="일", column=column, facts={"reduce": True, "aggravate": True})


def test_a_sentence_about_a_later_violation_does_not_stand_in_the_way_of_an_earlier_one():
    assert "aggravation rule is only partly read" not in str(later("2차")["reason"])
    assert later("5차")["status"] == "refused"


def test_an_unread_clause_of_another_kind_of_disposition_is_passed():
    text = "지정취소인 경우에는 6개월로 감경할 수 있다."
    segment = {"status": "partial", "text": text, "rules": ["reduction"],
               "unread_when": [{"text": text, "when": "지정취소인 경우"}]}
    got = ask(susp(10), [half(source=text, unparsed=text, unread_when=segment["unread_when"])], [segment], unit="일",
              facts={"reduce": True})
    assert (got["status"], got["value"]) == ("range", "5..10"), got["reason"]


def test_a_ceiling_of_the_base_amount_cuts_no_amount():
    cap = {"kind": "cap", "params": {"object": "기준금액", "base_amount_cap": "45억원"}, "source": "기준금액은 45억원",
           "unparsed": "the sentence it qualifies was not read"}
    money = {"type": "money", "value": "1000", "unit": "원"}
    got = ask(money, [cap], unit="원")
    assert (got["status"], got["value"]) == ("value", "1000"), got["reason"]
    got = ask({**money, "value": "5000000000"}, [cap], unit="원")
    assert got["status"] == "refused" and "base amount" in got["reason"]


def test_a_sum_that_adds_a_share_is_not_added_whole():
    rule = {"kind": "sum_of_several", "params": {"mode": "summed"}, "scope": "several violations",
            "source": "가장 무거운 처분기준에 나머지 처분기준의 각 2분의 1을 합산하되"}
    q = {"b": {"row": ["나."], "column": ["2차"]}}
    rec = record(table([(["가. 갑"], "2차", susp(6, "개월")), (["나. 을"], "2차", susp(3, "개월"))]))
    got = ask(None, [rule], unit="개월", facts={"combine": "sum"}, rec=rec, **q)
    assert got["status"] == "refused" and "share" in got["reason"]


def test_exceptions_beside_the_table_are_named():
    rec = record(table([(["가. 갑"], "2차", susp(10))]))
    rec["title"] = "행정처분기준(군인은 제외한다)"
    rec["notes"] = ["비고. 다만, 섬 지역은 그러하지 아니하다."]
    got = ask(None, unit="일", rec=rec)
    assert got["status"] == "value"
    assert [g["source"] for g in got["open_grounds"]][:2] == ["군인은 제외한다", "다만, 섬 지역은 그러하지 아니하다"]
    assert calc_except.around(rec, {"segments": [{"text": "다만, 섬 지역은 그러하지 아니하다."}]}, {0}, []) \
        == [("the annex title", "군인은 제외한다")]


def test_the_limit_on_a_sum_holds_after_a_multiplication():
    cell = {"type": "sum_capped", "each": {"type": "money", "value": "1200000", "unit": "원"},
            "total_cap": {"type": "money", "value": "10000000", "unit": "원"}, "value": "120"}
    times = lambda n: {"compute": ["*", "a", {"given": n, "unit": "건"}]}
    got = ask(cell, unit="원", **times(3))
    assert (got["status"], got["value"]) == ("value", "3600000"), got["reason"]
    got = ask(cell, unit="원", **times(12))
    assert (got["status"], got["value"]) == ("value", "10000000"), got["reason"]


def test_a_row_word_that_begins_with_a_number_passes_the_list_marker():
    rec = record(table([(["나) 10퍼센트 이상인 경우"], "2차", susp(5))]))
    got = ask(None, unit="일", rec=rec, row=["10퍼센트 이상"])
    assert (got["status"], got["value"]) == ("value", "5"), got["reason"]


def test_a_suspension_with_a_recall_gives_both():
    cell = {"type": "combined", "value": "영업정지 2개월 및 제품 회수",
            "measures": [susp(2, "개월", "영업정지"), {"type": "action", "value": "제품회수"}]}
    got = ask(cell, unit="susp")
    assert got["status"] == "value" and "제품회수" in got["value"] and "2개월" in got["value"], got["reason"]


def test_a_case_that_contradicts_itself_is_not_listed():
    item = {"id": "c1", "condition": "판매한 경우", "source": "", "holds": True}
    out = {"status": "value", "value": "3", "unit": "일", "disposition": None, "otherwise": None, "open_above": False,
           "open_below": False, "doubts": [], "cases": [], "row_conditions": [item, {**item, "holds": False}]}
    got = calc_rules._on_row(out)
    assert got["status"] == "refused" and "both true and false" in got["reason"]


def test_the_words_of_a_sister_item_are_not_the_rows():
    labels = ["20. 다음 각 목 가. 팔았거나(판매한 경우만 해당한다) 위반한 경우", "나. 저장한 경우", "2) 약국"]
    assert calc_except.own(labels)[0] == "20. 다음 각 목"
    assert calc_except.own(["1. 목 가. 갑", "가. 갑", "1) 을"])[0] == "1. 목 가. 갑"


def test_a_bare_item_of_a_clause_is_said_with_its_provision():
    got = calc_except.clauses("3. 법 제19조제1항제2호에 따른 검사 또는 같은 항 제3호(나목은 제외한다)에 따른 검사")
    assert got[0]["shown"] == "법 제19조제1항제3호나목에 해당하는 경우"


def test_a_cell_nothing_was_read_from_stops_the_answer():
    rows = [(["가. 갑", "1) 을"], "1차", susp(5)), (["가. 갑", "2) 병"], "1차", susp(5))]
    tb = table(rows)
    tb["cells"][1]["value"], tb["cells"][1]["literal"] = None, "1개월 이내 정지"
    got = ask(None, unit="일", rec=record(tb), row=["가."], column="1차")
    assert got["status"] == "refused" and "nothing was read from" in got["reason"]


def test_a_number_is_not_added_to_a_table_that_leaves_a_group_out():
    rec = {**record(table([(["가. 총계"], "정원", {"type": "number", "value": "41"})])), "title": "정원표(군인 제외)"}
    got = ask(None, unit="num", rec=rec, column="정원", compute=["+", "a", {"given": 25, "unit": ""}])
    assert got["status"] == "refused" and "leaves a group out" in got["reason"]
