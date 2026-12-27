# SPDX-License-Identifier: Apache-2.0
"""What the authority weighs, an exception of one of two measures, a replacement marked heavier, and a reduction whose
lead condition is denied."""
from lawlean.annex import calc_run


def cell(r, literal, row, column, value, c=1):
    return {"r": r, "c": c, "rs": 1, "cs": 1, "role": "value", "literal": literal, "row_key": [row],
            "columns": [column], "value": value}


def month(n, action="업무정지"):
    return {"type": "suspension", "action": action, "period": [{"value": str(n), "unit": "개월"}]}


def ask(cells, rules=(), segments=(), **query):
    return calc_run.safe_answer({"id": "t", "annex": "A", **query},
                                {"id": "A", "title": "처분기준", "tables": [{"cells": cells}]},
                                {"rules": list(rules), "segments": list(segments)}, True, {}, None)


def reduction(source="위반행위가 사소한 경우에는 처분기준의 2분의 1 범위에서 감경할 수 있다.", conditions=(), **more):
    params = {"object": "처분", "fraction": "1/2", "mode": "up_to", **more.pop("params", {})}
    return {"kind": "reduction", "source": source, "modality": "may", "scope": "", "path": ["1."], "unparsed": "",
            "conditions": list(conditions), "params": params, **more}


def test_a_weighed_phrase_is_named_in_the_doubts_and_is_no_condition():
    phrase = "위반행위의 동기와 결과를 고려하여"
    cells = [cell(1, "업무정지 6개월", "가. 위반", "1차", month(6))]
    q = {"unit": "susp", "row": ["가."], "column": ["1차"], "facts": {"reduce": True}}
    plain = ask(cells, [reduction()], **q)
    got = ask(cells, [reduction(params={"weighed": [phrase]})], **q)
    assert got["value"] == plain["value"] == "3..6" and got["status"] == plain["status"] and not got["cases"], got
    assert any(phrase in d for d in got["doubts"]) and got["review_candidate"] == plain["review_candidate"], got
    unasked = ask(cells, [reduction(params={"weighed": [phrase]})], **{**q, "facts": {}})
    assert not any(phrase in d for d in unasked["doubts"]), unasked


MEASURES = [cell(1, "4개월", "가. 거짓 수령", "지급제한 기준", {"type": "duration", "value": "4", "unit": "개월"}),
            cell(1, "5개월", "가. 거짓 수령", "등록제한 기간",
                 {"type": "duration", "value": "5", "unit": "개월"}, c=2),
            cell(2, "4개월", "다. 요건 미달", "지급제한 기준", {"type": "duration", "value": "4", "unit": "개월"}),
            cell(2, "5개월", "다. 요건 미달", "등록제한 기간",
                 {"type": "duration", "value": "5", "unit": "개월"}, c=2)]


def excepted():
    return reduction(source="지급제한 기준(가목은 제외한다) 또는 등록제한 기준의 2분의 1 범위에서 감경할 수 있다.",
                     except_of_measure={"measure": "지급제한", "words": "가목은 제외한다", "items": "가목",
                                        "list": [{"under": "", "mark": "가"}]})


def test_an_exception_of_one_measure_leaves_the_other_reducible():
    q = {"row": ["가."], "facts": {"reduce": True}}
    got = ask(MEASURES, [excepted()], unit="개월", column=["지급제한"], **q)
    assert got["value"] == "4" and not got["applied"], got
    assert any("가목" in d for d in got["doubts"]), got
    got = ask(MEASURES, [excepted()], unit="개월", column=["등록제한"], **q)
    assert got["value"] == "5/2..5" and [a["kind"] for a in got["applied"]] == ["reduction"], got


def test_a_row_outside_the_exception_is_reducible_in_both_measures():
    got = ask(MEASURES, [excepted()], unit="개월", column=["등록제한"], row=["다."], facts={"reduce": True})
    assert got["value"] == "5/2..5", got


def heavier(to="수수료 수납 중단"):
    case = "업무정지 처분을 받은 날부터 3년 이내에 다시 같은 위반행위를 한 경우"
    return {"kind": "replacement", "source": f"{case}에는 {to} 처분을 해야 한다.", "modality": "must", "scope": "",
            "path": ["1."], "unparsed": "", "conditions": [{"mark": "", "of": "inline", "text": case}],
            "params": {"mode": "replace", "from": "업무정지", "to": to, "direction": "heavier"}}


def test_a_replacement_marked_heavier_is_applied_only_where_its_case_is_given():
    cells = [cell(1, "업무정지 6개월", "가. 위반", "2차", month(6))]
    q = {"unit": "susp", "row": ["가."], "column": ["2차"]}
    got = ask(cells, [heavier()], **q)                          # ordered and not stated: both measures
    assert [c["value"] for c in got["cases"]] == ["수수료 수납 중단", "업무정지 6개월"], got
    got = ask(cells, [heavier()], **q, facts={"not_holds": ["3년 이내에 다시"]})
    assert got["value"] == "6" and not got["applied"], got
    got = ask(cells, [heavier()], **q, facts={"holds": ["3년 이내에 다시"]})
    assert got["value"] == "수수료 수납 중단" and got["applied"], got
    got = ask(cells, [heavier("경고")], **q, facts={"holds": ["3년 이내에 다시"]})      # applied as ordered, not ranked
    assert got["value"] == "경고", got


def test_a_reduction_whose_lead_condition_is_denied_is_not_applied():
    case = {"mark": "", "of": "carried", "text": "고의성이 없다고 인정되는 경우에는"}
    cells = [cell(1, "업무정지 6개월", "가. 위반", "1차", month(6))]
    got = ask(cells, [reduction(conditions=[case])], unit="susp", row=["가."], column=["1차"],
              facts={"reduce": True, "not_holds": ["고의성이 없다"]})
    assert got["value"] == "6" and not got["applied"], got


def test_a_sentence_read_for_its_window_still_names_its_replacement():
    said = {**heavier(), "modality": "may"}
    window = {"kind": "repeat_window", "source": said["source"], "path": ["1."], "conditions": [], "unparsed": "",
              "params": {"years": "3", "same": "same violation"}}
    cells = [cell(1, "6개월", "가. 위반", "2차", {"type": "duration", "value": "6", "unit": "개월"})]
    got = ask(cells, [window, said], unit="개월", row=["가."], column=["2차"],
              facts={"offence": {"count": 2, "priors": [{"years_ago": 2, "ordinal": 1}]}})
    assert got["value"] == "6" and [g["source"] for g in got["open_grounds"]] == [said["source"]], got


def test_a_sentence_that_lacks_only_the_raise_still_reduces():
    held = reduction(source="다음 사유가 있으면 처분을 가중하거나 감경(제1호는 제외한다)할 수 있다.")
    segment = {"text": held["source"], "path": ["1."], "status": "partial", "unparsed": held["source"],
               "missing": [["aggravation", held["source"]]]}
    cells = [cell(1, "업무정지 6개월", "가. 위반", "1차", month(6))]
    q = {"unit": "susp", "row": ["가."], "column": ["1차"]}
    got = ask(cells, [held], [segment], **q, facts={"reduce": True})
    assert got["value"] == "3..6", got
    got = ask(cells, [held], [segment], **q, facts={"aggravate": True})
    assert got["status"] == "refused", got
    lacking = {**segment, "missing": [["reduction", held["source"]]]}
    assert ask(cells, [held], [lacking], **q, facts={"reduce": True})["status"] == "refused"
