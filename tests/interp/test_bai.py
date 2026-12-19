# SPDX-License-Identifier: Apache-2.0
import interp_fixtures as fx
from interp_run import analyse, rows

from lawlean.interp import bai


def test_conclusion_classes():
    assert bai.classify("검토하였다. 따라서 제공할 수 있다고 판단된다.") == "permitted"
    assert bai.classify("이 건은 지급할 수 없다.") == "not_permitted"
    assert bai.classify("A는 할 수 있으나 B는 할 수 없다.") == "mixed"
    assert bai.classify("검토 결과를 통보한다.") == "unclear" and bai.classify("") == "no_body" and bai.classify("  ") == "no_body"
    assert bai.classify("앞에서 할 수 없다고 하였다. 설명한다. 다음과 같다. 그러므로 가능하다.") == "permitted"      # only the tail counts


def test_conclusion_classes_real_shapes():
    """Closing sentences as written in the opinions."""
    # a negative outcome that was labelled permitted ("가능성" is not 가능; "(기각)" closes the claim)
    assert bai.classify("이에 ㉮㉮시는 四대교 건설에 따른 조선소 향후 매출감소 가능성에 대한 영업손실은 재산권보장의 대상이 아니므로 "
                        "보상하지 않아도 될 것으로 판단됨(기각)") == "not_permitted"
    # "부적정" contains "적정"
    assert bai.classify("신청기관의 의견은 관련 규정에 비추어 부적정하다고 사료됨") == "not_permitted"
    assert bai.classify("신청기관의 의견은 관련 규정에 비추어 적정하지 않다고 사료됨") == "not_permitted"
    assert bai.classify("신청기관의 의견은 관련 규정에 비추어 적정하다고 사료됨") == "permitted"
    assert bai.classify("리콜업무를 처리하는 것은 가능하다고 판단") == "permitted"


def test_bai_opinions_and_units(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, dest = analyse("bai", tmp_path, g, c)
    by = {r["opinion"]: r for r in rows(dest)}
    assert by["baiPvcs:1"]["class"] == "permitted" and "L011357.A17" in by["baiPvcs:1"]["units"]
    assert by["baiPvcs:2"]["class"] == "not_permitted" and "L001234.A90" in by["baiPvcs:2"]["units"]
    units = {r["uid"]: r for r in rows(dest, "by_unit.jsonl")}
    assert units["L011357.A17"]["permitted"] == 1 and units["L011357.A15"]["opinions"] == 1       # 판단기준 cites 제15조
    assert job.counts["opinions"] == 2


def test_bai_restricted_to_a_law(tmp_path):
    g, c = fx.graph(tmp_path / "g"), fx.cache(tmp_path / "cache")
    job, dest = analyse("bai", tmp_path, g, c, laws=["근로기준법"])
    assert [r["opinion"] for r in rows(dest)] == ["baiPvcs:2"]
