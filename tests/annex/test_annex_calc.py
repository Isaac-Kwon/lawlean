# SPDX-License-Identifier: Apache-2.0
"""The annex calculator on hand-made tables (always), and the benchmark on the corpus tables (when the run is there)."""
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
import calc_bench  # noqa: E402
from lawlean.annex import calc_rules, rules  # noqa: E402
from lawlean.annex.calc import evaluate, Refuse  # noqa: E402
from test_annex_stages import lines, rows_of, script  # noqa: E402

TABLES_RUN, RULES_RUN = "20261227-024315-annex-tables-36ab", "20261226-061206-annex-rules-aabc"      # the tables keep headings
MODEL_RULES_RUN = "20261226-070407-annex-rules-13ba"       # with the records read by a model
CEILINGS_RUN = "20261226-083833-annex-ceilings-b45a"
AT_LEAST = {(RULES_RUN, True): 26, (RULES_RUN, False): 19, (MODEL_RULES_RUN, True): 30, (MODEL_RULES_RUN, False): 21}


def won(n):
    return {"type": "money", "value": str(n), "unit": "원"}


def cell(r, c, value, row_key, column, role="value"):
    return {"r": r, "c": c, "rs": 1, "cs": 1, "role": role, "literal": "x", "value": value, "row_key": row_key,
            "columns": column}


def table(rows: list, section=""):
    """rows [(row label path, column, value)]"""
    return {"section": section, "cells": [cell(i, 1, v, list(k), [col]) for i, (k, col, v) in enumerate(rows)]}


FINES = [(["가. 신고를 하지 않은 경우"], "1차", won(1_000_000)), (["가. 신고를 하지 않은 경우"], "2차", won(2_000_000)),
         (["나. 보고를 하지 않은 경우"], "1차", {"type": "range", "of_kind": "money", "unit": "원",
                                         "lower": {"value": "100000", "closed": True},
                                         "upper": {"value": "300000", "closed": True}})]


def record(*tables, aid="L000001.T0"):
    return {"id": aid, "law_uid": "L000001", "law": "갑법 시행령", "title": "과태료의 부과기준", "tables": list(tables)}


def ask(tables, unit="원", row=("가.",), column=("2차",), rule_lines=None, **more):
    q = {"id": "q", "annex": "L000001.T0", "unit": unit, "row": list(row), "column": list(column), **more}
    rec = None
    if rule_lines is not None:
        rec = rules.parse(rule_lines)
    return calc_rules.answer(q, record(*tables), rec, rule_lines is not None)


def test_a_value_and_a_range():
    got = ask([table(FINES)])
    assert (got["status"], got["value"], got["review_candidate"]) == ("value", "2000000", False)
    got = ask([table(FINES)], row=["나."], column=["1차"])
    assert (got["status"], got["value"], got["review_candidate"]) == ("range", "100000..300000", True)


@pytest.mark.parametrize("kw, reason", [
    ({"column": []}, "values fit"), ({"row": ["다."]}, "no row fits"), ({"unit": "냥"}, "unknown unit"),
    ({"unit": "달러"}, "not all single amounts"),
    ({"unit": "개월"}, "not 개월"), ({"compute": ["mul", "a", "b"]}, "not a number")])
def test_refusals(kw, reason):
    got = ask([table(FINES)], **kw)
    assert got["status"] == "refused" and got["value"] is None and reason in got["reason"]


def test_an_unknown_type_and_an_unknown_rate_unit_refuse():
    odd = table([(["가."], "2차", {"type": "something_new", "value": "1"})])
    assert "unknown value type" in ask([odd])["reason"]
    rate = table([(["가."], "2차", {"type": "rate", "value": "3", "unit": "bp"})])
    assert ask([rate], unit="ratio")["status"] == "refused"
    years = table([(["가."], "2차", {"type": "duration", "value": "1", "unit": "세기"})])
    assert ask([years], unit="개월")["status"] == "refused"


def test_two_tables_that_disagree_refuse():
    one, two = table(FINES), table([(["가. 신고를 하지 않은 경우"], "2차", won(5_000_000))])
    got = ask([one, two])
    assert got["status"] == "refused" and "2 values fit in 2 tables" in got["reason"]
    assert ask([one, one])["value"] == "2000000"


LESS = "부과권자는 다음의 어느 하나에 해당하는 경우에는 제2호에 따른 과태료의 2분의 1 범위에서 그 금액을 줄일 수 있다."
MORE = ["부과권자는 다음의 어느 하나에 해당하는 경우에는 제2호에 따른 과태료의 2분의 1 범위에서 그 금액을 늘려 부과할 수 있다.",
        "1) 위반의 내용이 중대한 경우", "다만, 늘려 부과하는 경우에도 법 제9조에 따른 과태료의 상한을 넘을 수 없다."]


def test_general_rules():
    got = ask([table(FINES, "2. 개별기준")], rule_lines=[LESS, "1) 사소한 부주의인 경우"], facts={"reduce": True})
    assert (got["value"], [r["kind"] for r in got["applied"]], got["review_candidate"]) == \
        ("1000000..2000000", ["reduction"], True)
    assert got["applied"][0]["origin"] == "pattern" and got["applied"][0]["source"] == LESS
    got = ask([table(FINES, "2. 개별기준")], rule_lines=MORE, facts={"aggravate": True})
    assert got["status"] == "refused" and "법 제9조" in got["reason"]
    got = ask([table(FINES, "2. 개별기준")], rule_lines=MORE, facts={"aggravate": True, "ceiling": "2500000"})
    assert got["value"] == "2000000..2500000"


def test_a_rule_that_is_needed_and_not_read_is_named():
    got = ask([table(FINES)], facts={"reduce": True})
    assert got["status"] == "refused" and "reduction" in got["reason"] and "no annex_rules run" in got["reason"]
    got = ask([table(FINES)], rule_lines=["감경은 따로 정하는 바에 따른다."], facts={"reduce": True})
    assert got["status"] == "refused" and "partly read" in got["reason"] and "감경은" in got["reason"]


def test_the_window_is_checked():
    line = "위반행위의 횟수에 따른 과태료의 가중된 부과기준은 최근 1년간 같은 위반행위로 과태료 부과처분을 받은 경우에 적용한다."
    offence = {"count": 2, "priors": [{"years_ago": "1/2", "ordinal": 1}]}
    assert ask([table(FINES)], rule_lines=[line], facts={"offence": offence})["value"] == "2000000"
    offence["priors"][0]["years_ago"] = "2"
    got = ask([table(FINES)], rule_lines=[line], facts={"offence": offence})
    assert "offence 1" in got["reason"]


def test_expressions():
    vals = {"a": (3, 3), "w": "영업정지"}
    assert evaluate(["choose", ["mul", "a", "1/2"], "a"], vals) == (1.5, 3)
    assert evaluate(["round_down", "100", "250"], vals) == (200, 200)
    assert evaluate(["ite", ["is", "w", "영업 정지"], ["text", "y"], ["missing", "no"]], vals) == "y"
    with pytest.raises(Refuse):
        evaluate(["ite", ["lt", ["choose", "1", "5"], "a"], "1", "2"], vals)


def test_the_stage(tmp_path):
    tables = tmp_path / "tables"
    lines(tables / "annex_tables.jsonl", [record(table(FINES))])
    lines(tmp_path / "q.jsonl", [{"id": "one", "annex": "L000001.T0", "unit": "원", "row": ["가."], "column": ["1차"]},
                                 {"id": "two", "annex": "L000009.T0", "unit": "원"},
                                 {"id": "bad", "annex": "L000001.T0", "unit": "원", "facts": 3}])
    stage = script("annex_calc")
    common = ["--tables", str(tables), "--cache", str(tmp_path), "--units", str(tables), "--plain"]
    assert stage.main([*common, "--rules", str(tables), "--queries", str(tmp_path / "q.jsonl"),
                       "--dest", str(tmp_path / "out")]) == 0
    got = rows_of(tmp_path / "out/calc_answers.jsonl")
    assert [(a["status"], a["value"]) for a in got] == [("value", "1000000"), ("refused", None), ("refused", None)]
    assert "not in the tables" in got[1]["reason"] and "\"facts\" is an object" in got[2]["reason"]
    assert (tmp_path / "out/view.json").is_file()
    assert stage.main([*common, "--dest", str(tmp_path / "count")]) == 0
    (row,) = rows_of(tmp_path / "count/rows.jsonl")
    assert (row["class"], row["cells"], row["stated"]) == ("all_cells", 3, 3)


# ---- which records apply ----------------------------------------------------------------------------------------
def rec(kind, source="문장.", origin="model", **more):
    return {"kind": kind, "params": {}, "scope": "", "modality": "must", "conditions": [], "limit": None,
            "applies_to": None, "source": source, "unparsed": "", "origin": origin, **more}


def cond(text, of="inline"):
    return {"mark": "", "text": text, "of": of}


def with_rules(records, **more):
    q = {"id": "q", "annex": "L000001.T0", "unit": "원", "row": ["가."], "column": ["2차"], **more}
    return calc_rules.answer(q, record(table(FINES)), {"segments": [], "rules": records}, True)


HALF = {"fraction": "1/2", "mode": "up_to"}


def test_a_partly_read_record_is_never_applied():
    partial = rec("reduction", "특별한 감경 문장.", params=HALF, unparsed="the limit is not expressed")
    whole = rec("reduction", params=HALF, origin="pattern")
    for records in ([partial], [partial, whole]):
        got = with_rules(records, facts={"reduce": True})
        assert got["status"] == "refused" and "partly read" in got["reason"] and "특별한 감경 문장." in got["reason"]
    assert with_rules([partial])["value"] == "2000000"          # not on the subject of this query


def test_a_model_record_with_a_foreign_condition_refuses():
    special = rec("reduction", params=HALF, conditions=[cond("수질보전특별대책지역의 경우에는")])
    got = with_rules([special], facts={"reduce": True})
    assert got["status"] == "conditional" and got["value"] is None
    assert [(c["assume"][0]["holds"], c["value"]) for c in got["cases"]] == [(True, "1000000..2000000"),
                                                                          (False, "2000000")]
    assert got["cases"][0]["assume"][0]["condition"].startswith("수질보전특별대책지역")
    yes = with_rules([special], facts={"reduce": True, "holds": ["수질보전특별대책지역"]})
    assert yes["value"] == "1000000..2000000" and yes["applied"][0]["origin"] == "model" and yes["review_candidate"]
    no = with_rules([special], facts={"reduce": True, "not_holds": ["수질보전특별대책지역"]})
    assert no["value"] == "2000000" and no["ruled_out"][0]["kind"] == "reduction"      # nothing reduces it


def test_exceptions_and_restated_triggers():
    line = rec("reduction", params=HALF, conditions=[cond("다음의 어느 하나에 해당하는 경우에는"),
                                                     cond("사소한 부주의인 경우", "listed")],
               unless=[cond("과태료를 체납하고 있는 위반행위자")])
    got = with_rules([line], facts={"reduce": True})
    assert [c["value"] for c in got["cases"]] == ["2000000", "1000000..2000000"]
    assert with_rules([line], facts={"reduce": True, "arrears": False})["value"] == "1000000..2000000"
    assert with_rules([line], facts={"reduce": True, "arrears": True})["value"] == "2000000"


def test_a_special_cap_does_not_cap_other_cases():
    cap = rec("cap", "네온사인의 경우 과태료는 150만원을 넘을 수 없다.", params={"value": "150만원"},
              conditions=[cond("네온사인의 경우")])
    got = with_rules([cap])
    assert got["status"] == "conditional" and [c["value"] for c in got["cases"]] == ["1500000", "2000000"]
    assert with_rules([cap], facts={"not_holds": ["네온사인"]})["value"] == "2000000"
    assert with_rules([cap], facts={"holds": ["네온사인"]})["value"] == "1500000"
    assert with_rules([cap], column=["1차"])["value"] == "1000000"                    # it changes nothing there
    cap["unparsed"] = "a part left out"
    assert "partly read" in with_rules([cap], facts={"holds": ["네온사인"]})["reason"]


def test_a_clause_read_on_a_sibling_record_holds_for_the_sentence():
    text = "네온사인의 경우에는 150만원 이하의 범위에서 과태료의 2배를 적용한다."
    cap = rec("cap", text, params={"value": "150만원"}, limit={"kind": "fixed", "value": "150만원"})
    twice = rec("aggravation", text, params={"fraction": "1", "mode": "up_to"}, conditions=[cond("네온사인의 경우에는")])
    assert [c["value"] for c in with_rules([cap, twice])["cases"]] == ["1500000", "2000000"]
    assert with_rules([cap, twice], facts={"not_holds": ["네온사인"]})["value"] == "2000000"


def test_a_rule_that_sets_another_aside_needs_its_case():
    special = rec("reduction", "제3호에도 불구하고 소상공인은 줄일 수 있다.", params=HALF, sets_aside="제3호에도 불구하고")
    got = with_rules([special], facts={"reduce": True})
    assert got["status"] == "conditional" and "sets aside" in got["cases"][0]["assume"][0]["condition"]
    assert with_rules([special], facts={"reduce": True, "holds": ["소상공인"]})["status"] == "range"
    assert with_rules([special], facts={"reduce": True, "not_holds": ["소상공인"]})["value"] == "2000000"
    assert with_rules([special])["value"] == "2000000"                               # not on the subject


def test_a_conditional_cap_is_applied_asked_or_mentioned():
    def cap(value):
        return rec("cap", "네온사인의 경우 상한 문장.", params={"value": value}, limit={"kind": "fixed", "value": value},
                   conditions=[cond("네온사인의 경우")])
    assert with_rules([cap("150만원")])["status"] == "conditional"                    # it could change the answer
    got = with_rules([cap("500만원")])
    assert got["value"] == "2000000" and got["open_caps"][0]["open"] == ["네온사인의 경우"]
    got = with_rules([cap("150만원")], facts={"holds": ["네온사인"]})
    assert got["value"] == "1500000" and [r["kind"] for r in got["applied"]] == ["cap"]
    got = with_rules([cap("150만원")], facts={"not_holds": ["네온사인"]})
    assert got["value"] == "2000000" and not got["open_caps"]


@pytest.mark.parametrize("params", [{}, {"value": "정하는 금액"}])
def test_a_cap_without_a_usable_limit_refuses(params):
    got = with_rules([rec("cap", "상한을 정한 문장.", params=params)])
    assert got["status"] == "refused" and "상한을 정한 문장." in got["reason"]


def test_a_no_reduction_rule_keeps_the_amount():
    bar = rec("exclusion", "특정지역은 감경할 수 없다.", params={"what": "no reduction"}, conditions=[cond("특정지역의 경우에는")])
    less = rec("reduction", params=HALF)
    got = with_rules([less, bar], facts={"reduce": True, "holds": ["특정지역"]})
    assert (got["status"], got["value"]) == ("value", "2000000")


def test_a_qualifying_record_follows_its_rule():
    less = rec("reduction", params=HALF)
    bar = rec("exclusion", "감경하지 않는 지역 문장 감경할 수 없다.", params={"what": "excluded"}, applies_to=0,
              conditions=[cond("특정지역의 경우에는")])
    assert with_rules([less, bar])["value"] == "2000000"                              # nothing is reduced
    got = with_rules([less, bar], facts={"reduce": True})
    assert got["status"] == "refused" and "특정지역" in got["reason"]          # one outcome cannot be answered
    got = with_rules([less, bar], facts={"reduce": True, "holds": ["특정지역"]})
    assert "exclusion of the reduction applies" in got["reason"]
    assert with_rules([less, bar], facts={"reduce": True, "not_holds": ["특정지역"]})["status"] == "range"


def test_a_kind_of_suspension_is_read_from_the_cells():
    def susp(n, word):
        return {"type": "suspension", "action": word, "period": [{"value": str(n), "unit": "개월"}]}
    def both(word):
        rows = table([(["가. 하나"], "1차", susp(2, "업무정지")), (["나. 둘"], "1차", susp(4, word))])
        add = rec("aggravation", params={**HALF, "object": "heaviest standard"},
                  scope="several violations all 업무정지")
        q = {"id": "q", "annex": "L000001.T0", "unit": "susp", "row": ["가."], "column": ["1차"],
             "b": {"row": ["나."]}, "compute": "a", "facts": {"combine": "heaviest"}}
        return calc_rules.answer(q, record(rows), {"segments": [], "rules": [rec("heaviest"), add]}, True)
    assert both("업무정지")["value"] == ">4..6" and both("자격정지")["value"] == "4"


# ---- outcomes, names, floors, replacements ------------------------------------------------------------------------
def paths(got):
    """The sets of conditions of a conditional answer: equal outcomes are joined into one case."""
    return [path for c in got["cases"] for path in (c["assume"], *c.get("or_assume", []))]


def test_outcomes_that_agree_are_one_value_and_more_than_four_refuse():
    def cap(word, value="500000"):
        return rec("cap", f"{word} 상한 문장.", params={"value": f"{value}원"}, limit={"kind": "fixed", "value": f"{value}원"},
                   conditions=[cond(f"{word}의 경우")])
    got = with_rules([cap("네온"), cap("옥상")])
    assert got["status"] == "conditional" and len(paths(got)) == 3
    less = rec("reduction", params=HALF)
    bar = rec("exclusion", "지역 문장.", params={"what": "no reduction"}, conditions=[cond("특정지역의 경우")])
    got = with_rules([less, bar, cap("네온", "3000000")], facts={"reduce": True, "not_holds": ["특정지역"]})
    assert got["status"] == "range" and got["open_caps"]
    many = [rec("reduction", f"{w} 문장.", params=HALF, conditions=[cond(f"{w}의 경우")]) for w in "가나다라마바사"]
    assert "outcomes" in with_rules(many, facts={"reduce": True})["reason"]
    same = [rec("reduction", "하나.", params=HALF, unless=[cond("갑의 경우")]),
            rec("reduction", "둘.", params=HALF, unless=[cond("을의 경우")])]
    got = with_rules(same, facts={"reduce": True, "not_holds": ["갑의 경우"]})
    assert got["value"] == "1000000..2000000" and got["not_material"][0]["condition"] == "을의 경우"


def test_a_condition_is_named_by_phrase_id_or_unique_words():
    two = [rec("reduction", params=HALF, conditions=[cond("소상공인인 경우")]),
           rec("exclusion", "감경할 수 없다.", params={"what": "no reduction"}, conditions=[cond("대상인 소상공인인 경우")])]
    assert "fits 2 conditions" in with_rules(two, facts={"reduce": True, "holds": ["소상공인"]})["reason"]
    got = with_rules(two, facts={"reduce": True, "holds": ["소상공인인 경우"], "not_holds": ["대상인"]})
    assert got["value"] == "1000000..2000000"
    ids = {x["condition"]: x["id"] for path in paths(with_rules(two, facts={"reduce": True})) for x in path}
    got = with_rules(two, facts={"reduce": True, "holds": [ids["소상공인인 경우"]],
                                 "not_holds": [ids["대상인 소상공인인 경우"]]})
    assert got["value"] == "1000000..2000000"


@pytest.mark.parametrize("text, is_list", [
    ("위반행위의 정도, 위반행위의 동기와 그 결과 등을 고려하여", True),
    ("그 밖에 위반행위의 동기와 결과, 위반 정도 등을 고려하여 과태료 금액을 줄일 필요가 있다고 인정되는 경우", True),
    ("위반행위의 동기ㆍ내용ㆍ횟수 및 위반의 정도 등 다음에 해당하는 사유를 고려하여", True),
    ("그 처분기준이 업무정지인 경우로서 위반행위의 동기를 고려하여", False),
    ("위반행위자가 소상공인인 경우로서 부담능력 등을 고려하여", False)])
def test_what_the_authority_weighs_is_not_a_condition(text, is_list):
    assert calc_rules.weighed(text) is is_list
    got = with_rules([rec("reduction", params=HALF, conditions=[cond(text)])], facts={"reduce": True})
    assert (got["status"] == "range") is is_list


def test_a_floor_holds_a_reduced_value():
    less = rec("reduction", params=HALF)
    floor = rec("floor", "하한 문장.", params={"value": "150만원"})
    assert with_rules([less, floor], facts={"reduce": True})["value"] == "1500000..2000000"
    assert with_rules([floor])["value"] == "2000000"                                  # nothing was reduced
    floor["params"] = {"value": "2분의 1"}
    assert "floor" in with_rules([less, floor], facts={"reduce": True})["reason"]
    floor["params"], floor["unparsed"] = {"value": "150만원"}, "part"
    assert with_rules([less, floor], facts={"reduce": True})["status"] == "refused"


def test_a_revocation_is_replaced_by_a_suspension():
    rows = table([(["가."], "1차", {"type": "action", "value": "지정취소"})])
    swap = rec("replacement", "바꾸는 문장.", params={"from": "지정취소", "to": "업무정지", "min": "2개월", "max": "1년",
                                                  "mode": "range"},
               conditions=[cond("지정취소인 경우")], unless=[cond("법 제1조에 해당하는 경우")])
    def go(records, **facts):
        q = {"id": "q", "annex": "L000001.T0", "unit": "action", "row": ["가."], "column": ["1차"], "facts": facts}
        return calc_rules.answer(q, record(rows), {"segments": [], "rules": records}, True)
    got = go([swap], reduce=True)
    assert [(c["value"], c["unit"]) for c in got["cases"]] == [("지정취소", "action"), ("2..12", "개월")]
    assert go([swap], reduce=True, not_holds=["법 제1조에 해당하는 경우"])["value"] == "2..12"
    assert go([swap])["value"] == "지정취소"
    assert "cannot apply to words" in go([], reduce=True)["reason"]
    swap["conditions"], swap["params"]["from"] = [cond("영업지정 취소인 경우")], "영업지정 취소"    # worded more fully
    assert go([swap], reduce=True, not_holds=["법 제1조에 해당하는 경우"])["value"] == "2..12"  # one cancellation only
    rows["cells"] += table([(["가."], "2차", {"type": "action", "value": "영업지정취소"})])["cells"]
    assert go([swap], reduce=True, not_holds=["법 제1조에 해당하는 경우"])["status"] == "conditional"  # two: open


def test_a_statutory_ceiling_is_named():
    top = rec("cap", "상한 문장.", params={"ref": "법 제9조"}, limit={"kind": "statutory_maximum", "ref": "법 제9조"})
    more = rec("aggravation", params=HALF)
    got = with_rules([more, top], facts={"aggravate": True})
    assert got["status"] == "refused" and got["needs_ceiling"] == "법 제9조"


# ---- the benchmark ----------------------------------------------------------------------------------------------
def run_file(run: str, name: str) -> Path | None:
    roots = [Path(os.environ["LAWLEAN_RUNS"])] if os.environ.get("LAWLEAN_RUNS") else \
        [p / "out" / "runs" for p in ROOT.parents]
    return next((r / run / name for r in roots if (r / run / name).is_file()), None)


def test_the_fixture():
    got = calc_bench.cases()
    assert len(got) == 85 and sum(c["set"] == "blind" for c in got) == 14
    assert len({(c["set"], c["id"]) for c in got}) == 85 and all(c["source"] for c in got)


@pytest.fixture(scope="module")
def tables_path():
    path = run_file(TABLES_RUN, "annex_tables.jsonl")
    if path is None:
        pytest.skip(f"run {TABLES_RUN} is not here")
    return path


def test_the_benchmark_with_the_rules_by_hand(tables_path):
    got = calc_bench.table(calc_bench.run(tables_path))
    assert got["bench"]["wrong"] == 0 and got["bench"]["right"] >= 54
    # two cases state an exception in their own row (S20 "다만 ... 제외한다", F14 "... 는 제외한다") and are conditional
    assert got["bench"]["right"] + got["bench"]["conditional_right"] >= 56
    assert got["blind"]["wrong"] == 0 and got["blind"]["right"] >= 10


# (right, conditional_right) at least, and never a wrong one
@pytest.mark.parametrize("run, ceiling", [(RULES_RUN, True), (RULES_RUN, False), (MODEL_RULES_RUN, True),
                                          (MODEL_RULES_RUN, False)])
def test_the_benchmark_with_the_rules_read(tables_path, run, ceiling):
    path = run_file(run, "annex_rules.jsonl")
    if path is None:
        pytest.skip(f"run {run} is not here")
    got = calc_bench.table(calc_bench.run(tables_path, path, ceiling))
    bench, blind = got["bench"], got["blind"]
    assert not bench["wrong"] and not blind["wrong"]
    assert bench["right"] + bench["conditional_right"] >= AT_LEAST[run, ceiling]
    assert blind["right"] >= 5


def test_the_benchmark_with_the_ceilings_looked_up(tables_path):
    path, looked = run_file(MODEL_RULES_RUN, "annex_rules.jsonl"), run_file(CEILINGS_RUN, "annex_ceilings.jsonl")
    if path is None or looked is None:
        pytest.skip("the rules or ceilings run is not here")
    got = calc_bench.table(calc_bench.run(tables_path, path, False, looked))         # no ceiling is given
    bench, blind = got["bench"], got["blind"]
    assert not bench["wrong"] and not blind["wrong"]
    assert bench["right"] + bench["conditional_right"] >= AT_LEAST[MODEL_RULES_RUN, True]
    assert blind["right"] >= 5
