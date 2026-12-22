# SPDX-License-Identifier: Apache-2.0
"""TX11: clause-level chain rules, each on a short excerpt of the statute text (and a corpus check when present)."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from lawlean.tax import chain, clauses

DATA = None
for _p in Path(__file__).resolve().parents:
    if (_p / "data" / "legalize-kr" / "kr" / "소득세법").is_dir():
        DATA = _p / "data"
        break
needs_corpus = pytest.mark.skipif(DATA is None, reason="pinned corpus not present")

AMAP = {"이자소득금액": ("interest", False), "배당소득금액": ("dividend", False), "사업소득금액": ("business", False),
        "종합소득금액": ("agg", False), "종합소득공제": ("ded", False), "종합소득과세표준": ("base", False),
        "산출세액": ("tax", True), "세액공제액": ("credits", False), "감면세액": ("reduce", False)}
RX = re.compile("|".join(sorted(map(re.escape, AMAP), key=len, reverse=True)))


def ments(t):
    return [{"node": AMAP[m.group(0)][0], "surface": m.group(0), "pos": m.start(), "end": m.end(), "weak": AMAP[m.group(0)][1]}
            for m in RX.finditer(t)]


def test_mask_keeps_definitions_and_hides_asides():
    s = '산출세액(제62조에 따른 감면세액은 제외한다)에서 공제(이하 "종합소득공제"라 한다)'
    m = clauses.mask_parens(s)
    assert len(m) == len(s) and "감면세액" not in m and "종합소득공제" in m


def test_sum_clause_is_its_own_step():
    s = ('과세표준(이하 "종합소득과세표준"이라 한다)은 이자소득금액, 배당소득금액 및 사업소득금액의 합계액'
         '(이하 "종합소득금액"이라 한다)에서 공제(이하 "종합소득공제"라 한다)를 적용한 금액으로 한다.')
    cl, rest = clauses.sum_clauses(s, ments)
    assert len(cl) == 1 and cl[0]["result"] == "agg"
    assert [o["node"] for o in cl[0]["operands"]] == ["interest", "dividend", "business"]
    assert [m["node"] for m in ments(rest)] == ["base", "agg", "ded"]       # the rest computes from the sum, not its parts


def test_no_sum_clause_without_a_sum_word():
    cl, rest = clauses.sum_clauses('이자소득금액과 배당소득금액(이하 "종합소득금액"이라 한다)', ments)
    assert cl == [] and "이자소득금액" in rest


def test_operand_window_keeps_minuend_and_deduction_only():
    s = "해당 과세기간의 종합소득금액에 대한 산출세액에서 감면세액과 세액공제액을 공제한 금액을 납부하여야 한다."
    a = s.index("에서 ")
    ms = clauses.operand_window(s, ments(s), [(a, s.index("공제한") + 3)])
    assert [m["node"] for m in ms] == ["tax", "reduce", "credits"]          # 종합소득금액 (an earlier aside) is out


def test_pay_result():
    assert clauses.pay_result("산출세액에서 감면세액을 공제한 금액을 납세지 관할 세무서에 납부하여야 한다.")
    assert not clauses.pay_result("산출세액에서 감면세액을 공제한 금액으로 한다.")


def test_list_clause():
    assert clauses.list_clause("확정신고납부를 할 때에는 다음 각 호의 세액을 공제하여 납부한다.")
    assert not clauses.list_clause("다음 각 호의 세액을 합산한다.")


def test_cited_target():
    t = clauses.cited_target("제65조에 따른 ", "L1.A76")
    assert t["article"] == "65" and not t["same_article"]
    t = clauses.cited_target("제15조제3호에 따른 ", "L1.A85")
    assert (t["article"], t["item"]) == ("15", "3")
    t = clauses.cited_target("제56조의2제1항에 따른 ", "L1.A9")
    assert (t["article"], t["paragraph"]) == ("56_2", "1")
    t = clauses.cited_target("제2호에 따라 계산한 ", "L1.A15")
    assert t["same_article"] and t["item"] == "2"
    assert clauses.cited_target("이 법에 따른 ", "L1.A1") is None


def test_credit_from_tax_only_in_credit_articles():
    s = "거주자의 종합소득금액에 합산되어 있는 경우에는 그 금액을 종합소득 산출세액에서 공제한다."
    assert clauses.credit_from_tax("배당세액공제", s) == "credit"
    assert clauses.credit_from_tax("세액의 감면", "종합소득 산출세액에서 그 세액에 비율을 곱한 금액 상당액을 감면한다.") == "reduction"
    assert clauses.credit_from_tax("과세표준의 계산", s) is None


@needs_corpus
def test_pilot_chain_reads_the_statement_not_the_unit():
    r = chain.build({"data": DATA, "status": "in_force", "pin": "", "today": "2026-12-09"}, None, {}, lambda *_: None)
    pairs = {(o["node"], e["result"]) for e in r["edges"] if e["kind"] == "operation" and e["result"] for o in e["operands"]}
    # aggregate step, then taxable income from the aggregate (not from the six amounts)
    assert ("interest_income_amount", "aggregate_income_amount") in pairs
    assert ("aggregate_income_amount", "aggregate_taxable_income") in pairs
    assert ("interest_income_amount", "aggregate_taxable_income") not in pairs
    # results into the settlement amounts
    assert ("aggregate_computed_tax", "tax_credits") in pairs and ("aggregate_computed_tax", "tax_reductions") in pairs
    assert ("tax_reductions", "aggregate_determined_tax") in pairs
    assert ("aggregate_determined_tax", "tax_payable") in pairs and ("prepaid_tax", "tax_payable") in pairs
    assert ("withholding_tax", "prepaid_tax") in pairs and ("interim_prepayment", "prepaid_tax") in pairs
    # no amount feeds the computed tax merely by sitting in the same unit
    assert ("business_income_amount", "aggregate_computed_tax") not in pairs
    nodes = r["nodes"]
    assert nodes["aggregate_total_determined_tax"]["defined_at"][0]["uid"].endswith(".A15.I3")
    assert nodes["tax_payable"]["defined_at"][0]["uid"].endswith(".A76.P1")
    assert any(h["uid"].endswith(".A82") for h in nodes["ad_hoc_assessed_tax"]["defined_at"])
