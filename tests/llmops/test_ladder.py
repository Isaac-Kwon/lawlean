# SPDX-License-Identifier: Apache-2.0
"""Ladder runner: sampling, gates and step order with a fake executor; dry run end to end. No network, no key."""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llmops import ladder  # noqa: E402
from tests.llmops.test_perlaw import pipeline_out  # noqa: E402

PLAN = [(f"L000001.A{i}", "L000001", "law") for i in range(1, 4)]


def setup(tmp_path, *argv):
    out = tmp_path / "out"
    pipeline_out(out)
    (out / "units.jsonl").write_text("".join(json.dumps(
        {"uid": f"{k}.P1", "law_uid": "L000001", "text": "사업자는 기록을 보존하여야 한다."}, ensure_ascii=False) + "\n"
        for k, _, _ in PLAN), encoding="utf-8")
    (tmp_path / "plan.tsv").write_text(ladder.recover.plan_text(PLAN), encoding="utf-8")
    a = ladder.parser().parse_args(["--out", str(out), "--data", str(tmp_path / "nodata"), "--runs",
                                    str(tmp_path / "runs"), "--plan-file", str(tmp_path / "plan.tsv"), *argv])
    return a, tmp_path / "run"


def fake(calls, term="사업자"):
    """An executor that accepts every sampled article with one term."""
    def execute(cmd):
        calls.append(cmd)
        step_dir = Path(cmd[cmd.index("--run-dir") + 1])
        step_dir.mkdir(parents=True, exist_ok=True)
        rows = Path(cmd[cmd.index("--plan-file") + 1]).read_text(encoding="utf-8").splitlines()[1:]
        with (step_dir / "answers.jsonl").open("w", encoding="utf-8") as fh:
            for row in rows:
                key, law, _ = row.split("\t")
                fh.write(json.dumps({"key": key, "law": law, "ok": True, "answer": {"norms": [
                    {"slot": "N1", "subject": f"{term}(x)"}]}}, ensure_ascii=False) + "\n")
        return 0
    return execute


def test_sample_is_even_and_deterministic():
    assert ladder.sample(list(range(10)), 5) == [0, 2, 4, 6, 8]
    assert ladder.sample([1, 2], 0) == ladder.sample([1, 2], 9) == [1, 2]


def test_batch_needs_the_flag_then_runs_once(tmp_path):
    a, rd = setup(tmp_path, "--nemotron-model", "m", "--haiku-n", "2")
    calls: list = []
    state = ladder.run_ladder(a, rd, PLAN, fake(calls))
    assert [s["status"] for s in state["steps"].values()] == ["passed", "passed", "waiting"]
    assert len(calls) == 2 and "--sync" in calls[1] and calls[1][calls[1].index("--workers") + 1] == "1"
    assert state["steps"]["haiku-sync"]["sampled"] == 2
    a.submit_batch = True
    state = ladder.run_ladder(a, rd, PLAN, fake(calls))
    assert state["steps"]["batch"]["status"] == "passed" and len(calls) == 3 and "--sync" not in calls[2]


def test_failed_gate_stops_the_ladder(tmp_path):
    a, rd = setup(tmp_path, "--nemotron-model", "m", "--submit-batch")
    calls: list = []
    state = ladder.run_ladder(a, rd, PLAN, fake(calls, term="행정안전부장관"))
    assert state["steps"]["nemotron"]["status"] == "failed" and state["steps"]["nemotron"]["grounding"] == 0
    assert len(calls) == 1 and "haiku-sync" not in state["steps"]


def test_missing_model_waits_and_skip(tmp_path):
    a, rd = setup(tmp_path)
    calls: list = []
    assert ladder.run_ladder(a, rd, PLAN, fake(calls))["steps"]["nemotron"]["status"] == "waiting" and not calls
    a.skip = ["nemotron"]
    assert ladder.run_ladder(a, rd, PLAN, fake(calls))["steps"]["haiku-sync"]["status"] == "passed"


def test_dry_run_dumps_requests(tmp_path, monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "OPENROUTER_API_KEY", "LAWLEAN_BACKENDS", "LAWLEAN_BACKEND", "LAWLEAN_MODEL"):
        monkeypatch.setenv(k, "")
    a, _ = setup(tmp_path, "--dry-run")
    ladder.main(["--out", str(a.out), "--data", str(a.data), "--runs", str(a.runs), "--plan-file", str(a.plan_file),
                 "--dry-run"])
    (rd,) = a.runs.iterdir()
    for step in ladder.STEPS:
        reqs = [json.loads(x) for x in (rd / "dry" / f"{step}.jsonl").open(encoding="utf-8")]
        assert len(reqs) == 3
    assert "params" in reqs[0] and "[후보" in reqs[0]["params"]["messages"][0]["content"][1]["text"]
    m = json.loads((rd / "manifest.json").read_text(encoding="utf-8"))
    assert m["stage"] == "ladder" and not (rd / "ladder.json").exists()


def test_redo_measures_new_answers(tmp_path):
    a, rd = setup(tmp_path, "--nemotron-model", "m", "--skip", "haiku-sync", "--skip", "batch")
    assert ladder.run_ladder(a, rd, PLAN, fake([]))["steps"]["nemotron"]["status"] == "passed"

    def resumes(cmd):               # like 13_sym_run: articles that already have an answer are not asked again
        return 0 if (Path(cmd[cmd.index("--run-dir") + 1]) / "answers.jsonl").exists() else \
            fake([], term="행정안전부장관")(cmd)

    a.redo = ["nemotron"]
    assert ladder.run_ladder(a, rd, PLAN, resumes)["steps"]["nemotron"]["status"] == "failed"
    assert (rd / "redone" / "nemotron-1" / "answers.jsonl").exists()      # the old output is kept
