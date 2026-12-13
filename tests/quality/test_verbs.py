# SPDX-License-Identifier: Apache-2.0
from lawlean.quality import verbs


def test_artefacts_are_dropped_and_spaced_actions_joined():
    assert verbs.clean("승인 받다") == "승인받다"
    assert verbs.clean("조치 하다") == "조치하다"
    assert verbs.clean("목적 하다") == "목적으로 하다"
    assert verbs.clean("금액 하다") is None and verbs.clean("않는다") is None
    assert verbs.clean("그러하지 아니하다") == "그러하지 아니하다"


def test_relatives_only_lists_known_verbs():
    near, flag, note = verbs.relatives("갈음하다", {"갈음하다", "대체하다"})
    assert near == ["대체하다"] and flag and note
