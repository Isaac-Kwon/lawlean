# SPDX-License-Identifier: Apache-2.0
"""An ordered replacement whose case is open, a lead that only announces grounds, and how far a sentence read for the
reduction alone reaches."""
from test_annex_calc_round27 import ask, cell, heavier, month, reduction


def column(n, head="업무정지 또는 수수료 수납 중단 기간"):
    return [cell(1, f"{n}개월", "가. 위반", head, {"type": "duration", "value": str(n), "unit": "개월"})]


def ordered(to="수수료 수납 중단"):
    return {**heavier(to), "modality": "must"}


def values(got):
    return [c["value"] for c in got["cases"]]


Q = {"unit": "개월", "row": ["가."]}


def test_an_ordered_replacement_left_open_names_both_measures():
    got = ask(column(1), [ordered()], **Q)
    assert got["status"] == "conditional" and values(got) == ["수수료 수납 중단", "업무정지 1개월"], got
    assert all("업무정지 처분을 받은 날부터" in c["assume"][0]["condition"] for c in got["cases"]), got
    got = ask(column(1), [ordered()], **Q, facts={"holds": ["3년 이내에 다시"]})
    assert got["status"] == "value" and got["value"] == "수수료 수납 중단", got
    got = ask(column(1), [ordered()], **Q, facts={"not_holds": ["3년 이내에 다시"]})
    assert got["status"] == "value" and got["value"] == "1", got


def test_a_power_to_replace_stays_an_open_ground():
    got = ask(column(1), [{**heavier(), "modality": "may"}], **Q)
    assert got["status"] == "value" and got["value"] == "1" and got["open_grounds"], got


def test_a_window_from_the_sentence_of_the_replacement_is_counted_whatever_the_case():
    window = {"kind": "repeat_window", "source": ordered()["source"], "path": ["1."], "unparsed": "",
              "conditions": ordered()["conditions"], "params": {"years": "3", "same": "same violation"}}
    got = ask(column(1), [window, ordered()], **Q,
              facts={"offence": {"count": 2, "priors": [{"years_ago": 2, "ordinal": 1}]}})
    assert values(got) == ["수수료 수납 중단", "업무정지 1개월"], got
    got = ask(column(1), [window, ordered()], **Q, facts={"offence": {"count": 1}})
    assert got["status"] == "value" and got["value"] == "1", got


def grounds(lead):
    return [{"mark": "", "of": "inline", "text": lead},
            {"mark": "", "of": "listed", "text": "공익상 필요하다고 인정되는 경우"}]


def test_a_stated_ground_meets_the_lead_that_announces_it():
    cells = [cell(1, "업무정지 6개월", "가. 위반", "1차", month(6))]
    q = {"unit": "susp", "row": ["가."], "column": ["1차"], "facts": {"reduce": True}}
    lead = "다음 각 목의 어느 하나에 해당하는 사유가 있는 경우 행정처분기준이 업무정지에 해당하는 때에는"
    got = ask(cells, [reduction(conditions=grounds(lead))], **q)
    assert got["status"] == "range" and got["value"] == "3..6", got
    other = "다음 각 목의 어느 하나에 해당하는 사유가 있는 경우 소상공인인 때에는"       # says more: that stays open
    got = ask(cells, [reduction(conditions=grounds(other))], **q)
    assert got["status"] == "conditional", got


def test_a_sentence_read_for_the_reduction_alone_is_not_taken_past_a_limit_of_both():
    cells = [cell(1, "업무정지 6개월", "가. 위반", "1차", month(6))]
    q = {"unit": "susp", "row": ["가."], "column": ["1차"], "facts": {"reduce": True}}
    for text, missing, status in (
            ("처분을 가중(1년을 초과할 수 없다)하거나 감경할 수 있다.", "aggravation", "range"),
            ("처분을 가중하거나 감경할 수 있되 합산 기간은 1년을 초과할 수 없다.", "aggravation", "refused"),
            ("처분을 가중하거나 감경할 수 있다.", "cap", "refused")):
        segment = {"text": text, "path": ["1."], "status": "partial", "unparsed": text, "missing": [[missing, text]]}
        got = ask(cells, [reduction(source=text)], [segment], **q)
        assert got["status"] == status, (text, got)
