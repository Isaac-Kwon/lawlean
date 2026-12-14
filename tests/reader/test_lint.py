# SPDX-License-Identifier: Apache-2.0
"""RE5: ten sample drafts with planted issues; every planted issue must be found, the clean draft must stay silent."""
import json
from pathlib import Path

import pytest

from lawlean.reader import lint

from .conftest import GRAPH, real

DIR = Path(__file__).parent / "lint_drafts"
EXPECT = json.loads((DIR / "expected.json").read_text(encoding="utf-8"))["drafts"]


@pytest.fixture(scope="module")
def env():
    return lint.Env(GRAPH)


@pytest.fixture(scope="module")
def lim():
    try:
        run = lint.default_complexity_run()
    except SystemExit:
        pytest.skip("no survey_complexity run in out/runs (real-data test)")
    return lint.load_limits(run)


@real
def test_limits_come_from_a_run(lim):
    assert "survey_complexity" in lim["run"] and lim["limits"]["max_sentence_len"] == 199 and lim["percentile"] == 95


def test_ten_drafts_with_expectations():
    assert len(EXPECT) == 10 and all((DIR / f"{k}.txt").exists() for k in EXPECT)


@real
@pytest.mark.parametrize("name", sorted(EXPECT))
def test_planted_issues_are_found(env, lim, name):
    found = lint.lint_text((DIR / f"{name}.txt").read_text(encoding="utf-8"), env, lim)
    got = {(f["check"], f["rule"], f["label"]) for f in found}
    for check, rule, label in EXPECT[name]:
        assert (check, rule, label) in got, (name, check, rule, label, sorted(got))
    assert all(f["status"] == "review candidate" for f in found)
    if not EXPECT[name]:
        assert not found


@real
def test_practice_rules_are_labelled_unverified(env, lim):
    found = lint.lint_text((DIR / "01_style_practice.txt").read_text(encoding="utf-8"), env, lim)
    s = [f for f in found if f["rule"] in {"S01", "S03", "S04", "S05", "S06", "S07"}]
    assert len(s) == 6 and all(f["basis_label"] == "practice (unverified)" for f in s)
    assert "[practice (unverified)]" in lint.report_md("x", s)
    reason = [f for f in lint.lint_text("제1조(목적) 이 법은 신고 및/또는 보고를 정한다.\n", env, lim) if f["rule"] == "S08"]
    assert reason and reason[0]["basis_label"] == "reason"


def test_layout_accepts_plain_pasted_text():
    out = lint.to_corpus_layout("제1조(목적) 이 법은 정한다.\n① 가는 다음과 같다.\n1. 나\n가. 다\n")
    assert out.splitlines()[0] == "##### 제1조 (목적)" and out.splitlines()[3].startswith("  1\\.") and out.splitlines()[4].startswith("    가\\.")
