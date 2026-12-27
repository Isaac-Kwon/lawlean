# SPDX-License-Identifier: Apache-2.0
"""Round 24: the longer of two measures, ordered reductions, two readings of one sentence, a rounding note."""

from collections import Counter

from lawlean.annex import rules, rules_forms


def run(step, records: list[dict], texts=()) -> dict:
    segments = [{"path": r["path"], "text": r["source"], "rules": [r["kind"]], "status": "partial"} for r in records]
    segments += [{"path": ["1.", str(n)], "text": t, "rules": [], "status": "none"} for n, t in enumerate(texts)]
    got = {"rules": records, "segments": segments}
    step("a", got, Counter(), [])
    return got


def rec(kind: str, source: str, modality="may", origin="pattern", **params) -> dict:
    return {"kind": kind, "params": params, "scope": "", "modality": modality, "limit": None, "applies_to": None,
            "conditions": [], "source": source, "path": ["1."], "unparsed": "", "origin": origin}


def test_one_sentence_with_two_measures():
    s = ("업무정지기간이 품목 업무정지기간보다 길거나 같은 경우에는 업무정지처분을 하고, 업무정지기간이 품목 업무정지기간보다 "
         "짧은 경우에는 업무정지처분과 품목 업무정지처분을 병과한다.")
    [r] = run(rules_forms.two_measures, [], [s])["rules"]
    assert (r["params"]["first"], r["params"]["second"], r["params"]["shorter"]) == \
        ("업무정지", "품목 업무정지", "both_whole")
    assert r["unparsed"] == rules_forms.UNREAD_LONGER


def test_two_measures_in_two_sentences():
    first = "영업정지 기간이 품목 제조정지 기간보다 길거나 같으면 영업정지 처분만 할 것"
    second = "영업정지 기간이 품목 제조정지 기간보다 짧으면 그 영업정지 처분과 그 초과기간에 대한 품목 제조정지 처분을 병과할 것"
    got = run(rules_forms.two_measures, [], [first, second])
    [r] = got["rules"]
    assert r["source"] == second and r["with_sentence"] == first
    assert r["params"]["shorter"] == "first_and_excess_of_second"
    assert [s["status"] for s in got["segments"]] == ["partial", "partial"]


def test_a_reduction_the_sentence_orders_is_not_a_power():
    for s, modality in (("영업정지기간 15일을 감경한다.", "must"), ("위반행위에 따라 감경 또는 가중한다.", "may"),
                        ("견책을 감경하는 경우에는 경고로 감경하고, 업무정지는 줄인다.", "may"),
                        ("15일을 감경할 수 있다.", "may")):
        [r] = run(rules_forms.ordered_reductions, [rec("reduction", s)])["rules"]
        assert r["modality"] == modality, s


def test_the_sentence_decides_between_two_names_of_a_measure():
    s = "지정 취소일 때에는 6개월의 검정업무정지 처분으로 감경할 수 있다."
    both = [rec("replacement", s, value="6개월", mode="exact", to="검정업무정지"),
            rec("replacement", s, origin="model", value="6개월", mode="exact", to="업무정지 처분")]
    assert [r["params"]["to"] for r in run(rules_forms.one_reading, both)["rules"]] == ["검정업무정지"] * 2


def test_a_half_up_rounding_says_that_no_remainder_is_named():
    _, [r], _ = rules.parse_sentence("이 경우 2,500원 미만은 버리고, 2,500원 이상은 5천원으로 올린다.")
    assert r["params"]["mode"] == "half_up" and "단수" in r["note"]
