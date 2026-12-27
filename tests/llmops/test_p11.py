# SPDX-License-Identifier: Apache-2.0
"""sym/p11: the phrase cutter, the checks of the answer's map, open quotes, the merges of the two second requests and
the whole way with synthetic answers. Nothing here touches the network."""
import copy
import importlib.util
import json
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest

from lawlean.corpus import slots as SL
from lawlean.llmops import irbatch as IB
from lawlean.llmops import phrases as PH

ROOT = Path(__file__).resolve().parents[2]


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


T = load("irb_fixtures_p11", Path(__file__).with_name("test_irbatch.py"))
S = load("ir_batch_p11_test", ROOT / "scripts" / "ir_batch.py")
SHEET = load("ir_batch_sheet_p11_test", ROOT / "scripts" / "ir_batch_sheet.py")

TEXTS = [
    "갑(외국인은 제외한다. 이하 \"갑\"이라 한다)은 을 또는 병에게 30일 이내에 신고하여야 한다.",
    "다만, 대통령령으로 정하는 바에 따라 면제받은 경우에는 그러하지 아니하다.",
    "1천만원 이하의 벌금 또는 100분의 3 이하의 과징금을 부과할 수 있다. <개정 2020. 2. 4.>",
    "위원회와 소위원회 및 「예시 관계 법률」 제3조제1항에 따른 기관이거나 단체인 때에는 그러하다.",
    "  앞뒤 공백   ",
    "",
    "…",
    "1.",
]


@pytest.mark.parametrize("text", TEXTS)
def test_the_phrases_cover_the_text_without_gap_or_overlap(text):
    got = PH.cut_unit(text)
    assert "".join(text[a:b] for a, b, _ in got) == text
    assert all(a < b for a, b, _ in got) and [a for a, _, _ in got[1:]] == [b for _, b, _ in got[:-1]]
    assert PH.cut_unit(text) == got


def test_kinds_of_the_phrases():
    kinds = lambda t: [(t[a:b].strip(" ,"), k) for a, b, k in PH.cut_unit(t)]
    got = dict(kinds(TEXTS[0]))
    assert got["또는"] == "connective" and got["30일 이내에"] == "number"
    assert any(k == "limit" and "제외" in t for t, k in got.items())
    assert any(k == "verb" for k in got.values())
    assert dict(kinds(TEXTS[1]))["다만"] == "proviso"
    assert any(k == "delegation" for _, k in kinds(TEXTS[1]))
    assert sum(k == "number" for _, k in kinds(TEXTS[2])) == 2 and kinds(TEXTS[2])[-1][1] == "formal"


def art(text, items=()):
    return {"kind": "article", "num": 1, "branch": 0, "text": "", "children": [
        {"kind": "paragraph", "num": 1, "branch": 0, "text": text,
         "children": [{"kind": "item", "num": i, "branch": 0, "text": t, "children": []} for i, t in enumerate(items, 1)]}]}


def test_every_unit_is_covered_and_numbered_in_order():
    a = art("갑은 다음 각 호의 서류를 내야 한다.", ["신청서", "사업계획(사본을 포함한다)"])
    slots = SL.article_slots("L1", a, True, 2)
    got = PH.cut("L1", a, slots)
    units = {}
    for p in got:
        units.setdefault(p["unit"], []).append(p["text"])
    assert ["".join(v) for v in units.values()] == ["갑은 다음 각 호의 서류를 내야 한다.", "신청서", "사업계획(사본을 포함한다)"]
    ns = [p["n"] for p in got if p["n"] is not None]
    assert ns == list(range(1, len(ns) + 1)) and [p["slot"] for p in got if p["unit"].endswith("P1")][:1] == [""]
    assert got[0]["slots"] == [s["slot"] for s in slots]          # a lead speaks of every item below it
    assert {p["slot"] for p in got if p["unit"].endswith(".I2")} == {slots[-1]["slot"]}
    assert "[말 조각]" in PH.block(got) and len(PH.block(got).splitlines()) == len(ns) + 1


def test_numbers():
    assert PH.numbers("1천만원 이하") == {Fraction(10 ** 7)}
    assert PH.numbers("5천만원") == {Fraction(5 * 10 ** 7)}
    assert PH.numbers("1억5천만원") == {Fraction(15 * 10 ** 7)}
    assert PH.numbers("100분의 3") == {Fraction(3, 100)}
    assert PH.numbers("30일이내, 2배") == {Fraction(30), Fraction(2)}


LINE = "갑은 30일 이내에 신고 또는 통지를 하여야 한다."


def phrase(n, text, kind="phrase"):
    return {"n": n, "unit": "L000001.A1", "start": 0, "end": len(text), "kind": kind, "text": text, "slot": "N1",
            "slots": ["N1"]}


PHRASES = [phrase(1, "갑은 ", "holder"), phrase(2, "30일 이내에 ", "number"), phrase(3, "신고 "),
           phrase(4, "또는 ", "connective"), phrase(5, "통지를 "), phrase(6, "하여야 한다.", "verb")]
REQ = {"law": "L000001", "key": "L000001.A1", "text": LINE, "lex": [], "user": "", "phrases": PHRASES,
       "slots": [{"slot": "N1", "unit": "L000001.A1", "hint": "obligation", "tail": LINE[-30:]}]}
MAP = {"1": "N1.subject:갑", "2": "N1.cond:30일이내", "3": "N1.act:신고", "4": "N1.act:∨", "5": "N1.act:통지",
       "6": "N1.kind:obligation"}


def answer(mapping=None, **over):
    norm = dict({"slot": "N1", "kind": "obligation", "vars": ["x"], "subject": "갑(x)", "cond": "30일이내(x)",
                 "act": "∃ e. (신고(e) ∨ 통지(e)) ∧ 행위자(e,x)", "tgt": "신고", "tgt_class": "act", "obj": "갑",
                 "obj_class": "act"}, **over)
    vocab = [{"name": n, "arity": 1, "kind": "prim"} for n in ("갑", "30일이내", "신고", "통지")]
    return {"vocab": vocab, "norms": [norm], "sanctions": [], "deemings": [],
            "phrase_map": dict(MAP if mapping is None else mapping)}


def test_a_complete_map_passes():
    got = PH.check(answer(), REQ)
    assert got["problems"] == {} and set(got["state"].values()) == {"carried"} and got["flags"] == {}


@pytest.mark.parametrize("n,value,why", [
    ("3", None, "답이 없다"), ("3", "아무 데나", "꼴이"), ("3", "N9.act:신고", "슬롯"), ("3", "N1.exempt:신고", "비어"),
    ("3", "N1.act:거부", "없다"), ("3", "N1.nope:신고", "칸"), ("4", "N1.act:신고", "∧"), ("4", "N1.cond:∨", "∨"),
    ("2", "N1.act:신고", "수가"),
])
def test_what_the_code_refuses(n, value, why):
    m = {k: v for k, v in MAP.items() if k != n}
    if value is not None:
        m[n] = value
    got = PH.check(answer(m), REQ)
    assert why in got["problems"][n] and got["state"][n] == "open"


def test_not_carried_is_an_answer_and_is_never_asked_again():
    got = PH.check(answer(dict(MAP, **{"3": "-:식에 없음"})), REQ)
    assert got["problems"] == {} and got["state"]["3"] == "open" and got["reasons"]["3"] == "식에 없음"


def test_connective_word_and_shared_places_are_flagged():
    ans = answer(dict(MAP, **{"5": "N1.act:신고", "4": "N1.act:∧"}))
    got = PH.check(ans, REQ)
    assert got["flags"]["4"] == ["connective_differs"] and got["state"]["4"] == "carried" and "4" in got["problems"]
    assert got["flags"]["3"] == ["same_place"] == got["flags"]["5"] and got["state"]["5"] == "carried"
    assert "3" not in got["problems"]


def test_open_phrases_become_one_quote_beside_the_formula():
    ans = answer(dict(MAP, **{"3": "-:x", "5": "-:x", "4": "-:x", "2": "-:x"}))
    PH.attach(ans, REQ)
    PH.attach(ans, REQ)                                            # safe to repeat
    quals = ans["norms"][0]["qualifiers"]
    assert [q["quote"] for q in quals] == ["30일 이내에 신고 또는 통지를"]
    assert quals[0]["formalised"] is False and quals[0]["state"] == "open" and quals[0]["type"] == "other"
    alone = answer(dict(MAP, **{"4": "-:x"}))
    PH.attach(alone, REQ)
    assert "qualifiers" not in alone["norms"][0]                   # a connective by itself quotes nothing


def test_the_judge_takes_the_map_and_keeps_the_formula_errors_apart():
    raw = answer()
    raw["map"] = dict(raw.pop("phrase_map"), **{"3": "N1.act:거부"})
    raw["norms"][0]["qualifiers"] = [{"type": "limit", "quote": "지어냄", "formalised": True}]
    errors, _, v = IB.judge(T.trial, raw, REQ, "sym/p11", False)
    assert errors == [] and v["ok"] and "map" not in raw
    assert raw["phrase_check"]["problems"] and [q["quote"] for q in raw["norms"][0]["qualifiers"]] == ["신고"]
    assert SL.segmentation(raw) == {"split": True, "provisos": 2}


def validator(ans):
    return IB.judge(T.trial, ans, REQ, "sym/p11", True)[0]


def test_the_targeted_request_changes_only_what_was_asked():
    first = answer(dict(MAP, **{"3": "N1.act:거부"}))
    req = dict(REQ, first=first)
    msg = PH.reask_message("조문", "지시", first, req)
    assert "3 (N1)" in msg and "5 (N1)" not in msg.split("[첫 답]")[0]
    assert PH.reask_message("조문", "지시", answer(), req) is None
    raw = {"map": {"3": "N1.act:신고", "5": "-:바꿈"}, "norms": []}
    errors, kept = PH.judge(validator, raw, req, False, "reask")
    assert errors == [] and kept["moved"] == ["3"] and kept["answer"]["phrase_map"]["5"] == MAP["5"]
    assert "map 5" in kept["ignored_changes"] and kept["answer"]["phrase_check"]["problems"] == {}


def test_the_targeted_request_cannot_drop_an_alternative():
    first = answer(dict(MAP, **{"3": "N1.act:거부"}))
    new = answer()["norms"][0]
    new["act"] = "∃ e. 신고(e) ∧ 행위자(e,x)"
    errors, kept = PH.judge(validator, {"map": {"3": "N1.act:신고"}, "norms": [new]}, dict(REQ, first=first), False, "reask")
    assert errors == [] and kept["guarded"][0]["needs"] == ["alternative"] and "∨" in kept["answer"]["norms"][0]["act"]


def test_the_recheck_needs_a_verbatim_quote():
    first = answer()
    req = dict(REQ, first=first)
    norm = dict(first["norms"][0], cond="30일이내(x) ∧ 갑(x)")
    found = {"p": 2, "slot": "N1", "type": "count", "quote": "30일 이내", "what": "w"}
    for quote, taken in (("30일 이내", True), ("60일 이내", False)):
        raw = {"findings": [dict(found, quote=quote)], "norms": [norm], "map": {"2": "-:x"}}
        errors, kept = PH.judge(validator, raw, req, True, "recheck")
        assert errors == []
        assert (kept["answer"]["norms"][0]["cond"] != first["norms"][0]["cond"]) is taken
        assert (kept["answer"]["phrase_map"]["2"] == "-:x") is taken
    msg = PH.recheck_message("조문", "지시", first, req)
    assert "4 (N1) 접속: 또는 → N1.act:∨" in msg and "phrase_map" not in msg


# ── the whole way ───────────────────────────────────────────────────────────────────────────────────
KEYS = [f"L000001.A{i}" for i in range(1, 5)]


def build(keys):
    return {k: dict(T.built(k), text=LINE, packet=f"조문 {k}\n[규범 슬롯]\n{PH.block(PHRASES)}",
                    slots=[{"slot": "N1", "unit": k, "hint": "obligation", "tail": LINE[-30:]}],
                    phrases=[dict(p, unit=k) for p in PHRASES]) for k in keys}


class Mock(T.Mock):
    """First answers: the second article points to a name that is not there. The targeted request fixes it."""

    def download(self, bid, path):
        lines = []
        for cid, params in self.batches[bid]:
            user = params["messages"][0]["content"]
            key = user.split("조문 ")[1].split()[0]
            if "[다시 답할 조각]" in user:
                got = {"map": {"3": "N1.act:신고"}}
            elif "[조각과 첫 답의 자리]" in user:
                got = {"findings": []}
                if key == KEYS[2]:
                    got = {"findings": [{"p": 1, "slot": "N1", "type": "condition", "quote": "갑은", "what": "w"}],
                           "norms": [dict(answer()["norms"][0], cond="30일이내(x) ∧ 갑(x)")]}
            else:
                got = answer()
                got["map"] = dict(got.pop("phrase_map"), **({"3": "N1.act:거부"} if key == KEYS[1] else {}))
            msg = {"model": params["model"], "stop_reason": "end_turn",
                   "content": [{"type": "text", "text": json.dumps(got, ensure_ascii=False)}],
                   "usage": {"input_tokens": 1000, "output_tokens": 500}}
            lines.append({"custom_id": cid, "result": {"type": "succeeded", "message": msg}})
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        Path(path).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines), encoding="utf-8")
        return Path(path)


def new(out, name, **over):
    prompts = ["system_base.md", "task_sym_v8.md", "task_sym_effect_v4.md", "task_sym_phrases_v1.md"]
    cfg = dict(T.CFG, canary_requests=2, part_requests=4, prompt_version="sym/p11", prompts=prompts, graph="none", **over)
    (out / name).mkdir(parents=True)
    IB.init(out / name, cfg, ROOT / "prompts", [(k, "L000001", 1) for k in KEYS], [])
    return IB.Run(out / name, ROOT / "prompts")


def test_first_answer_targeted_request_and_recheck(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "Builder", lambda *a: SimpleNamespace(sym=SimpleNamespace(trial=T.trial)))
    mock = Mock()
    quiet = dict(client=mock, approved=True, say=lambda m: None)
    first = new(tmp_path, "first")
    assert first.drive(1, build, T.trial, 5.0, **quiet) == "done"
    second = new(tmp_path, "reask", recheck_of="first", recheck_prompt="task_sym_reask_v1.md", stage="reask")
    assert second.drive(1, S.builder_of(second), T.trial, 5.0, **quiet) == "done"
    assert sorted(second.state["empty"]) == [KEYS[0], KEYS[2], KEYS[3]]          # nothing to ask there
    third = new(tmp_path, "recheck", recheck_of="first", after="reask",
                recheck_prompt="task_sym_recheck_phrases_v1.md", stage="recheck")
    assert third.drive(1, S.builder_of(third), T.trial, 5.0, **quiet) == "done"
    last = {k: s["rows"][-1]["answer"] for k, s in third.progress().items()}
    assert set(last) == set(KEYS) and all(a["phrase_check"]["problems"] == {} for a in last.values())
    assert first.progress()[KEYS[1]]["rows"][-1]["answer"]["norms"][0]["qualifiers"]
    assert "qualifiers" not in last[KEYS[1]]["norms"][0]


def test_entries_of_the_comparison_are_bounded():
    entries = json.loads((ROOT / "configs" / "ir_batch_review.json").read_text(encoding="utf-8"))
    mine = {k: v for k, v in entries.items() if k.startswith(("sym/p11-dev", "sym/p10-dev"))}
    assert len(mine) == 5 and all(v["max_articles"] == 200 for v in mine.values())
    assert sum(v["max_usd"] for v in mine.values()) <= 3.0 + 1e-9
    assert not any(v.get("joint_runs") for v in mine.values())      # each cap holds on its own, so the sum does


# ── two versions read together ──────────────────────────────────────────────────────────────────────
def test_two_versions_are_read_and_counted_both_ways(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(S, "Builder", lambda *a: SimpleNamespace(sym=SimpleNamespace(trial=T.trial)))
    mock = Mock()
    quiet = dict(client=mock, approved=True, say=lambda m: None)
    for name, over in (("ctl", {}), ("ctl2", {"recheck_of": "ctl", "recheck_prompt": "task_sym_recheck_phrases_v1.md",
                                             "stage": "recheck"}),
                       ("new", {}), ("new2", {"recheck_of": "new", "recheck_prompt": "task_sym_reask_v1.md", "stage": "reask"}),
                       ("new3", {"recheck_of": "new", "after": "new2", "stage": "recheck",
                                 "recheck_prompt": "task_sym_recheck_phrases_v1.md"})):
        run = new(tmp_path, name, **over)
        assert run.drive(1, S.builder_of(run) if over else build, T.trial, 5.0, **quiet) == "done"
    (tmp_path / "list.tsv").write_text("article\n" + "\n".join(KEYS) + "\n", encoding="utf-8")
    out = tmp_path / "reading"
    args = ["sheet", "--run-dir", str(tmp_path / "ctl"), "--recheck-dir", str(tmp_path / "ctl2"), "--new-run",
            str(tmp_path / "new"), "--new-reask", str(tmp_path / "new2"), "--new-recheck", str(tmp_path / "new3"),
            "--list", str(tmp_path / "list.tsv"), "--out", str(out), "--shared", "2"]
    SHEET.main(args)
    sealed = json.loads((out / "sealed" / "sheet_map.json").read_text(encoding="utf-8"))
    assert {sealed["labels"][k]["X"] for k in sealed["labels"]} <= {"control", "new"} and len(sealed["shared"]) == 2
    assert {(a, k, w) for a, k, _, w in sealed["changed"].values()} == {          # the recheck changed one article
        (a, KEYS[2], w) for a in ("control", "new") for w in ("before", "after")}
    sheet = (out / "read" / "sheet_A.md").read_text(encoding="utf-8")
    assert "phrase_map" not in sheet and "말 조각" not in sheet and "formalised" not in sheet
    assert "Not in the formulas" in sheet

    def fill(name, columns, **values):
        path = out / "read" / name
        head, *rows = path.read_text(encoding="utf-8").splitlines()
        cols = head.split("\t")
        done = [head]
        for r in rows:
            row = dict(zip(cols, r.split("\t")), **{k: v for k, v in values.items()})
            done.append("\t".join(row.get(c, "") for c in cols))
        path.write_text("\n".join(done) + "\n", encoding="utf-8")

    for name in ("verdicts_A.tsv", "verdicts_B.tsv"):
        fill(name, None, verdict="right", amount="-", condition="-", linking="ok", covered="-")
    fill("verdicts_changed.tsv", None, verdict="right")
    SHEET.main([*args, "--audit"])
    fill("verdicts_audit.tsv", None, carried="yes")
    SHEET.main(["score", "--run-dir", str(tmp_path / "ctl"), "--out", str(out)])
    got = json.loads((out / "score" / "reading.json").read_text(encoding="utf-8"))
    assert got["strict"]["control"]["rows"] == got["strict"]["new"]["rows"] == len(KEYS)
    assert got["strict"]["new"]["faulty"] == 0 and got["decision"]["outcome"] == "not_decided"
    assert got["carry_audit"]["false"] == 0 and got["new_cost"]["usd"] > 0 and got["new_cost"]["usd_all_articles"] > 0


def test_the_decision_needs_both_ways():
    from lawlean.llmops import armsheet as AR
    way = {"faulty_difference": -0.05, "faulty_difference_ci95": [-0.08, -0.02], "severe_difference": -0.01,
           "severe_difference_ci95": [-0.03, 0.0], "control": {"amount_wrong": 1}, "new": {"amount_wrong": 1, "rows": 800}}
    got = {"strict": way, "open_allowed": way, "recheck": {"control": {"harmed": 3}, "new": {"harmed": 4}}}
    assert AR.decide(got)["outcome"] == "new_clearly_better"
    assert AR.decide(dict(got, open_allowed=dict(way, faulty_difference=0.0)))["outcome"] == "not_decided"
    assert AR.decide(dict(got, strict=dict(way, faulty_difference=0.05, faulty_difference_ci95=[0.02, 0.08])))["outcome"] \
        == "new_clearly_worse"
