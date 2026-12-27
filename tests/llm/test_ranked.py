# SPDX-License-Identifier: Apache-2.0
"""Ranked choices: the shared form and validator, reading old single labels, the per-task fields, the review lists and the
judge verdicts (docs/contracts/ranked.md). No model is called."""
from __future__ import annotations

import csv
import importlib.util
import json
from pathlib import Path

import pytest

from lawlean.codes.judge.verdicts import read_verdicts
from lawlean.llm import choices, ranked

ROOT = Path(__file__).resolve().parents[2]


def rk(*pairs):
    return [{"label": label, "p": p} for label, p in pairs]


def schema(task):
    return json.loads((ROOT / "prompts" / "schemas" / f"{task}.json").read_text(encoding="utf-8"))


def script(name):
    spec = importlib.util.spec_from_file_location(name.replace(".", "_"), ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.parametrize("bad, say", [
    (rk(("x", 1.0)), "not in"), (rk(("a", 0.5), ("a", 0.4)), "twice"), (rk(("a", 1.2)), "not a number"),
    (rk(("a", 0.3), ("b", 0.4)), "descending"), (rk(("a", 0.7), ("b", 0.6)), "more than 1"), (rk(("a", 0.0)), "above 0"),
    ([], "1 to 3"), (rk(("a", .3), ("b", .2), ("c", .1), (None, .1)), "1 to 3"), ([{"label": "a", "p": 1, "why": "x"}], "label and p"),
])
def test_the_form(bad, say):
    assert any(say in p for p in ranked.check_ranked(bad, ["a", "b", "c", None]))


@pytest.mark.parametrize("figures", [rk(("a", 0.3), ("b", 0.4)), rk(("a", 0.7), ("b", 0.6)), rk(("a", 1.2), ("b", 0.1)),
                                     [{"label": "a"}, {"label": "b", "p": 0.2}]])
def test_wrong_figures_alone_keep_the_order_without_p(figures):
    obj = {"verdict": figures}
    assert ranked.take_first(obj, "verdict", ["a", "b"]) == []
    assert obj["verdict"] == "a" and obj["verdict_ranked"] == rk(("a", None), ("b", None)) and obj["p_invalid"]
    assert ranked.p_group(obj, "verdict") == "p_invalid" and ranked.others(obj["verdict_ranked"]) == "b"
    assert ranked.p_group({"verdict": "a"}, "verdict") == "no_p"


def test_apply_marks_the_answer_and_collects_refused_targets():
    r = {"category": rk(("scope", 1.5)), "lean_readiness": "ready"}
    assert choices.apply("classify", r, schema("classify")) == [] and r["p_invalid"]
    r = {"decisions": [{"target": rk(("L1.A1", 0.7)), "broken": False}]}
    assert choices.apply("refcheck", r, schema("refcheck"), "L1.A1") == []
    assert r["p_invalid"] and r["decisions"][0]["broken_p"] is None and r["decisions"][0]["target_ranked"][0]["p"] == 0.7
    refused: list = []
    r = {"decisions": [{"src": "L1.A2", "surface": "s", "target": rk(("L9.A1", 0.7)), "broken_p": 1}]}
    assert choices.apply("refcheck", r, schema("refcheck"), "L1.A1", None, refused)
    assert refused == [{"field": "target", "src": "L1.A2", "surface": "s", "label": "L9.A1"}]


def test_claude_sends_no_thinking_setting_without_one():
    from types import SimpleNamespace

    from lawlean.llm.claude import Claude
    shim = SimpleNamespace(model="claude-haiku-5-5", max_tokens=10, effort=None)
    assert "thinking" not in Claude.build_params(shim, "s", "u")
    assert Claude.build_params(shim, "s", "u", False)["thinking"] == {"type": "disabled"}


def test_types_count_and_null_is_an_option():
    assert ranked.check_ranked(rk((True, 0.5)), (0, 1, 2))
    assert ranked.check_ranked(rk((None, 0.6), ("a", 0.4)), ["a", None]) == []


def test_old_single_label_is_one_choice_without_p():
    assert ranked.read({"verdict": "no_conflict"}, "verdict") == rk(("no_conflict", None))
    obj = {"verdict": "no_conflict"}
    assert ranked.take_first(obj, "verdict", ["no_conflict"]) == [] and obj == {"verdict": "no_conflict"}
    assert ranked.margin(rk(("a", None))) is None and ranked.margin(rk(("a", 0.7), ("b", 0.0))) == 0.7


def test_classify_keeps_the_first_choice():
    r = {"category": rk(("scope", 0.6), ("procedure", 0.3)), "lean_readiness": "ready",
         "unit_kinds": [{"unit": "L1.A1", "kind": rk(("obligation", 0.9))}]}
    assert choices.apply("classify", r, schema("classify")) == []
    assert r["category"] == "scope" and r["unit_kinds"][0]["kind"] == "obligation"
    assert ranked.others(r["category_ranked"]) == "procedure 0.3" and "lean_readiness_ranked" not in r


def test_refcheck_targets_come_from_the_input_or_the_document():
    prompt = "[조문] L1.A2\n  - L1.A2 \"전조\" → L1.A1"
    r = {"decisions": [{"target": rk(("L1.A1", 0.7), (None, 0.2)), "broken_p": 0.9},
                       {"target": rk(("L1.A9", 0.7))}, {"target": rk(("L2.A1", 0.7))}]}
    bad = choices.apply("refcheck", r, schema("refcheck"), prompt, lambda uid: uid == "L1.A9")
    assert len(bad) == 1 and "L2.A1" in bad[0]
    assert r["decisions"][0]["target"] == "L1.A1" and r["decisions"][1]["target"] == "L1.A9"
    again = {"decisions": [{"broken_p": 2}]}
    assert choices.apply("refcheck", again, schema("refcheck")) == [] and again["p_invalid"]


def test_conflict_and_holding():
    r = {"verdict": rk(("real_conflict", 0.6), ("no_conflict", 0.4)), "resolution": rk(("specialis", 1)),
         "winner": rk(("L1.A1", 0.8), (None, 0.1))}
    assert choices.apply("conflict", r, schema("conflict"), "[a] L1.A1 [b] L2.A1") == []
    assert (r["verdict"], r["resolution"], r["winner"]) == ("real_conflict", "specialis", "L1.A1")
    h = {"holdings": [{"rule_type": rk(("necessary", 0.8)), "threshold": {"bound": rk(("le", 0.6), ("lt", 0.4))}}]}
    assert choices.apply("holding", h, schema("holding")) == []
    assert h["holdings"][0]["threshold"]["bound"] == "le" and len(h["holdings"][0]["threshold"]["bound_ranked"]) == 2


def test_finish_result_refuses_a_bad_list_and_keeps_the_raw_answer():
    batch = script("04_llm_batch")
    raw = {"verdict": rk(("maybe", 1)), "resolution": "none", "winner": None}
    with pytest.raises(choices.Invalid) as e:
        batch.finish_result("conflict", "C000001", dict(raw), None, schema("conflict"), "")
    assert e.value.raw == raw


def test_schemas_match_the_annotation_form():
    for task in ("classify", "conflict", "refcheck", "holding"):
        assert '"maxItems": 3' in (ROOT / "prompts" / "schemas" / f"{task}.json").read_text(encoding="utf-8")


def answers(path: Path, *rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps({"key": k, "ok": True, "result": r}) + "\n" for k, r in rows), encoding="utf-8")


def test_refcheck_review_list_sorts(tmp_path):
    def d(surface, got):
        return {"src": "L1.A1", "surface": surface, "target": got[0]["label"], "target_ranked": got, "broken": False}
    answers(tmp_path / "llm" / "refcheck" / "L1.jsonl",
            ("L1.A1", {"decisions": [{"src": "L1.A1", "surface": "old", "target": None, "broken": True},
                                     dict(d("wrong", rk(("L1.A2", None))), p_invalid=True),
                                     d("close", rk(("L1.A2", 0.5), ("L1.A3", 0.45))),
                                     d("sure", rk(("L1.A2", 0.9)))]}))
    order = lambda sort: [r["surface"] for r in choices.refcheck_rows(tmp_path / "llm" / "refcheck", sort)]
    assert order(None) == ["old", "wrong", "close", "sure"]
    assert order("p") == ["sure", "close", "wrong", "old"] and order("margin") == ["close", "sure", "wrong", "old"]
    with (tmp_path / "llm" / "refcheck" / "L1.jsonl").open("a", encoding="utf-8") as fh:
        fh.write(json.dumps({"key": "L1.A5", "ok": False, "rejected_targets": [{"field": "target", "label": "L9.A1"}]}) + "\n")
    path, n, extra = choices.write_refcheck_list(tmp_path / "llm" / "refcheck", "margin")
    rows = list(csv.DictReader(path.open(encoding="utf-8")))
    assert n == 4 and rows[0]["other_targets"] == "L1.A3 0.45" and rows[3]["target_p"] == ""
    assert extra == {"p_invalid": 1, "rejected_targets": 1}
    assert "L9.A1" in (tmp_path / "llm" / "refcheck" / "rejected_targets.csv").read_text(encoding="utf-8")


@pytest.mark.parametrize("ranked_answers", [False, True])
def test_conflict_report(tmp_path, ranked_answers):
    report = script("06_conflicts").report
    od = tmp_path / "conflicts"
    od.mkdir()
    cand = {"kind": "k", "a": "L1.A1", "b": "L2.A1", "a_law": "a", "b_law": "b", "why": "w",
            "rule_resolution": "needs_interpretation", "rule_winner": None}
    (od / "candidates.jsonl").write_text("".join(json.dumps(dict(cand, id=i)) + "\n" for i in ("C1", "C2")), encoding="utf-8")
    second = {"verdict": "real_conflict", "resolution": "none"}
    if ranked_answers:
        second["verdict_ranked"] = rk(("real_conflict", 0.8), ("no_conflict", 0.2))
    answers(tmp_path / "llm" / "conflict" / "_conflicts.jsonl", ("C1", {"verdict": "no_conflict"}), ("C2", second))

    class Args:
        out, sort = tmp_path, "p" if ranked_answers else None
    report(Args)
    items = json.loads((od / "conflicts.json").read_text(encoding="utf-8"))["items"]
    assert [r["llm_verdict"] for r in items] == (["real_conflict", "no_conflict"] if ranked_answers
                                                 else ["no_conflict", "real_conflict"])
    assert ("verdict_p" in items[0]) == ranked_answers
    if ranked_answers:
        assert items[0]["verdict_margin"] == 0.6 and items[1]["verdict_p"] == ""


def test_judge_v3_scores(tmp_path):
    row = {"schema": "lawlean.judge-verdict/v3", "packet_id": "J1", "review_candidate": True,
           "scores": {"modality": rk((1, 0.6), (0, 0.3)), "exception": None},
           "errors": [{"type": rk(("scope", 0.7), ("missing", 0.2)), "item": "modality", "field": "reading", "index": 0}]}
    bad = dict(row, packet_id="J2", scores={"modality": 2})
    old = {"schema": "lawlean.judge-verdict/v2", "packet_id": "J3", "scores": {"modality": 2}, "errors": []}
    (tmp_path / "j.jsonl").write_text("\n".join(map(json.dumps, (row, bad, old))), encoding="utf-8")
    rows, problems = read_verdicts([tmp_path / "j.jsonl"])
    assert [r["packet_id"] for r in rows] == ["J1", "J3"] and len(problems) == 1 and "ranked list" in problems[0]
    assert rows[0]["scores"] == {"modality": 1, "exception": None} and rows[0]["errors"][0]["type"] == "scope"
    assert len(rows[0]["scores_ranked"]["modality"]) == 2 and "scores_ranked" not in rows[1]
