# SPDX-License-Identifier: Apache-2.0
"""RE5: ten sample drafts with planted issues; every planted issue must be found, the clean draft must stay silent."""
import json
from pathlib import Path

import pytest

from lawlean.reader import lint

from .conftest import GRAPH, real

DIR = Path(__file__).parent / "lint_drafts"
EXPECT = json.loads((DIR / "expected.json").read_text(encoding="utf-8"))["drafts"]
LIMITS = {"max_sentence_len": 199, "max_depth": 3, "dampi": 1, "paren_depth": 1, "quote_per_sentence": 1}


@pytest.fixture(scope="module")
def env():
    return lint.Env(GRAPH)


def make_run(ws: Path, name: str, sub: str = "", note: str = "") -> Path:
    """A PA2 run whose live articles give the limits below as their 95th percentiles; a deleted article must not count."""
    run = ws / "out" / "runs" / name
    (run / sub).mkdir(parents=True)
    (run / "manifest.json").write_text(json.dumps({"status": "succeeded", "note": note}), encoding="utf-8")
    rows = ["\t".join(["uid", "deleted", *lint.LIMIT_METRICS])]
    rows += [f"L1.A{i}\t0\t" + "\t".join(map(str, LIMITS.values())) for i in range(1, 21)]
    rows += [f"L1.A{i}\t1\t" + "\t".join("9999" for _ in LIMITS) for i in range(21, 31)]
    (run / sub / lint.METRICS_FILE).write_text("\n".join(rows) + "\n", encoding="utf-8")
    return run


@pytest.fixture(scope="module")
def lim(tmp_path_factory):
    """The limits of the pinned corpus from a small run made here, so that no run of this computer is needed."""
    return lint.load_limits(make_run(tmp_path_factory.mktemp("pa2"), "20260101-000000-survey_complexity-test"))


@pytest.mark.parametrize("name,sub", [("20260101-000000-survey_complexity-test", ""),
                                      ("20260101-000000-tool_analysis_survey_complexity-test", "tool")])
def test_limits_come_from_a_run(tmp_path, name, sub):
    run = make_run(tmp_path, name, sub)
    make_run(tmp_path, name.replace("20260101", "20260102"), sub, note="SUPERSEDED")      # newer, but not to be used
    assert lint.default_complexity_run(tmp_path) == run
    got = lint.load_limits(run)
    assert got["run"] == name and got["limits"] == LIMITS and got["percentile"] == 95 and got["articles"] == 20


def test_no_run_is_said(tmp_path):
    with pytest.raises(SystemExit, match="no usable survey_complexity run"):
        lint.default_complexity_run(tmp_path)


@real
def test_the_limits_of_a_run_of_this_computer():
    try:
        run = lint.default_complexity_run()
    except SystemExit:
        pytest.skip("no survey_complexity run in out/runs (real-data test)")
    assert lint.load_limits(run)["limits"] == LIMITS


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
