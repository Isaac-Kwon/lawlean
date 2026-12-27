# SPDX-License-Identifier: Apache-2.0
"""Slots added by `split`, the "cannot" mark and the delegation flag, on invented sentences."""
from lawlean.corpus import slots as S
from lawlean.nlp.decompose import decompose

LID = "L000000"


def art(text):
    return {"kind": "article", "num": 1, "branch": 0, "text": text, "children": []}


def ids(slots):
    return [s["slot"] for s in slots]


def test_modal_connective_without_comma_gets_its_own_slot():
    a = art("법원은 과태료를 정할 수 있고 사람을 데려올 수 있다. 기관은 이를 알려야 한다.")
    assert ids(S.article_slots(LID, a)) == ["N1", "N2"]
    split = S.article_slots(LID, a, split=True)
    assert ids(split) == ["N1", "N1b", "N2"]
    assert split[1]["added"] and split[1]["tail"].endswith("데려올 수 있다.")
    assert split[2]["tail"] == S.article_slots(LID, a)[1]["tail"]


def test_may_in_a_proviso_gets_its_own_slot():
    a = art("관리인은 물건을 팔 수 없다. 다만, 허가를 받은 경우에는 팔 수 있다. 장관은 이를 확인하여야 한다.")
    split = S.article_slots(LID, a, split=True)
    assert ids(split) == ["N1", "N1b", "N2"]
    assert split[0]["proviso"] and split[1]["from_proviso"]
    assert ids(S.article_slots(LID, a)) == ["N1", "N2"]
    assert S.split_for(["N1", "N1b"]) and not S.split_for(["N1", "N2"])


def test_modifier_is_not_a_split_point():
    assert S.modal_parts("이용할 수 있고 볼 수 있는 곳에 두어야 한다.") == ["이용할 수 있고 볼 수 있는 곳에 두어야 한다."]


def test_mark_names_only_the_ending():
    assert S.hint("누구든지 들어갈 수 없다.") == "cannot"
    assert S.hint("이를 청구하지 못한다.") == "cannot"
    assert S.hint("누설하여서는 아니 된다.") == "prohibition"


def test_delegation_flag_needs_the_slot_predicate():
    flags = lambda t: [c["frame"].get("delegation") for c in decompose(t)]
    assert flags("필요한 사항은 대통령령으로 정한다.") == ["대통령령"]
    assert flags("대통령령으로 정하는 바에 따라 신고하여야 한다.") == [None]
    assert flags("총리령으로 정하는 규모 이상의 거래를 할 수 없다.") == [None]
