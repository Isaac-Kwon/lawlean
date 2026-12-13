# SPDX-License-Identifier: Apache-2.0
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lawlean.platform import stages
from lawlean.quality import q7rules as q


def U(uid, text, deleted=False, parent=None):
    return {"parent": parent, "law": uid.split(".")[0], "deleted": deleted, "text": text, "label": uid}


def test_citation_chain_must_descend():
    assert q.chain_faults("제30조제3항제2호에 따라") == []
    assert [c for c, _ in q.chain_faults("어업자협약이 제30항제3항 및 제31조에 따라")] == ["제30항제3항"]
    assert q.chain_faults("「전자정부법」 제36호제1항에 따른")[0][0] == "제36호제1항"
    assert q.chain_faults("제2조제5조")                      # same unit twice
    assert q.chain_faults("제3조의2제2항") == []             # branch articles are one unit
    assert q.chain_faults("법령 제93호제2조에 좌기") == []   # the number of an act, not a citation


def test_brackets():
    assert q.bracket_faults("「민법」 제1조") == []
    assert q.bracket_faults("「민법 제1조")[0].startswith("unclosed")
    assert q.bracket_faults("민법」 제1조")[0].startswith("unopened")
    assert q.bracket_faults("「「민법」」")[0].startswith("nested")
    assert q.bracket_faults("「 」")[0].startswith("empty")


def test_wording_skips_deleted_and_table_layout():
    units = {"L1.A1": U("L1.A1", "삭제", True), "L1.A2": U("L1.A2", "│ 「민법 │ 제0조 │"),
             "L1.A3": U("L1.A3", "제2호제6호가목에 따른"), "L1.A4": U("L1.A4", "제0조에 따라")}
    got = {(c, u) for c, u, *_ in q.wording_findings(units)}
    assert got == {("W1", "L1.A3"), ("W2", "L1.A4")}


def test_target_state():
    units = {"L1.A1": U("L1.A1", "x", parent="L1"), "L1.A1.P1": U("L1.A1.P1", "삭제", True, "L1.A1"),
             "L1.A2": U("L1.A2", "삭제", True, "L1"), "L1.A2.P1": U("L1.A2.P1", "x", False, "L1.A2")}
    st = lambda u: q.target_state(u, units, {"L1"})[0]       # noqa: E731
    assert st("L1.A1.P1") == "deleted" and st("L1.A2.P1") == "deleted"
    assert st("L1.A1") == "ok" and st("L1") == "ok" and st("L9") == "absent"
    assert st("L1.A1.P3") == "missing" and st("L1.A7.P1") == "absent"


def test_sanction_findings_only_flag_deleted_or_missing():
    units = {"L1.A1": U("L1.A1", "x"), "L1.A2": U("L1.A2", "삭제", True), "L1.A9": U("L1.A9", "처벌")}
    rec = lambda t: {"type": "sanction", "unit": "L1.A9", "law": "L1",   # noqa: E731
                     "breach": {"refs": [{"uid": t, "surface": "제N조"}]}}
    out, stats = q.sanction_findings([rec("L1.A1"), rec("L1.A2")], units, {"L1"})
    assert [(c, r["breach"]["refs"][0]["uid"]) for c, r, *_ in out] == [("S1", "L1.A2")]
    assert stats["breach_refs"] == 2 and stats["target_ok"] == 1


def test_deeming_rules_and_r3_split(tmp_path):
    parsed = tmp_path / "parsed"
    parsed.mkdir()
    cite = ("제3조 (다른 법령과의 관계) 이 법 시행 당시 다른 법령에서 종전의 「호적법」 또는 그 규정을 인용한 경우 "
            "이 법 중 그에 해당하는 규정이 있으면 이 법을 인용한 것으로 본다.")
    acts = "이 법 시행 전에 종전의 「사회보호법」에 의하여 판결을 받은 자는 이 법에 의하여 판결을 받은 것으로 본다."
    (parsed / "L2.json").write_text(json.dumps({"uid": "L2", "buchik": [{"promulgation": "x", "text": cite + "\n" + acts}]}),
                                    encoding="utf-8")
    rules = q.deeming_rules(parsed, {})
    assert {(r["old"], r["tier"], r["new_law"]) for r in rules} == {("호적법", "citation", "L2"), ("사회보호법", "acts", "L2")}
    laws = {"L2": {"title": "가족관계등록법"}}
    edges = [{"src": "L5.A1", "law_name": "호적법"}, {"src": "L5.A2", "law_name": "사회 보호법"},
             {"src": "L5.A3", "law_name": "행형법"}]
    got = [(e["law_name"], cls) for e, cls, *_ in q.r3_split(edges, rules, laws, {})]
    assert got == [("호적법", "renamed_deemed"), ("사회 보호법", "succession_deemed"), ("행형법", "missing")]


def test_item_ids_are_stable_and_ordered_input_independent():
    assert q.item_id("W1", ["b", "a"], "제30항제3항") == q.item_id("W1", ["a", "b"], "제30항 제3항")
    assert q.item_id("W1", ["a"], "x") != q.item_id("W3", ["a"], "x")


def test_stage_is_registered_with_a_script():
    st = {s.id: s for s in stages.STAGES}["q7_rule_checks"]
    assert (Path(__file__).resolve().parents[2] / "scripts" / st.script).is_file()
    assert [o.artifact for o in st.outputs] == ["rule_checks"] and "rule_checks" in stages.ART
