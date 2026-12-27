# SPDX-License-Identifier: Apache-2.0
"""sym/p9 on invented articles: proviso slots, ranges, deeming fields, aggravation, wrong types, the fresh resend,
the full reading sheet."""
import importlib.util
import json
from pathlib import Path

import pytest

from lawlean.corpus import slots
from lawlean.lean import symir
from lawlean.llmops import irbatch as IB
from lawlean.llmops import irsheet as SH
from lawlean.llmops import prompt_trial as PT
from lawlean.llmops import ranges

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("irb_test", Path(__file__).with_name("test_irbatch.py"))
T = importlib.util.module_from_spec(spec)
spec.loader.exec_module(T)


def art(text):
    return {"kind": "article", "num": 1, "branch": 0, "text": text, "children": []}


def test_a_proviso_gets_its_slot_where_the_unit_has_none_before_it():
    a = art("영장에는 다음 각 호의 사항을 기재하여야 한다. 다만, 물건이 전기통신인 경우에는 작성기간을 기재하여야 한다.")
    a["children"] = [{"kind": "item", "num": 1, "branch": 0, "text": "죄명", "children": []},
                     {"kind": "item", "num": 2, "branch": 0,
                      "text": "그 밖의 사유. 다만, 친권자인 경우에는 사유가 있어야 한다.", "children": []}]
    old, new = (slots.article_slots("L1", a, True, level) for level in (1, 2))
    own = [s for s in new if s.get("own_proviso")]
    assert [s["unit"] for s in own] == ["L1.A1", "L1.A1.I2"] and len(new) == len(old) + 2
    assert [s["slot"] for s in new if not s.get("own_proviso")] == [s["slot"] for s in old]


def test_a_proviso_with_its_own_duty_gets_a_slot_only_in_p9():
    a = art("장관은 등록을 취소할 수 있다. 다만, 거짓으로 등록한 경우에는 등록을 취소하여야 한다.")
    old, new = (slots.article_slots("L1", a, True, level) for level in (1, 2))
    assert [s["slot"] for s in old] == ["N1"] and [s["slot"] for s in new] == ["N1", "N1b"]
    assert new[1]["own_proviso"] and new[1]["hint"] == "obligation" and "별도 의무" in slots.render(new)
    mid = art("갑은 신고하여야 한다. 다만, 을은 허가를 받아야 하며, 병에게는 적용하지 아니한다.")
    assert slots.article_slots("L1", mid, True, 2)[1]["hint"] == "obligation"
    none = art("갑은 신고하여야 한다. 다만, 을인 경우에는 그러하지 아니하다.")
    assert len(slots.article_slots("L1", none, True, 2)) == 1
    assert slots.segmentation({"prompt_version": "sym/p9", "replay": slots.REPLAY})["provisos"] == 2
    assert slots.segmentation({"prompt_version": "sym/p8", "replay": slots.REPLAY})["provisos"] == 1


class Store:
    laws = {"L1"}

    def __init__(self, cited, have):
        self.cited, self.have = cited, have

    def edges_from(self, uid):
        return [{"kind": "ref", "dst": d} for d in self.cited]

    def articles(self, law):
        return [(f"{law}.A{n}", {"text": "본문"}) for n in self.have]


def test_a_range_reaches_the_request_and_the_scope_as_all_its_articles():
    text = "「가법」 제3조부터 제6조까지의 규정을 적용할 때에는"
    [r] = ranges.find(Store(["L1.A3", "L1.A6"], ["2", "3", "4", "4_2", "5", "6", "7"]), "L2.A1", text)
    assert r["uids"] == ["L1.A3", "L1.A4", "L1.A4_2", "L1.A5", "L1.A6"] and "L1.A4_2" in ranges.block([r])
    ans = {"deemings": [{"scope": {"uids": ["L1.A3", "L1.A6"]}}]}
    assert ranges.expand(ans, [r]) == 1 and ans["deemings"][0]["scope"]["uids"] == r["uids"]
    assert ranges.expand(ans, [r]) == 0
    [lost] = ranges.find(Store(["L1.A3", "L1.A6"], ["3"]), "L2.A1", text)
    assert lost["uids"] is None and "풀지 못함" in ranges.block([lost])
    ans = {"deemings": [{"scope": {"uids": ["L1.A3", "L1.A6"]}}]}
    ranges.expand(ans, [lost])
    assert ans["deemings"][0]["scope"] == {"uids": [], "ranges": [lost["text"]]}


def test_a_deeming_quotes_its_condition_or_says_none():
    text = "갑이 통보하면 신고한 것으로 본다."
    d = {"id": "A1", "when": "갑이 통보하면", "to": "none"}
    assert PT.quote_problems({"deemings": [d]}, text) == []
    assert len(PT.quote_problems({"deemings": [{"id": "A1", "when": "을이 통보하면"}]}, text)) == 2


def test_an_aggravation_is_said_as_such_and_makes_no_cap():
    s = {"id": "A1", "aggravate": {"ratio": [1, 2], "upto": True, "of": "정한 형"}}
    assert symir.check_penalties(s) == [] and symir.cap_of_penalties(s, {}) == []
    assert "가중: 정한 형 의 1/2까지" in symir.penalty_notes(s)[0]
    assert symir.check_penalties({"id": "A1", "aggravate": {"ratio": [1, 0]}})
    assert symir.check_penalties({"id": "A1"})                      # without either, penalties are still asked for


def test_soft_asks_only_where_certain():
    ans = {"norms": [{"slot": "N1", "kind": "power", "act": "행위(e)", "effect": [{"kind": "bar"}]}]}
    assert PT.soft_problems(ans, {"named": [], "effort": []}) == []
    assert len(PT.soft_problems(ans, {"named": ["N1"], "effort": ["N1"]})) == 2
    assert PT.set_kinds(ans, ["N1"]) == 1 and ans["norms"][0]["kind"] == "constitutive"
    spans = [{"slot": "N1", "text": "파산한 자는 청구할 수 없다.", "start": 0, "end": 17, "hint": "cannot"}]
    assert PT.p9_notes(spans, {"N1": "다음 각 호의 사항을 심의하기 위하여 위원회를 둔다."}) == \
        {"named": ["N1"], "set_up": ["N1"], "effort": [], "after": {}}


def test_a_wrong_type_is_a_rejection_that_keeps_the_raw_result(tmp_path):
    assert PT.shape_problems(T.good()) == []
    for bad in ({"norms": "x"}, {"norms": [{"slot": ["N1"]}]}, {"sanctions": [{"penalties": [{"kind": {}}]}]}):
        errors, read, v = IB.judge(T.trial, dict(bad), {"slots": [], "text": "", "law": "L1", "key": "L1.A1"}, "sym/p9", False)
        assert errors and errors[0].startswith("wrong type") and not v["ok"]


def test_a_final_rejection_is_sent_once_more_as_a_first_request(tmp_path):
    run = T.new_run(tmp_path, n=2, fresh_resends=1)
    mock = T.Mock({"L000001.A1": ["bad", "bad", "good"], "L000001.A2": ["bad", "bad", "bad", "good"]})
    T.go(run, mock)
    prog = run.progress()
    assert [r["phase"] for r in prog["L000001.A1"]["rows"]] == ["first", "repair", "fresh"]
    assert prog["L000001.A1"]["rows"][-1]["status"] == "accepted"
    assert prog["L000001.A2"]["rows"][-1]["status"] == "rejected" and len(prog["L000001.A2"]["rows"]) == 3
    sent = [p["messages"][0]["content"] for _, p in mock.sent if "조문 L000001.A1" in p["messages"][0]["content"]]
    assert len(sent) == 3 and sent[2] == sent[0]
    run.write_report()
    assert "fresh_resends 2, fresh_accepted 1" in (tmp_path / "report.md").read_text(encoding="utf-8")


def test_the_full_sheet_reads_every_slot_and_shows_definitions_and_notes():
    req = {"law": "L1", "user": "", "lex": [], "slots": [{"slot": "N1", "unit": "L1.A1", "hint": "obligation"}]}
    ans = {"norms": [{"slot": "N1", "kind": "obligation", "note": "메모말"}],
           "vocab": [{"name": "결격", "arity": 1, "kind": "def", "params": ["x"], "def": "갑(x) ∨ 을(x)"}]}
    assert SH.rows_of(req, ans) == {} and SH.rows_of(req, ans, True) == {"N1": "body"}
    text = SH.block(req, ans)
    assert "갑(x) ∨ 을(x)" in text and "메모말" in text


def test_a_check_that_fails_on_an_answer_is_recorded_and_no_other_error_is_hidden(tmp_path, monkeypatch):
    run = T.new_run(tmp_path, n=1)

    def fail(*a, **k):
        raise TypeError("unhashable")

    monkeypatch.setattr(IB, "judge", fail)
    T.go(run, T.Mock())
    rows = run.progress()["L000001.A1"]["rows"]
    assert rows[0]["status"] == "rejected" and "TypeError" in rows[0]["errors"][0] and "answer" not in rows[0]
    assert next((tmp_path / "results").glob("*.jsonl")).stat().st_size

    def other(*a, **k):
        raise RuntimeError("not an answer's fault")

    monkeypatch.setattr(IB, "judge", other)
    with pytest.raises(RuntimeError):
        T.go(T.new_run(tmp_path / "second", n=1), T.Mock())


def test_an_unanswered_proviso_slot_is_asked_once_then_recorded_and_no_other_slot_is_forgiven():
    req = {"law": "L1", "key": "L1.A1", "text": "", "lex": [], "slots": [
        {"slot": "N1", "unit": "L1.A1", "hint": "obligation"},
        {"slot": "N1b", "unit": "L1.A1", "hint": "obligation", "added": True, "own_proviso": True}]}
    ans = {"norms": [dict(T.good()["norms"][0], slot="N1")], "vocab": T.good().get("vocab", [])}
    first, _, _ = IB.judge(T.trial, json.loads(json.dumps(ans)), req, "sym/p9", False)
    assert any("slot" in e for e in first)
    errors, _, v = IB.judge(T.trial, json.loads(json.dumps(ans)), req, "sym/p9", True)
    assert errors == [] and v["unanswered"] == ["N1b"]
    errors, _, _ = IB.judge(T.trial, {"norms": []}, req, "sym/p9", True)
    assert errors                                                    # the base slot is still required
    errors, _, _ = IB.judge(T.trial, json.loads(json.dumps(ans)), req, "sym/p8", True)
    assert errors


def test_an_unanswered_slot_is_a_faulty_and_severe_row_and_severity_needs_a_fault():
    sealed = {"full": True, "seed": "s", "read": ["L1.A1"], "shared": {}, "no_rows": [], "no_accepted_answer": [],
              "unanswered": [["L1.A1", "N1b"]]}
    a = {("L1.A1", "N1"): {"read": "body", "verdict": "complete"}}
    got = SH.reading_counts(sealed, a, {})
    assert (got["rows"], got["faulty_rows"], got["severe_rows"], got["unanswered_rows"]) == (2, 1, 1, 1)


def test_the_sanction_sheet_and_the_strict_count_of_shared_rows():
    row = {"sanction": "right", "condition": "kept", "read": "body"}
    a = {("L1.A1", "N1"): dict(row, verdict="small_gap", severity="minor")}
    b = {("L1.A1", "N1"): dict(row, verdict="meaning_reversed", severity="severe")}
    sealed = {"full": True, "seed": "s", "read": ["L1.A1"], "shared": {"L1.A1": "A"}, "no_rows": [], "no_accepted_answer": []}
    got = SH.reading_counts(sealed, a, b)
    assert got["faulty_rows"] == 1 and got["severe_rows"] == 1
    more = SH.add_sanction_rows(got, {("L1.A2", "N1"): {"sanction": "wrong", "condition": "lost"}})
    assert (more["sanction_rows"], more["sanction_wrong"], more["condition_lost_or_reversed"]) == (2, 1, 1)


def test_the_p9_bar_for_wrong_amounts_is_a_count_of_three():
    run = {"articles_sent": 10, "articles_of_run": 10, "spent_usd": 0.0, "failed_after_repair": 0, "first_rejected": 0}
    read = {"rows": 1000, "faulty_row_share": 0.0, "severe_rows": 0, "sanction_rows": 200, "sanction_wrong": 3,
            "reversed_rows": 0, "condition_rows": 1, "condition_lost_or_reversed": 0}
    assert SH.decide(run, read, 10, True)["outcome"] == "for"
    assert SH.decide(run, dict(read, sanction_wrong=4), 10, True)["outcome"] == "between"
    assert SH.decide(run, dict(read, sanction_wrong=5), 10, True)["outcome"] == "against"


def test_the_rest_with_a_recheck_costs_both_passes_per_article_and_does_not_gate():
    run = {"articles_sent": 1000, "articles_of_run": 1000, "spent_usd": 2.0, "failed_after_repair": 0, "first_rejected": 0}
    again = {"articles_sent": 200, "spent_usd": 0.6}           # the recheck asked a fifth of the articles
    read = {"rows": 100, "faulty_row_share": 0.0, "severe_rows": 0, "sanction_rows": 10, "sanction_wrong": 9,
            "reversed_rows": 0, "condition_rows": 1, "condition_lost_or_reversed": 0}
    got = SH.decide(run, read, 101000, True, again)
    assert got["bars"]["F_rest_usd"] == {"value": 500.0, "bar": 250, "holds": False, "against": True, "gates": False}
    assert got["bars"]["D_wrong_amount_or_kind"]["gates"] is False and got["outcome"] == "for"
