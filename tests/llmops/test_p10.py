# SPDX-License-Identifier: Apache-2.0
"""sym/p10: the vocabulary a recheck merge takes, what the recheck may not change, quoted qualifiers, places to look at,
the three row states and the sheets where one reader has both versions."""
import copy
import csv
import importlib.util
import io
import json
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

from lawlean.corpus import slots
from lawlean.export import sym as export_sym
from lawlean.lean.symir import to_lean
from lawlean.llmops import carried, second_ask
from lawlean.llmops import irbatch as IB
from lawlean.llmops import irsheet as SH

ROOT = Path(__file__).resolve().parents[2]
CASES = json.loads((Path(__file__).with_name("data") / "recheck_merge.json").read_text(encoding="utf-8"))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = load("irb_fixtures_p10", Path(__file__).with_name("test_irbatch.py"))
S = load("ir_batch_p10_test", ROOT / "scripts" / "ir_batch.py")
SHEET = load("ir_batch_sheet_p10_test", ROOT / "scripts" / "ir_batch_sheet.py")


def used_but_missing(answer: dict, offered: list) -> set[str]:
    """Names the recheck declared that the merged answer refers to without declaring."""
    have = {v["name"] for v in answer.get("vocab") or []}
    said = json.dumps([answer.get(k) for k in ("norms", "sanctions", "deemings")], ensure_ascii=False)
    said += " ".join(v.get("def") or "" for v in answer.get("vocab") or [])
    return {v["name"] for v in offered if v["name"] not in have and re.search(r"(?<![가-힣0-9])" + re.escape(v["name"]) + r"\(", said)}


@pytest.mark.parametrize("key", ["L001525.A26", "L009502.A16", "L009136.A11"])
def test_predicates_used_only_by_a_new_definition_are_taken(key):
    case = CASES[key]
    req = {"slots": [{"slot": n} for n in case["slots"]]}
    merged, changed, _ = second_ask.merge(case["first"], case["raw"], req, {f["slot"] for f in case["findings"]})
    assert changed and used_but_missing(merged, case["raw"]["vocab"]) == set()
    want = {"L001525.A26": "제20조규정", "L009502.A16": "취소후결격자", "L009136.A11": "자율수질지역범위"}[key]
    assert want in {v["name"] for v in merged["vocab"]}


def test_new_names_from_exceptions_sanctions_deemings_and_conditions():
    offered = [{"name": n, "arity": 1, "kind": "prim"} for n in ("면제", "가액", "간주대상", "요건", "속요건", "안씀")]
    offered.append({"name": "묶음", "arity": 1, "kind": "def", "def": "속요건(x)"})
    taken = [{"cond": "요건(x) ∧ 묶음(x)", "exempt": "면제(x)", "note": "안씀(x)"},
             {"id": "A1", "cap": [{"of": "가액"}], "trigger": "x"},
             {"id": "A2", "as": "간주대상", "effect": [{"unless": "면제(x)"}]}]
    assert [v["name"] for v in second_ask.new_vocab(offered, taken, set())] == ["면제", "가액", "간주대상", "요건", "속요건", "묶음"]
    assert second_ask.new_vocab(offered, [{"cond": "속요건(x)"}], {"속요건"}) == []      # a stored name is not redefined


def test_an_approval_does_not_move_from_the_act_to_the_condition_without_its_own_finding():
    case = CASES["L000942.A5"]
    req = {"slots": [{"slot": n} for n in case["slots"]], "text": "", "first": case["first"]}
    flagged = {f["slot"] for f in case["findings"]}
    types = {s: {f["type"] for f in case["findings"] if f["slot"] == s} for s in flagged}
    guarded = []
    merged, changed, _ = second_ask.merge(case["first"], case["raw"], req, flagged, types, guarded)
    assert {"slot": "N3", "needs": ["to_condition"]} in guarded and "N3" not in changed
    assert next(n for n in merged["norms"] if n["slot"] == "N3") == next(n for n in case["first"]["norms"] if n["slot"] == "N3")
    types["N3"].add("to_condition")
    assert "N3" in second_ask.merge(case["first"], case["raw"], req, flagged, types, [])[1]


def test_alternatives_are_not_dropped_without_a_finding():
    vocab = {"대상": {"name": "대상", "kind": "def", "def": "갑(x) ∨ 을(x)"}}
    old = {"kind": "obligation", "cond": "대상(x)", "act": "신고(x)"}
    assert second_ask.guard(old, dict(old, cond="갑(x)"), {"limit"}, vocab) == ["alternative"]
    assert second_ask.guard(old, dict(old, cond="갑(x)"), {"alternative"}, vocab) == []
    assert second_ask.guard(old, dict(old, cond="갑(x) ∨ 병(x)"), set(), vocab) == []       # a rename keeps the count
    assert second_ask.guard(dict(old, alt="통지(x)"), old, set(), vocab) == ["alternative"]
    assert second_ask.guard(dict(old, kind="prohibition"), dict(old, kind="constitutive"), set(), vocab) == ["to_condition"]
    assert second_ask.guard(old, dict(old, cond="(("), set(), vocab) == []                  # unreadable: nothing certain


def test_findings_of_the_new_types_are_read():
    req = {"slots": [{"slot": "N1"}], "text": "신고하여야 한다"}
    good, bad = second_ask.read_findings({"findings": [{"slot": "N1", "type": t, "quote": "신고"} for t in
                                                       ("to_condition", "alternative")]}, req)
    assert len(good) == 2 and not bad


# ── qualifiers ──────────────────────────────────────────────────────────────────────────────────────
USER = ("### 조문\n[법령] 시험법 (L1)\n[조문] L1.A1 제1조\n    L1.A1.P1 ① 상인(외국인은 제외한다. 이하 \"상인\"이라 한다)은 "
        "대통령령으로 정하는 바에 따라 다음 각 호의 서류를 2회 내야 한다.\n      L1.A1.P1.I1 1. 신청서(사본을 포함한다)\n"
        "      L1.A1.P1.I2 2. 사업계획\n[정의어] 없음\n[규범 슬롯]\n  N1 L1.A1.P1 (obligation)")
REQ = {"law": "L1", "key": "L1.A1", "user": USER, "text": "",
       "slots": [{"slot": "N1", "unit": "L1.A1.P1", "hint": "obligation", "tail": "각 호의 서류를 2회 내야 한다."}]}


def answer(**over):
    norm = dict({"slot": "N1", "kind": "obligation", "vars": ["x", "d"], "subject": "상인(x)", "cond": "⊤",
                 "act": "∃ e. 제출(e) ∧ 행위자(e,x) ∧ 대상(e,d)"}, **over)
    return {"norms": [norm], "vocab": [{"name": "상인", "arity": 1, "kind": "prim", "gloss": "외국인이 아닌 상인"}]}


def test_the_items_of_a_list_and_the_parentheses_reach_the_slot():
    got = carried.candidates(REQ)["N1"]
    assert [q["type"] for q in got] == ["exclusion", "manner", "inclusion"]
    assert got[1]["quote"] == "대통령령으로 정하는 바에 따라"


def test_a_qualifier_the_formula_lacks_is_attached_beside_it():
    ans = answer()
    assert carried.attach(ans, REQ) == 3 and carried.attach(ans, REQ) == 3           # safe to repeat
    norm = ans["norms"][0]
    assert all(q["formalised"] is False for q in norm["qualifiers"]) and norm["cond"] == "⊤"
    assert "외국인" not in json.dumps([norm[k] for k in ("subject", "cond", "act")], ensure_ascii=False)
    carried_one = answer(cond="¬외국인(x) ∧ 정하는바(x)")
    carried.attach(carried_one, REQ)
    assert [q["type"] for q in carried_one["norms"][0]["qualifiers"]] == ["inclusion"]
    shown = second_ask.user_message("조문", "지시", ans, ["N1: 원문의 수 2 이(가) 식에 보이지 않는다"])
    assert "qualifiers" not in shown and "틀린 표시일 수 있다" in shown and "- N1:" in shown


def test_places_name_numbers_and_items_the_formula_lacks():
    got = carried.places(answer(), REQ)
    assert any("수 2 " in x for x in got) and any("각 호" in x for x in got)


def test_only_p10_answers_get_qualifiers_and_the_model_cannot_set_them():
    fake = dict(answer(qualifiers=[{"type": "limit", "quote": "지어냄", "formalised": True}]))
    for version, want in (("sym/p10", 3), ("sym/p9", 1)):
        ans = copy.deepcopy(fake)
        IB.judge(T.trial, ans, dict(REQ, lex=[]), version, True)
        assert len(ans["norms"][0]["qualifiers"]) == want
        assert ans["prompt_version"] == version
    assert slots.segmentation({"prompt_version": "sym/p10", "replay": slots.REPLAY}) == {"split": True, "provisos": 2}


def test_the_export_and_the_lean_say_the_slot_is_incomplete():
    ans = answer()
    carried.attach(ans, REQ)
    norm = dict(ans["norms"][0], id="A1.N1", src="L1.A1.P1")
    skip = {"slot": "N2", "skip": "definition", "qualifiers": [{"type": "limit", "quote": "(한정한다)", "formalised": False}]}
    rec = export_sym.record({"key": "L1.A1", "ok": True, "part": {"norms": [norm]},
                             "answer": {"norms": [*ans["norms"], skip]}}, "r", [])
    assert rec["openly_incomplete"] == ["N1", "N2"] and rec["norms"][0]["qualifiers"] and rec["skipped"][0]["qualifiers"]
    plain = export_sym.record({"key": "L1.A1", "ok": True, "part": {"norms": []}}, "r", [])
    assert "openly_incomplete" not in plain
    vocab = [*ans["vocab"], {"name": "제출", "arity": 1, "kind": "prim"}]
    text, stats = to_lean({"law": "L1", "vocab": vocab, "norms": [norm], "sanctions": [], "deemings": []},
                          quantities=False)
    assert "미형식화(exclusion)" in text and stats["openly_incomplete"] == ["A1.N1"]
    body = text.split("def ")[-1]
    assert "외국인" not in body


# ── three states, one reader for both versions ──────────────────────────────────────────────────────
def test_open_rows_count_both_ways():
    row = {"verdict": "small_gap", "condition": "lost", "severity": "severe", "origin": "model", "covered": "yes"}
    assert SH.state(row) == "open" and SH.state(dict(row, covered="no")) == "faulty"
    assert not SH.faulty(SH.allow_open(row)) and SH.allow_open(dict(row, covered="no")) == dict(row, covered="no")


KEYS = [f"L000001.A{i}" for i in range(1, 7)]
LINE = "갑은(영업을 쉬는 자는 제외한다) 신고하여야 한다."


def build(keys):
    return {k: dict(T.built(k), text=LINE, packet=f"조문 {k}\n    {k} {LINE}\n[규범 슬롯]\n  N1 {k} (obligation)",
                    slots=[{"slot": "N1", "unit": k, "hint": "obligation", "tail": "신고하여야 한다."}]) for k in keys}


class Mock(T.Mock):
    def __init__(self, again):
        super().__init__({})
        self.again = again

    def download(self, bid, path):
        if "[첫 답]" not in self.batches[bid][0][1]["messages"][0]["content"]:
            return super().download(bid, path)
        lines = []
        for cid, params in self.batches[bid]:
            key = params["messages"][0]["content"].split("조문 ")[1].split()[0]
            msg = {"model": params["model"], "stop_reason": "end_turn",
                   "content": [{"type": "text", "text": json.dumps(self.again.get(key) or {"findings": []}, ensure_ascii=False)}],
                   "usage": {"input_tokens": 1000, "output_tokens": 500}}
            lines.append({"custom_id": cid, "result": {"type": "succeeded", "message": msg}})
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines), encoding="utf-8")
        return Path(path)


def new(out, name, **over):
    cfg = dict(T.CFG, canary_requests=2, part_requests=4, prompt_version="sym/p10", joint_runs=["first", "again"],
               graph="none", **over)
    (out / name).mkdir(parents=True)
    IB.init(out / name, cfg, ROOT / "prompts", [(k, "L000001", 1) for k in KEYS], [])
    return IB.Run(out / name, ROOT / "prompts")


def test_the_whole_way_with_one_reader_for_both(tmp_path, monkeypatch, capsys):
    norm = dict(T.good()["norms"][0], cond="갑(x) ∧ ¬영업쉬는자(x)")
    again = {KEYS[1]: {"findings": [{"slot": "N1", "type": "limit", "quote": "영업을 쉬는 자는 제외한다", "what": "제한"}],
                       "norms": [norm], "vocab": [{"name": "영업쉬는자", "arity": 1, "kind": "prim"}]}}
    mock = Mock(again)
    first = new(tmp_path, "first")
    assert first.drive(1, build, T.trial, 5.0, client=mock, approved=True, say=lambda m: None) == "done"
    second = new(tmp_path, "again", recheck_of="first", recheck_prompt="task_sym_recheck_v2.md")
    monkeypatch.setattr(S, "Builder", lambda *a: SimpleNamespace(sym=SimpleNamespace(trial=T.trial)))
    assert second.drive(1, S.builder_of(second), T.trial, 5.0, client=mock, approved=True, say=lambda m: None) == "done"
    assert first.progress()[KEYS[0]]["rows"][-1]["answer"]["norms"][0]["qualifiers"]
    assert "qualifiers" not in second.progress()[KEYS[1]]["rows"][-1]["answer"]["norms"][0]      # now formalised

    sheets, sealed = SH.together_sheets(first, second, KEYS, "s", shared=2)
    by = {}
    for who, k, v, n, role, c in sealed["cells"]:
        by.setdefault((k, role), set()).add(who)
    assert all(len(x) == 1 for x in by.values()) and sealed["differing"] == {KEYS[1]: ["N1"]}
    lead = next(iter(by[(KEYS[1], "lead")]))
    assert "### X" in sheets[lead]["sheet"] and "### Y" in sheets[lead]["sheet"]
    assert {(v, c) for w, k, v, n, role, c in sealed["cells"] if k == KEYS[1] and role == "lead"} in ({("F", "X"), ("R", "Y")},
                                                                                                    {("R", "X"), ("F", "Y")})

    out = tmp_path / "out"
    (out / "read").mkdir(parents=True)
    (out / "sealed").mkdir()
    sealed["recheck_dir"] = "again"
    (out / "sealed" / "sheet_map.json").write_text(json.dumps(sealed, ensure_ascii=False), encoding="utf-8")
    quals = {tuple(x.split("\t")) for x in sealed["qualified"]}
    for who, got in sheets.items():
        rows = list(csv.DictReader(io.StringIO(got["verdicts"]), delimiter="\t"))
        for r in rows:
            open_ = (r["key"], r["slot"], r["candidate"]) in quals       # the formula lacks what is quoted
            r.update(kind="right", who="right", verdict="small_gap" if open_ else "complete",
                     condition="lost" if open_ else "kept", severity="minor" if open_ else "",
                     origin="model" if open_ else "", covered="yes" if open_ else "")
        (out / "read" / f"verdicts_{who}.tsv").write_text(
            "\n".join(["\t".join(SH.OPEN_COLUMNS), *("\t".join(r[c] or "" for c in SH.OPEN_COLUMNS) for r in rows)]) + "\n",
            encoding="utf-8")
    SHEET.main(["score", "--run-dir", str(tmp_path / "first"), "--out", str(out)])
    got = json.loads((out / "score" / "reading.json").read_text(encoding="utf-8"))
    assert got["strict"]["reading"]["faulty_rows"] == 6 and got["strict"]["reading"]["open_rows"] == 6
    assert got["open_allowed"]["reading"]["faulty_rows"] == 0
    assert got["strict"]["recheck_reading"]["faulty_rows"] == 5 and got["strict"]["paired"]["fixed"] == 1
    assert got["strict"]["paired"]["harmed"] == 0 and got["open_allowed"]["paired"]["fixed"] == 0
    assert got["strict"]["decision"]["outcome"] != "for" and got["open_allowed"]["decision"]["bars"]["C_faulty_rows"]["holds"]


def test_the_guard_file_is_closed():
    entries = json.loads((ROOT / "configs" / "ir_batch_review.json").read_text(encoding="utf-8"))
    enabled = [k for k, v in entries.items() if k != "_" and v.get("enabled")]
    # only the approved development comparison over its 200 fixed articles may be open
    assert all(k.startswith(("sym/p10-dev-", "sym/p11-dev-")) and entries[k]["max_articles"] == 200 for k in enabled)
    assert "sym/p10" not in entries
