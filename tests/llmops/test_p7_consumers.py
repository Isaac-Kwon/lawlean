# SPDX-License-Identifier: Apache-2.0
"""The consumers of stored answers rebuild the slots a sym/p7 answer was made with."""
import json

from lawlean.annot import irscore
from lawlean.corpus import slots
from lawlean.export import sym as export_sym
from lawlean.lean import symaccount
from lawlean.llmops import answer_schema, irbatch as IB
from lawlean.llmops.recover import Replay
from lawlean.quality import coverage

PROVISO = ("예제_자에게 3억원 이하의 과징금을 부과할 수 있다. 다만, 예제_경우에는 유예할 수 있다. "
           "다만, 매출액이 없는 경우에는 1억원 이하의 과징금을 부과할 수 있다.")
ART = {"kind": "article", "num": 1, "branch": 0, "text": PROVISO, "children": []}
BACK = {"kind": "article", "num": 2, "branch": 0, "text": "다음 각 호의 경우에는 감면받은 취득세를 추징한다.", "children": []}


def answer(art, p7=True):
    ss = slots.article_slots("L1", art, True, p7)
    ans = {"norms": [{"slot": s["slot"], "skip": "sanction"} for s in ss], "vocab": [], "sanctions": [], "deemings": []}
    return dict(ans, prompt_version="sym/p7", replay=slots.REPLAY) if p7 else ans


def test_segmentation_is_said_by_a_p7_answer_and_read_from_the_ids_before():
    assert slots.segmentation(answer(ART)) == {"split": True, "provisos": True}
    assert slots.segmentation(answer(ART, False)) == {"split": True}
    assert slots.segmentation({"norms": [{"slot": "N1"}]}) == {"split": False}
    assert IB.PROVISO_VERSIONS == slots.PROVISO_VERSIONS


def test_accounting_coverage_index_and_export_rebuild_the_proviso_slots():
    ans = answer(ART)
    assert len(ans["norms"]) == 3
    res = symaccount.account_run({"L1.A1": {"answer": ans}}, {"L1.A1": [("L1", ART)]})
    assert res["articles"] == 1 and not res["skipped"]
    assert coverage.triage("L1", ART, ans)["checks"]["slots"]["status"] == "ok"
    _, usable = irscore.index_article({"answer": ans, "part": {"norms": ans["norms"]}}, [("L1", ART)])
    assert usable
    assert [s["slot"] for s in export_sym.spans(ART, "L1", {"answer": ans})] == ["N1", "N1b", "N1c"]


def test_recovery_hint_and_recover_slots():
    class Store:
        def base(self, law):
            return law

    class Sym:
        slots_mod = slots

    r = object.__new__(Replay)
    r.store, r.sym, r.arts = Store(), Sym, {"L1": {"L1.A1": ART, "L1.A2": BACK}}
    ans = answer(ART)
    assert [s["slot"] for s in r.slots("L1.A1", [n["slot"] for n in ans["norms"]], ans)] == ["N1", "N1b", "N1c"]
    assert [s["hint"] for s in r.slots("L1.A2", ["N1"], answer(BACK))] == ["obligation"]
    assert [s["hint"] for s in r.slots("L1.A2", ["N1"], answer(BACK, False))] == ["sanction"]


def test_answer_schema_holds_an_answer_and_forces_bound_and_penalties():
    item = {"kind": "과태료", "max": 100, "unit": "원"}
    sanction = {"id": "A1", "src": "L1.A1", "sort": "과태료", "imposer": "x", "mandatory": True, "subject": "a(x)",
                "trigger": "b(x)", "penalties": [item]}
    effect = {"kind": "period", "what": "x", "span": "y", "value": {"num": "30", "unit": "일", "bound": "이내"}}
    ans = {"vocab": [], "norms": [{"slot": "N1", "skip": "sanction", "effect": [effect]}], "sanctions": [sanction],
           "deemings": []}
    schema = answer_schema.schema()
    assert answer_schema.mismatches(ans, schema) == []
    bad = json.loads(json.dumps(ans))
    del bad["norms"][0]["effect"][0]["value"]["bound"]
    bad["sanctions"][0]["penalties"] = []
    assert len(answer_schema.mismatches(bad, schema)) == 2
    assert answer_schema.optional_properties(schema) > 0

    def closed(n):
        if isinstance(n, dict):
            assert n.get("type") != "object" or n["additionalProperties"] is False
            assert n.get("minItems", 1) == 1
            list(map(closed, n.values()))
        elif isinstance(n, list):
            list(map(closed, n))
    closed(schema)


def test_items_take_the_end_date_their_lead_states():
    from lawlean.llmops import irbatch
    req = {"slots": [{"slot": "N1", "unit": "L1.A1.P1", "tail": "다음 각 호에 따라 2027년 12월 31일까지 감면한다."},
                     {"slot": "N2", "unit": "L1.A1.P1.I1", "tail": "취득세를 면제한다."},
                     {"slot": "N3", "unit": "L1.A1.P2", "tail": "추징한다."}]}
    ans = {"norms": [{"slot": "N1", "effect": [{"kind": "exclude", "until": "2027년 12월 31일까지"}]},
                     {"slot": "N2", "effect": [{"kind": "exclude"}]}, {"slot": "N3", "effect": [{"kind": "exclude"}]}]}
    assert irbatch.pass_until(ans, req) == 1
    assert ans["norms"][1]["effect"][0]["until"] == "2027년 12월 31일까지" and "until" not in ans["norms"][2]["effect"][0]
