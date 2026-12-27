# SPDX-License-Identifier: Apache-2.0
"""Round 25: a proviso belongs to the sentence before it, and an exemption says what it shares."""

from collections import Counter

from lawlean.annex import rules_reach


def run(step, records: list[dict], texts: list[tuple]) -> dict:
    got = {"rules": records, "segments": [{"path": p, "text": t, "rules": [], "status": "full"} for p, t in texts]}
    step("a", got, Counter(), [])
    return got


def rec(kind: str, source: str, path=("1.",), **params) -> dict:
    return {"kind": kind, "params": params, "scope": "", "modality": "may", "limit": None, "applies_to": None,
            "conditions": [], "source": source, "path": list(path), "unparsed": "", "origin": "model"}


ALONE = "다음의 어느 하나에 해당하는 경우 과태료를 면제할 수 있다."
ARREARS = "다만, 과태료를 체납하고 있는 위반행위자에 대해서는 그렇지 않다."


def test_the_arrears_bar_of_an_exemption_is_on_the_exemption():
    got = run(rules_reach.bar_waivers, [rec("exclusion", ALONE, ("1.", "다."), waiver="allowed")],
              [(["1.", "다."], ALONE), (["1.", "다."], ARREARS)])
    assert [c["text"] for c in got["rules"][0]["unless"]] == ["과태료를 체납하고 있는 위반행위자"]


def test_a_bar_on_the_exemption_alone_leaves_the_reduction():
    both = "처분을 면제하거나 2분의 1의 범위에서 경감할 수 있다."
    bar = "다만, 등록취소에 해당하는 행정처분에 대해서는 이를 면제할 수 없다."
    got = run(rules_reach.bar_waivers, [rec("reduction", both, waiver="allowed", fraction="1/2")],
              [(["1."], both), (["1."], bar)])
    [r] = got["rules"]
    assert r["params"]["waiver"] == "allowed_except" and r["params"]["waiver_unless"] == [bar] and not r.get("unless")


def test_an_exemption_says_what_it_shares():
    both = "과태료 금액의 2분의 1 범위에서 줄이거나 면제할 수 있다."
    got = run(rules_reach.mark_waivers, [rec("reduction", both, waiver="allowed"), rec("exclusion", ALONE, waiver="allowed")], [])
    assert [r["params"]["waiver_shares"] for r in got["rules"]] == ["sentence", "alone"]
