# SPDX-License-Identifier: Apache-2.0
import interp_fixtures as fx
from interp_run import analyse, rows

from lawlean.interp import bai


def test_conclusion_classes():
    assert bai.classify("검토하였다. 따라서 제공할 수 있다고 판단된다.") == "permitted"
    assert bai.classify("이 건은 지급할 수 없다.") == "not_permitted"
    assert bai.classify("A는 할 수 있으나 B는 할 수 없다.") == "mixed"
    assert bai.classify("검토 결과를 통보한다.") == "unclear" and bai.classify("") == "unclear"
    assert bai.classify("앞에서 할 수 없다고 하였다. 설명한다. 다음과 같다. 그러므로 가능하다.") == "permitted"      # only the tail counts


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
