# SPDX-License-Identifier: Apache-2.0
"""Sampling, packets and statistics of the prompt trial (lawlean/llmops/prompt_trial.py). No model, no corpus."""
import re
from pathlib import Path

from lawlean.llmops import prompt_trial as PT

ROOT = Path(__file__).resolve().parents[2]
PROMPTS = ROOT / "prompts"


def rec(rid, tier="silver", source="hs2", uid="L1.A1"):
    return {"id": rid, "tier": tier, "uid": uid, "start": 0, "end": 3, "text_sha256": "a", "lineage": {"source": source}}


def test_select_records():
    got, left = PT.select_records([rec("a"), rec("c", "consensus", "consensus"), rec("r", source="relabel")], {"a"})
    assert [r["id"] for r in got] == ["c"] and left == 0
    got, left = PT.select_records([rec("a"), rec("r", source="relabel")], {"a"})
    assert got == [] and left == 1
    got, left = PT.select_records([rec("a"), rec("b", source="hs2-second")], set())
    assert [r["id"] for r in got] == ["a", "b"]


def test_statistics():
    lo, hi = PT.wilson(8, 10)
    assert 0.48 < lo < 0.50 and 0.94 < hi < 0.95
    m = PT.mcnemar([(False, True)] * 5 + [(True, True)])
    assert (m["only_first"], m["only_second"], m["p_exact"]) == (0, 5, 0.0625)
    assert PT.correct("constitutive", "no_power", "constitutive")
    assert not PT.correct("prohibition", "no_power", "constitutive")
    assert PT.correct("skip:definition", "factual", "atom")


def test_sides_and_draw_are_seeded():
    laws = [f"L{i:06d}" for i in range(200)]
    sides = [PT.law_side("s", x, 0.2) for x in laws]
    assert sides == [PT.law_side("s", x, 0.2) for x in laws] and 20 < sides.count("DEV") < 70
    orders = {"power": ["L1.A1", "L1.A2", "L1.A3", "L2.A1"], "random": ["L2.A1", "L3.A1"]}
    got = PT.draw(orders, {"power": 3, "random": 2}, lambda k: k != "L1.A2", 2, set())
    assert got == [("L1.A1", "power"), ("L1.A3", "power"), ("L2.A1", "power"), ("L3.A1", "random")]


def test_packet_has_no_labels_and_answers_parse():
    head, tail = PT.split_template("지시\n### 어휘 목록 (이미 선언됨)\n{lexicon}\n\n### 조문\n{packet}", "조각")
    assert head.endswith("조각\n") and tail.startswith("### 어휘 목록")
    text = PT.packet_text("시스템", head, tail, [{"key": "L1.A1", "lexicon": "- 가", "packet": "원문"}], "/x/a.jsonl")
    assert "원문" in text and "/x/a.jsonl" in text and "{packet}" not in text and "{lexicon}" not in text
    got, bad = PT.read_answers('```\n{"article":"L1.A1","norms":[{"slot":"N1","kind":"power"}]}\nnot json\n')
    assert PT.outcome(got["L1.A1"], "N1") == "power" and PT.outcome(got["L1.A1"], "N2") == "missing" and bad == ["not json"]


def test_effect_cues():
    assert PT.effect_cues("30일 이내에 신고하여야 한다") == ["time"]
    assert "deemed" in PT.effect_cues("동의한 것으로 본다")
    assert PT.effect_cues("위원장은 위원 중에서 호선한다") == []


def test_prompt_files():
    """v2 is a full template and no file of it holds the names the pipeline forbids or the label vocabulary."""
    v2 = (PROMPTS / "task_sym_v2.md").read_text(encoding="utf-8")
    assert v2.count("{lexicon}") == 1 and v2.count("{packet}") == 1 and "### 어휘 목록" in v2
    frag = (PROMPTS / "task_sym_effect.md").read_text(encoding="utf-8")
    assert "{lexicon}" not in frag and "{packet}" not in frag
    for t in (v2, frag):
        assert not re.search(r"절 라벨|라벨 표|시험|평가", t)
