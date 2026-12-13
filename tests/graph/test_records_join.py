# SPDX-License-Identifier: Apache-2.0
"""Rule-made records joined to graph edges by their place in the unit text."""
from collections import Counter

from lawlean.graph import records


def test_two_phrases_in_one_sentence_join_their_own_edges():
    text = "신청은 대통령령으로 정하는 바에 따라 하고, 수수료는 보건복지부령으로 정한다. 제3조를 준용한다."
    recs = {"run": "r1", "mutatis": {"U": [{"sentence": "제3조를 준용한다", "targets": [{"uid": "L1.A3"}],
                                          "substitutions": [], "status": "decided", "why": None, "rule": "mutatis/1"}]},
            "delegation": {"U": [
                {"sentence": "신청은 대통령령으로 정하는 바에 따라 하고, 수수료는 보건복지부령으로 정한다", "instrument": "대통령령",
                 "what": "방법ㆍ절차", "status": "decided", "why": None, "rule": "delegation_wording/1"},
                {"sentence": "신청은 대통령령으로 정하는 바에 따라 하고, 수수료는 보건복지부령으로 정한다", "instrument": "보건복지부령",
                 "what": "수수료", "status": "decided", "why": None, "rule": "delegation_wording/1"}]}}
    edges = [{"kind": "delegation", "surface": "대통령령으로 정하", "start": text.index("대통령령")},
             {"kind": "delegation", "surface": "보건복지부령으로 정한", "start": text.index("보건복지부령")},
             {"kind": "mutatis", "surface": "준용한다", "start": text.index("준용한다")}]
    stats = Counter()
    records.join(text, edges, recs, "U", stats)
    assert [e.get("what") for e in edges[:2]] == ["방법ㆍ절차", "수수료"]
    assert edges[2]["targets"] == ["L1.A3"] and edges[2]["record"]["run"] == "r1"
    assert stats == {"delegation_joined": 2, "mutatis_joined": 1, "mutatis_records_unjoined": 0}
