# SPDX-License-Identifier: Apache-2.0
"""A share that is a ceiling is not a share something is reduced or raised by."""
import pytest

from lawlean.annex import rules_model


@pytest.mark.parametrize("text, kind, fraction", [
    ("라목에 따른 과태료의 감경사유가 2개 이상인 경우 해당 사유에 따른 감경의 범위를 합하여 감경할 수 있으나 "
     "그 합은 100분의 75의 범위를 초과할 수 없다.", "reduction", "100분의 75"),
    ("감경 사유가 여러 개 있는 경우라도 감경할 수 있는 범위는 과태료 금액의 2분의 1을 넘을 수 없다.", "reduction", "2분의 1"),
    ("중소기업의 경우에는 연차별 가중평균액의 100분의 2를 초과하지 않는 범위에서 해당 금액의 2배를 더한다.",
     "aggravation", "100분의 2"),
])
def test_ceiling_is_not_a_share_of_change(text, kind, fraction):
    records, _, refused = rules_model.map_sentence(
        text, {"rules": [{"kind": kind, "quote": text, "fraction": fraction}]})
    assert not [r for r in records if r["kind"] == kind]
    assert [r["check"] for r in refused] == ["ceiling"]


@pytest.mark.parametrize("text, kind", [
    ("과태료 금액의 2분의 1을 넘지 않는 범위에서 감경할 수 있다.", "reduction"),
    ("처분기준의 2분의 1 범위에서 가중할 수 있되, 합산한 기간은 1년을 초과할 수 없다.", "aggravation"),
])
def test_share_up_to_which_it_is_changed_stays(text, kind):
    records, _, refused = rules_model.map_sentence(
        text, {"rules": [{"kind": kind, "quote": text, "fraction": "2분의 1"}]})
    assert [r["kind"] for r in records if r["kind"] == kind] == [kind]
    assert not refused
