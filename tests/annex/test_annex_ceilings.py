# SPDX-License-Identifier: Apache-2.0
"""Statutory maxima on hand-made laws: the reference, the sentence, the choice and their use by the calculator."""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
from lawlean.annex import calc_rules, ceilings, rules  # noqa: E402
from lawlean.platform import view  # noqa: E402
from test_annex_stages import lines, rows_of, script  # noqa: E402

ACT, DECREE, RULE, OTHER = "L000001", "L000002", "L000003", "L000004"


def law(uid, title, kind, directory, effective="2025-01-01", n_units=9, parent=None):
    return {"uid": uid, "law_id": uid[1:], "title": title, "kind": kind, "dir": directory, "mst": 1,
            "effective": effective, "n_units": n_units, "parent_title": parent, "parent_uid": None}


LAWS = [law(ACT, "갑법", "법률", "갑법"), law(DECREE, "갑법 시행령", "대통령령", "갑법", parent="갑법"),
        law(RULE, "갑법 시행규칙", "총리령", "갑법", parent="갑법"), law(OTHER, "을법", "법률", "을법"),
        law("L000009", "갑법", "법률", "갑법", "1950-01-01", n_units=0)]       # a repealed namesake


def unit(uid, text="", deleted=False):
    parts = uid.split(".")
    kind = {"A": "article", "P": "paragraph", "I": "item"}[parts[-1][0]]
    return {"uid": uid, "parent": ".".join(parts[:-1]), "law_uid": parts[0], "kind": kind, "text": text,
            "deleted": deleted, "label_ko": uid}


UNITS = [
    unit("L000001.A10"),
    unit("L000001.A10.P1", "다음 각 호의 어느 하나에 해당하는 자에게는 1천만원 이하의 과태료를 부과한다."),
    unit("L000001.A10.P1.I1", "제3조를 위반하여 자본금 5억원 이하인 사업을 신고하지 아니한 자"),
    unit("L000001.A10.P2", "다음 각 호의 어느 하나에 해당하는 자에게는 500만원 이하의 과태료를 부과한다."),
    unit("L000001.A10.P2.I1", "제4조를 위반한 자"),
    unit("L000001.A10.P3", "제1항 및 제2항에 따른 과태료는 대통령령으로 정하는 바에 따라 부과ㆍ징수한다."),
    unit("L000001.A11"),
    unit("L000001.A11.P1", "장관은 6개월 이내의 기간을 정하여 업무의 전부 또는 일부의 정지를 명할 수 있다."),
    unit("L000001.A11.P2", "장관은 업무정지를 갈음하여 매출액의 100분의 3 이하에 해당하는 금액을 과징금으로 부과할 수 있다."),
    unit("L000001.A11.P3", "장관은 업무정지를 갈음하여 2억원을 초과하지 아니하는 범위에서 과징금을 부과할 수 있다."),
    unit("L000001.A12"),
    unit("L000001.A12.P1", "제5조를 위반한 자에게는 300만원 이하의 과태료를 부과한다."),
    unit("L000001.A12.P2", "제6조를 위반한 자에게는 조림비용의 전액에 해당하는 과태료를 부과한다."),
    unit("L000001.A13"),
    unit("L000001.A13.P1", "제7조를 위반한 자에게는 300만원 이하의 과태료를 부과한다. 다만, 소상공인에게는 100만원 이하의 과태료를 부과한다."),
    unit("L000001.A14", deleted=True),
    unit("L000002.A1", "이 영은 「갑법」(이하 \"법\"이라 한다)에서 위임된 사항을 규정한다."),
    unit("L000004.A5"),
    unit("L000004.A5.P1", "100만원 이하의 과태료를 부과한다."),
]


def statutes(laws=LAWS, units=UNITS):
    return ceilings.Statutes({x["uid"]: x for x in laws}, units)


def look(ref, kind="과태료", annex_law=DECREE, **kw):
    return ceilings.look_up(statutes(**kw), annex_law, ref, kind)


def test_the_parent_act_is_the_one_filed_beside_and_declared():
    st = statutes()
    assert st.above(DECREE, "법") == ACT and st.above(RULE, "법") == ACT and st.above(RULE, "영") == DECREE
    moved = [*UNITS[:-3], unit("L000002.A1", "「을법」(이하 \"법\"이라 한다)에서 위임된 사항"), *UNITS[-2:]]
    assert look("법 제10조제1항", units=moved)["reason_code"] == "conflicting_parent"
    empty = [{**x, "n_units": 0} if x["uid"] == ACT else x for x in LAWS]
    assert look("법 제10조제1항", laws=empty)["reason_code"] == "act_without_articles"


@pytest.mark.parametrize("ref, uids", [
    ("법 제10조제1항", ["A10.P1"]), ("법 제10조제1항 및 제2항", ["A10.P1", "A10.P2"]),
    ("법 제10조제1항부터 제3항까지의 규정", ["A10.P1", "A10.P2", "A10.P3"]),
    ("법 제10조제1항 및 같은 조 제2항", ["A10.P1", "A10.P2"]), ("법 제10조제1항제1호", ["A10.P1.I1"]),
    ("법 제10조제1항 각 호 외의 부분 본문", ["A10.P1"])])
def test_the_provisions_of_a_reference(ref, uids):
    got = ceilings.provisions(statutes(), DECREE, ref)
    assert [u for _, u, _ in got] == [f"{ACT}.{x}" for x in uids]


def test_another_act_by_name():
    got = look("「을법」 제5조제1항")
    assert (got["status"], got["value"], got["uid"]) == ("resolved", "1000000", [f"{OTHER}.A5.P1"])


@pytest.mark.parametrize("ref, code", [
    ("제1항 및 제2항", "no_law_word"), ("법 제99조", "no_such_provision"), ("법 제14조", "no_such_provision"),
    ("「병법」 제1조", "law_not_in_corpus"), ("이 법 제10조", "not_parsed")])
def test_a_reference_that_is_not_resolved_says_why(ref, code):
    got = look(ref)
    assert (got["status"], got["reason_code"], got["value"]) == ("refused", code, None)


def test_one_maximum_carries_its_sentence():
    got = look("법 제10조제1항")          # the item's "5억원 이하인" is a condition, not a maximum
    assert (got["status"], got["value"], got["unit"]) == ("resolved", "10000000", "원")
    assert got["sentence"].endswith("1천만원 이하의 과태료를 부과한다.") and not got["doubts"]
    assert look("법 제10조제1항제1호")["value"] == "10000000"             # an item takes the paragraph's


def test_several_maxima_are_listed_and_one_is_taken_only_by_the_legal_basis():
    got = look("법 제10조제1항 및 제2항")
    assert got["status"] == "per_provision" and got["value"] is None
    assert [c["value"] for c in got["candidates"]] == ["10000000", "5000000"]
    st = statutes()
    basis = ceilings.basis_uids(st, DECREE, "법 제10조\n제2항제1호")
    assert ceilings.choose(got, basis)["value"] == "5000000"
    assert ceilings.choose(got, []) is None
    assert ceilings.choose(got, [f"{ACT}.A10"]) is None                  # the whole article: both
    assert ceilings.choose(got, [f"{ACT}.A11.P1"]) is None               # another provision
    two = look("법 제13조")
    assert two["status"] == "per_provision" and ceilings.choose(two, [f"{ACT}.A13.P1"]) is None


def test_the_body_and_the_proviso():
    assert look("법 제13조제1항 본문")["value"] == "3000000"
    assert look("법 제13조제1항 단서")["value"] == "1000000"


def test_periods_formulas_and_fixed_sums():
    got = look("법 제11조제1항", "기간")
    assert (got["status"], got["value"], got["unit"]) == ("resolved", "6", "개월")
    got = look("법 제11조제2항", "과징금")
    assert (got["status"], got["value"]) == ("formula", None)
    assert got["formula"]["factor"] == "0.03" and got["formula"]["of"].endswith("매출액")
    assert look("법 제11조제3항", "과징금")["value"] == "200000000"
    assert look("법 제11조제2항 및 제3항", "과징금")["status"] == "per_provision"


def test_a_figure_that_no_pattern_reads_refuses():
    got = look("법 제12조")                  # "전액에 해당하는 과태료" would be a second maximum
    assert (got["status"], got["reason_code"]) == ("refused", "unread_sentence")
    assert look("법 제12조제2항")["reason_code"] == "unread_sentence"
    assert look("법 제10조제3항")["reason_code"] == "no_maximum"
    assert look("법 제10조제1항부터 제3항까지의 규정")["reason_code"] == "no_maximum"


def test_coordinated_maxima_are_both_read():
    got, unread = ceilings.read_sentence("법인에는 1억원 이하, 그 임원에게는 1천만원 이하의 과태료를 부과한다.", "과태료", False)
    assert [x["value"] for x in got] == ["100000000", "10000000"] and not unread


def test_versions_of_different_dates_are_a_doubt():
    future = [{**x, "effective": "2027-03-01"} if x["uid"] == ACT else x for x in LAWS]
    got = look("법 제10조제1항", laws=future)
    assert got["status"] == "resolved" and "2027-03-01" in got["doubts"][0]
    assert not look("법 제10조제1항")["doubts"]


def test_the_kind_of_maximum():
    assert ceilings.kinds_of("과태료 금액", "", "fine") == ["과태료"]
    assert ceilings.kinds_of("업무정지 기간", "", "sanction") == ["기간"]
    assert ceilings.kinds_of("영업정지 기간 또는 과징금 금액", "", "surcharge") == ["과징금", "기간"]
    assert ceilings.kinds_of("", "상한을 넘을 수 없다", "fine") == ["과태료"]
    with pytest.raises(ceilings.Unresolved):
        ceilings.kinds_of("수수료", "", "fee")
    assert ceilings.split_between_cases("갑의 경우 법 제1조에 따른 상한을, 을의 경우 법 제2조에 따른 상한을 각각", "법 제1조")


# ---- in the calculator ------------------------------------------------------------------------------------------
NOTES = ["1. 일반기준", "가. 부과권자는 위반행위의 정도를 고려하여 과태료의 2분의 1 범위에서 그 금액을 늘릴 수 있다. "
         "다만, 늘리는 경우에도 법 제10조제1항 및 제2항에 따른 과태료의 상한을 넘을 수 없다."]


def annex(basis="법 제10조제2항제1호"):
    cell = {"rs": 1, "cs": 1, "value": None}
    return {"id": "L000002.T1", "law_uid": DECREE, "law": "갑법 시행령", "title": "과태료의 부과기준", "tables": [{"cells": [
        {**cell, "r": 1, "c": 0, "role": "key", "literal": "가. 위반", "row_key": ["가. 위반"], "columns": ["위반행위"]},
        {**cell, "r": 1, "c": 1, "role": "key", "literal": basis, "row_key": ["가. 위반"], "columns": ["근거 법조문"]},
        {**cell, "r": 1, "c": 2, "role": "value", "literal": "400", "row_key": ["가. 위반"], "columns": ["금액"],
         "value": {"type": "money", "value": "4000000", "unit": "원"}}]}]}


def ceiling_rows(ref="법 제10조제1항 및 제2항", basis="법 제10조제2항제1호", **kw):
    row = look(ref, **kw)
    row["basis"] = {ceilings.text_key(basis): ceilings.basis_uids(statutes(), DECREE, basis)}
    return {(ref, "과태료"): row}


def answer(rows=None, facts=None, record=None):
    q = {"id": "q", "annex": "L000002.T1", "unit": "원", "row": ["가."], "facts": {"aggravate": True, **(facts or {})}}
    return calc_rules.answer(q, record or annex(), rules.parse(NOTES), True, rows)


def test_the_calculator_looks_the_ceiling_up_by_the_legal_basis_of_the_row():
    got = answer(ceiling_rows())
    assert (got["status"], got["value"]) == ("range", "4000000..5000000"), got["reason"]
    used = got["ceilings"][0]
    assert used["source"] == "looked_up" and used["value"] == "5000000" and "500만원 이하" in used["sentence"]


def test_without_a_ceiling_it_refuses_and_names_the_article():
    got = answer()
    assert got["status"] == "refused" and got["needs_ceiling"] == "법 제10조제1항 및 제2항"
    got = answer(ceiling_rows(basis="법 제3조"), record=annex("법 제3조"))
    assert got["status"] == "refused" and "several maxima" in got["reason"] and "5000000원" in got["reason"]


def test_a_given_ceiling_wins_and_a_difference_is_reported():
    got = answer(ceiling_rows(), {"ceiling": "4500000"})
    assert got["value"] == "4000000..4500000" and got["review_candidate"]
    assert (got["ceilings"][0]["source"], got["ceilings"][0]["looked_up"], got["ceilings"][0]["differs"]) \
        == ("facts", "5000000", True)


def test_a_formula_is_never_an_amount():
    rows = {("법 제10조제1항 및 제2항", "과태료"): {**look("법 제11조제2항", "과징금"), "basis": {}}}
    got = answer(rows)
    assert got["status"] == "refused" and "relative" in got["reason"]


def test_a_doubt_of_the_ceiling_is_a_doubt_of_the_answer():
    future = [{**x, "effective": "2027-03-01"} if x["uid"] == ACT else x for x in LAWS]
    got = answer(ceiling_rows(laws=future))
    assert got["doubts"] and got["review_candidate"]


def test_two_ceilings_of_different_amounts_refuse():
    rows = ceiling_rows()
    rows[("법 제10조제1항", "과태료")] = {**look("법 제10조제1항"), "basis": {}}
    assert "other maxima" in answer(rows)["reason"]


# ---- the stage --------------------------------------------------------------------------------------------------
def test_the_stage_writes_the_table_and_annex_calc_takes_it(tmp_path):
    lines(tmp_path / "u" / "laws.jsonl", LAWS)
    lines(tmp_path / "u" / "units.jsonl", UNITS)
    parsed = rules.parse(NOTES)
    lines(tmp_path / "annex_rules.jsonl", [{"id": "L000002.T1", "law_uid": DECREE, "law": "갑법 시행령",
                                            "title": "과태료의 부과기준", "title_class": "fine", **parsed}])
    lines(tmp_path / "annex_tables.jsonl", [annex()])
    dest = tmp_path / "out"
    code = script("annex_ceilings").main(["--units", str(tmp_path / "u"), "--rules", str(tmp_path / "annex_rules.jsonl"),
                                          "--tables", str(tmp_path / "annex_tables.jsonl"), "--dest", str(dest), "--plain",
                                          "--cache", str(tmp_path / "cache")])
    assert code == 0 and not view.validate(view.load(dest))
    [row] = rows_of(dest / "annex_ceilings.jsonl")
    assert (row["annex"], row["ref"], row["status"]) == ("L000002.T1", "법 제10조제1항 및 제2항", "per_provision")
    assert row["basis"] and row["candidates"][0]["sentence"]
    assert json.loads((dest / "summary.json").read_text(encoding="utf-8"))["counts"]["rows"] == 1
    lines(tmp_path / "q.jsonl", [{"id": "q", "annex": "L000002.T1", "unit": "원", "row": ["가."],
                                  "facts": {"aggravate": True}}])
    lines(tmp_path / "laws" / "laws.jsonl", LAWS)
    calc = tmp_path / "calc"
    code = script("annex_calc").main(["--units", str(tmp_path / "laws"), "--tables", str(tmp_path / "annex_tables.jsonl"),
                                      "--rules", str(tmp_path / "annex_rules.jsonl"), "--ceilings", str(dest),
                                      "--queries", str(tmp_path / "q.jsonl"), "--dest", str(calc), "--plain",
                                      "--cache", str(tmp_path / "cache")])
    assert code == 0
    [got] = rows_of(calc / "calc_answers.jsonl")
    assert got["value"] == "4000000..5000000", got["reason"]
