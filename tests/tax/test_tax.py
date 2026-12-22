# SPDX-License-Identifier: Apache-2.0
"""TX0-TX2: operation patterns, exact rate tables, chain build and checks (fixtures, and the pilot law when the corpus is present)."""
from __future__ import annotations

from fractions import Fraction
from pathlib import Path

import pytest

from lawlean.tax import checks, chain, inventory, ops, ratetable, units

DATA = Path(__file__).resolve()
for _p in DATA.parents:
    if (_p / "data" / "legalize-kr" / "kr" / "소득세법").is_dir():
        DATA = _p / "data"
        break
else:
    DATA = None
needs_corpus = pytest.mark.skipif(DATA is None, reason="pinned corpus not present")

TABLE = """<img src="x" alt="y" >
┌────────┬────────────────┐
│과세표준        │세   율          │
├────────┼────────────────┤
│1,000만원 이하  │과세표준의 6퍼센트 │
├────────┼────────────────┤
│1,000만원 초과  │60만원 + (1,000만원을 초과하는 금액의 15퍼센트) │
│2,000만원 이하  │                 │
├────────┼────────────────┤
│2,000만원 초과  │{base} + (2,000만원을 초과하는 금액의 24퍼센트) │
└────────┴────────────────┘"""


def test_money_and_rates_are_exact():
    assert ratetable.won("1억5천만원".replace("원", "")) == 150_000_000
    assert ratetable.won("1,400만") == 14_000_000
    assert ratetable.rate("6퍼센트") == Fraction(6, 100)
    assert ratetable.rate("1천분의 15") == Fraction(15, 1000)
    assert ratetable.rate("1,000분의 1.5") == Fraction(3, 2000)


def test_table_parse_and_exact_tax():
    t = ratetable.parse(TABLE.format(base="210만원"))
    assert t["status"] == "parsed" and len(t["rows"]) == 3
    assert t["rows"][0]["lower"] is None and t["rows"][2]["upper"] is None
    assert ratetable.tax_at(t["rows"], 20_000_000) == 2_100_000      # 60만 + 1,000만 x 15%
    assert isinstance(ratetable.tax_at(t["rows"], 12_345_679), Fraction)


def test_image_only_table_is_reported_unparsed():
    p = ratetable.parse('text <img src="http://x" alt="img1" > more')
    assert p["status"] == "image_only" and p["rows"] == []


def _table_row(raw):
    return {"id": "t", "unit": "L1.A1.P1", "heading": "h", "parse": "parsed", "rows": ratetable.parse(raw)["rows"], "reason": ""}


class _C:  # the parts of a corpus the bracket checks touch
    by_uid = {}
    pin = ""
    sha = {}


def test_bracket_continuity_and_monotonicity_pass_and_flag():
    good = checks.bracket_checks([_table_row(TABLE.format(base="210만원"))], _C, "0" * 64)
    assert {r["check"]: r["result"] for r in good} == {"bracket_continuity": "pass", "monotonicity": "pass"}
    bad = checks.bracket_checks([_table_row(TABLE.format(base="200만원"))], _C, "0" * 64)
    r = {x["check"]: x for x in bad}
    assert r["bracket_continuity"]["result"] == "candidate"
    m = r["bracket_continuity"]["evidence"]["mismatches"][0]
    assert m["base_written"] == 2_000_000 and m["tax_at_lower_bound_from_below"] == "2100000"
    assert r["monotonicity"]["result"] == "candidate"            # the tax falls across 2,000만원


def test_cycle_detection():
    edges = [{"kind": "operation", "result": "a", "operands": [{"node": "b"}]}, {"kind": "operation", "result": "b", "operands": [{"node": "a"}]},
             {"kind": "operation", "result": "c", "operands": [{"node": "a"}]}]
    adj, _ = checks.graph_of(edges)
    comps = [c for c in checks.sccs({"a", "b", "c"}, adj) if len(c) > 1]
    assert [sorted(c) for c in comps] == [["a", "b"]]


def test_rule_table_loads_and_matches():
    forms = ops.load()
    ids = {f.id for f in forms}
    assert {"minus_take", "times_multiply", "rate_fraction", "cap_limit", "rate_table"} <= ids
    h = ops.match("총수입금액에서 필요경비를 공제한 금액", forms)
    assert "minus_take" in h and ops.operations_of(h, forms) == ["minus"]
    assert "rate_fraction" in ops.match("100분의 6을 곱하여", forms)
    assert len(ops.table_hash()) == 64


@needs_corpus
def test_every_rule_example_uid_still_matches():
    forms = ops.load()
    by_uid = {}
    for k in units.KINDS:
        by_uid.update({u.uid: u for u in units.load(DATA, "소득세법", k).units})
    for f in forms:
        assert f.example_uid in by_uid, f.id
        u = by_uid[f.example_uid]
        assert f.rx.search(u.raw if f.id == "rate_table" else u.text), f.id


@needs_corpus
def test_pilot_chain_has_the_statute_text_tables_and_lineage():
    r = chain.build({"data": DATA, "pin": "legalize-kr@test", "status": "all"}, None, {}, lambda s: None)
    t55 = next(t for t in r["tables"] if t["unit"] == "L001565.A55.P1")
    assert t55["parse"] == "parsed" and len(t55["rows"]) == 8
    assert t55["rows"][1]["base"] == 840_000 and t55["rows"][1]["threshold"] == 14_000_000
    assert t55["quantity"] == "aggregate_computed_tax"
    out = checks.run_all(r, {})
    c55 = [x for x in out if x["subject"] == "L001565.A55.P1"]
    assert {x["check"]: x["result"] for x in c55} == {"bracket_continuity": "pass", "monotonicity": "pass"}
    n = r["nodes"]["aggregate_taxable_income"]
    assert n["defined_at"][0]["uid"] == "L001565.A14.P2" and n["defined_at"][0]["how"] == "definition"
    ops_e = [e for e in r["edges"] if e["kind"] == "operation" and e["unit"] == "L001565.A15.I3"]
    assert ops_e and ops_e[0]["result"] == "aggregate_total_determined_tax"
    for item in (*r["nodes"].values(), *r["edges"], *r["tables"], *out):
        lin = item["lineage"]
        assert lin["method"] == "rule_based" and lin["model"] is None and lin["rule"].startswith("tax_")
    st = {e["status"] for e in r["edges"] if e["kind"] == "operation"}
    assert st <= {"in_force", "not_yet_effective"}
    assert any(x["check"] == "effective_date_split" and x["result"] == "candidate" for x in out)


@needs_corpus
def test_status_filter_never_mixes_versions():
    r = chain.build({"data": DATA, "status": "in_force"}, None, {}, lambda s: None)
    assert {e.get("status") for e in r["edges"]} <= {"in_force"}
    assert all(u.status == "in_force" for u in r["c"].by_uid.values())


@needs_corpus
def test_inventory_counts_and_sample(tmp_path):
    cfg = {"data": DATA, "companions": False, "sample_n": 20}
    res = inventory.run(cfg, lambda n: tmp_path / n, {}, lambda s: None)
    assert res["counts"]["sample"] == 20
    rows = (tmp_path / "sample_for_judge.tsv").read_text(encoding="utf-8").splitlines()
    assert len(rows) == 21 and all(r.split("\t")[5] == "" for r in rows[1:])     # judge columns stay empty
    assert res["counts"]["pilot_by_form"]["rate_fraction"]["소득세법/법률"] > 50


# ---- TX7: shapes found in the pinned text (short excerpts of 소득세법 and 지방세법 tables) ----
ROWS_NO_SEPARATOR = """┌──────────────┬──────────────────────┐
│과세표준                    │세  율                                      │
├──────────────┼──────────────────────┤
│6천만원 이하                │1,000분의 0.5                               │
│6천만원 초과 1억5천만원 이하│30,000원+6천만원 초과금액의 1,000분의 1     │
│1억5천만원 초과 3억원 이하  │120,000원+1억5천만원 초과금액의 1,000분의 2 │
│3억원 초과                  │420,000원+3억원 초과금액의 1,000분의 3.5    │
└──────────────┴──────────────────────┘"""

ROWS_BLANK_SEPARATED = """┌──────────────┬─────────────────────┐
│과세표준 │세 율 │
├──────────────┼─────────────────────┤
│ 5,000만원 이하 │ 1,000분의 2 │
│ │ │
│ 5,000만원 초과 1억원 이하 │ 10만원＋5,000만원 초과금액의 1,000분의 3│
│ │ │
│ 1억원 초과 │ 25만원＋1억원 초과금액의 1,000분의 5 │
└──────────────┴─────────────────────┘"""

BRACKET_FORMULA = """┌───────────────┬───────────────────────┐
│수입금액 │적 용 률 │
├───────────────┼───────────────────────┤
│가. 100억원 이하 │1만분의 30 │
├───────────────┼───────────────────────┤
│나. 100억원 초과 500억원 이하 │3천만원 ＋ [(수입금액 － 100억원) × 1만분의 │
│ │20] │
├───────────────┼───────────────────────┤
│다. 500억원 초과 │1억1천만원 ＋ [(수입금액 － 500억원) × │
│ │1만분의 3] │
└───────────────┴───────────────────────┘"""

IDENTITY_ROW = """┌─────────────┬────────────────────────┐
│총연금액                  │공제액                                          │
├─────────────┼────────────────────────┤
│350만원 이하              │총연금액                                        │
├─────────────┼────────────────────────┤
│350만원 초과 700만원 이하 │350만원＋(350만원을 초과하는 금액의 100분의 40) │
├─────────────┼────────────────────────┤
│1400만원 초과             │630만원＋(1400만원을 초과하는 금액의 100분의    │
│                          │10)                                             │
└─────────────┴────────────────────────┘"""

FORMULA_BOX = """┌─────────────────────────────────────────┐
│계 산 식                                                                          │
├─────────────────────────────────────────┤
│제2기분 세액 × 금융회사 등의 예금이자율 등을 고려하여 대통령령으로 정하는 이자율 │
└─────────────────────────────────────────┘"""


def test_rows_without_separator_lines_split_by_bracket():
    p = ratetable.parse(ROWS_NO_SEPARATOR)
    assert p["status"] == "parsed" and len(p["rows"]) == 4
    assert ratetable.tax_at(p["rows"], 100_000_000) == 30_000 + 40_000_000 * Fraction(1, 1000)
    assert p["rows"][3]["rate_num"] == 7 and p["rows"][3]["rate_den"] == 2000


def test_rows_separated_by_blank_lines():
    p = ratetable.parse(ROWS_BLANK_SEPARATED)
    assert p["status"] == "parsed" and [r["base"] for r in p["rows"]] == [0, 100_000, 250_000]
    assert p["rows"][1]["lower"] == 50_000_000 and p["rows"][1]["upper"] == 100_000_000


def test_base_plus_bracketed_formula_is_exact_and_continuous():
    p = ratetable.parse(BRACKET_FORMULA)
    assert p["status"] == "parsed" and len(p["rows"]) == 3
    assert p["rows"][1]["subject"] == "수입금액" and p["rows"][1]["threshold"] == 10_000_000_000
    # the next bracket's base equals the previous bracket's value at the boundary (30M + 400억 x 20/10000 = 110M)
    assert ratetable.tax_at(p["rows"], 50_000_000_000) == 110_000_000 == p["rows"][2]["base"]


def test_amount_itself_row_is_rate_one_and_wrapped_rate_cell_joins():
    p = ratetable.parse(IDENTITY_ROW)
    assert p["status"] == "parsed"
    assert (p["rows"][0]["rate_num"], p["rows"][0]["rate_den"]) == (1, 1)
    assert p["rows"][2]["rate_den"] == 10 and p["rows"][2]["lower"] == 14_000_000


def test_formula_box_stays_unparsed():
    p = ratetable.parse(FORMULA_BOX)
    assert p["status"] == "unparsed" and p["rows"] == []


@needs_corpus
def test_default_reads_no_text_after_the_reference_date():
    r = chain.build({"data": DATA}, None, {}, lambda s: None)
    c = r["c"]
    assert all(lf.status != "not_yet_effective" for lf in c.files.values())
    assert all(t["basis"] in ("pinned", "inforce_overlay") and t["status"] == "in_force" for t in r["tables"])
    for f in c.future:
        assert f["effective"] > "2026-12-09"
