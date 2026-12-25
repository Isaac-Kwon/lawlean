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

TABLES_RUN, RULES_RUN = "20261226-061155-annex_tables-1478", "20261226-061206-annex-rules-aabc"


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
    ({"column": []}, "values fit"), ({"row": ["다."]}, "no row fits"), ({"unit": "달러"}, "unknown unit"),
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
    got = ask([table(FINES)], rule_lines=[LESS, "1) 사소한 부주의인 경우"], facts={"reduce": True})
    assert (got["value"], got["applied"], got["review_candidate"]) == ("1000000..2000000", ["reduction"], True)
    got = ask([table(FINES)], rule_lines=MORE, facts={"aggravate": True})
    assert got["status"] == "refused" and "법 제9조" in got["reason"]
    got = ask([table(FINES)], rule_lines=MORE, facts={"aggravate": True, "ceiling": "2500000"})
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
    assert "not in the tables" in got[1]["reason"] and "converter error" in got[2]["reason"]
    assert (tmp_path / "out/view.json").is_file()
    assert stage.main([*common, "--dest", str(tmp_path / "count")]) == 0
    (row,) = rows_of(tmp_path / "count/rows.jsonl")
    assert (row["class"], row["cells"], row["stated"]) == ("all_cells", 3, 3)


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
    assert got["bench"]["wrong"] == 0 and got["bench"]["right"] >= 56
    assert got["blind"]["wrong"] == 0 and got["blind"]["right"] >= 10


@pytest.mark.parametrize("ceiling, bench, blind", [(True, 27, 8), (False, 20, 8)])
def test_the_benchmark_with_the_rules_read(tables_path, ceiling, bench, blind):
    path = run_file(RULES_RUN, "annex_rules.jsonl")
    if path is None:
        pytest.skip(f"run {RULES_RUN} is not here")
    got = calc_bench.table(calc_bench.run(tables_path, path, ceiling))
    assert got["bench"]["wrong"] == 0 and got["bench"]["right"] >= bench
    assert got["blind"]["wrong"] == 0 and got["blind"]["right"] >= blind
