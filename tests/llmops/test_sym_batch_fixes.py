# SPDX-License-Identifier: Apache-2.0
"""Money and data-safety rules of 13_sym_run's batch and sync paths. Fake clients only: no network, no key."""
import importlib.util
import json
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llm import claude, pool, runlog  # noqa: E402
from lawlean.platform import watchdog  # noqa: E402
from tests.llmops.test_perlaw import pipeline_out  # noqa: E402
from tests.llmops.test_perlaw_batch import FakeClaude  # noqa: E402

N = 6       # articles of the synthetic pipeline output


def load(name: str, file: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / file)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def sym(tmp_path, monkeypatch):
    """run(client, *flags) → 13_sym_run.main() into tmp_path/run."""
    out, rd = tmp_path / "out", tmp_path / "run"
    pipeline_out(out)
    monkeypatch.setenv("LAWLEAN_BACKENDS", "")
    FakeClaude.batches = []

    def run(client, *flags, scope=True):
        monkeypatch.setattr(pool, "make_client", lambda *a, **k: client)
        mod = load("sym_run_fix", "13_sym_run.py")
        monkeypatch.setattr(sys, "argv", ["13", "--out", str(out), "--run-dir", str(rd), "--prep-procs", "1",
                                          *(["--scope", "all"] if scope else []), *flags])
        try:
            mod.main()
        finally:                                      # a finished run leaves no watchdog behind
            assert not [t for t in threading.enumerate() if t.name == "watchdog" and t.is_alive()]
            watchdog.kick()                           # a later request record must not arm the timer again
            assert not watchdog._secs

    run.out, run.rd = out, rd
    return run


def sent() -> int:
    return sum(map(len, FakeClaude.batches))


def state(rd: Path) -> dict:
    return json.loads((rd / "batch_state.json").read_text(encoding="utf-8"))


def test_budget_caps_the_last_chunk(sym):
    sym(FakeClaude(), "--budget-usd", "0.0000001")
    assert sent() == 0


class Paid(FakeClaude):
    """A refusal that is billed."""

    def results(self, bid, raw_dir=None):
        for cid, _ in FakeClaude.batches[int(bid.split('_')[1]) - 1]:
            yield claude.parse_result({"custom_id": cid, "result": {"type": "succeeded", "message": {
                "model": self.model, "stop_reason": "refusal", "content": [],
                "usage": {"input_tokens": 1_000_000, "output_tokens": 1000}}}}, self.model)


def test_recollecting_a_round_keeps_its_cost(sym):
    sym(Paid())
    bs = state(sym.rd)
    full = bs["spent_usd"]
    assert full > 0
    bs["rounds"][-1]["collected"], bs["spent_usd"] = False, 0     # stopped after the rows, before the round was closed
    (sym.rd / "batch_state.json").write_text(json.dumps(bs), encoding="utf-8")
    sym(Paid())
    assert state(sym.rd)["spent_usd"] == pytest.approx(full)


class SlowUpload(Paid):
    def submit(self, requests):
        threading.Event().wait(0.3)         # the next chunk is checked while this one is still uploading
        return super().submit(requests)


def test_budget_counts_chunks_still_uploading(sym):
    sym(FakeClaude(), "--batch-chunk", "2")
    one_chunk = state(sym.rd)["rounds"][0]["est_usd"] / 3
    for f in ("batch_state.json", "answers.jsonl"):
        (sym.rd / f).unlink()
    FakeClaude.batches = []
    sym(SlowUpload(), "--batch-chunk", "2", "--budget-usd", str(one_chunk * 1.5))
    assert sent() == 2                      # and nothing more once the first chunk's real cost is in


class Refusing(FakeClaude):
    calls = 0

    def chat_json(self, *a, **k):
        type(self).calls += 1
        raise claude.ClaudeError("refusal: no")


class Truncating(Refusing):
    calls = 0

    def chat_json(self, *a, **k):
        type(self).calls += 1
        raise claude.ClaudeError("max_tokens: cut")


@pytest.mark.parametrize("client,tries", [(Refusing, 1), (Truncating, 3)])
def test_sync_unusable_answer_is_final_and_not_paid_again(sym, client, tries):
    client.calls = 0
    sym(client(), "--sync", "--workers", "1")
    assert client.calls == N * tries
    sym(client(), "--sync", "--workers", "1")
    assert client.calls == N * tries


class UploadFails(FakeClaude):
    """submit() raises on the calls listed in bad (1-based)."""

    def __init__(self, bad):
        self.bad, self.n = bad, 0

    def submit(self, requests):
        self.n += 1
        if self.n in self.bad:
            raise RuntimeError("upload boom")
        return super().submit(requests)


def test_failed_upload_is_sent_again(sym):
    sym(UploadFails({2}), "--batch-chunk", "2")
    assert sent() == N


def test_failed_upload_that_stays_failed_exits_with_an_error(sym):
    with pytest.raises(SystemExit) as e:
        sym(UploadFails(set(range(2, 100))), "--batch-chunk", "2")
    assert e.value.code
    assert sent() == 2
    sym(FakeClaude(), "--batch-chunk", "2")         # the next run collects nothing new and sends the rest
    assert sent() == N


def test_resume_without_the_flags_keeps_the_plan(sym):
    sym(FakeClaude())
    plan = (sym.rd / "plan.tsv").read_text(encoding="utf-8")
    sym(FakeClaude(), scope=False)                  # default scope "cited" would give an empty plan here
    assert (sym.rd / "plan.tsv").read_text(encoding="utf-8") == plan


def test_resume_with_other_plan_flags_is_refused(sym):
    sym(FakeClaude())
    with pytest.raises(SystemExit) as e:
        sym(FakeClaude(), "--kinds", "시행령")
    assert "plan" in str(e.value.code)


def test_latest_run_skips_compare_copies(tmp_path):
    for name in ("real", "real__cmp"):
        d = tmp_path / "sym_run" / name
        d.mkdir(parents=True)
        (d / "plan.tsv").write_text("article\tlaw\tgroup\n", encoding="utf-8")
        (d / "answers.jsonl").write_text("", encoding="utf-8")
    import os
    os.utime(tmp_path / "sym_run" / "real" / "answers.jsonl", (1, 1))
    assert runlog.sym_run_dir(tmp_path, "latest").name == "real"


def test_batch_stats_after_retry_failed(tmp_path):
    """--retry-failed restarts "try" at 1: the two requests of one article are told apart by bcid."""
    stats = load("batch_stats_fix", "18_batch_stats.py")
    p = tmp_path / "answers.jsonl"
    rows = [{"key": "k", "try": 1, "ok": False, "bcid": "0:r0_0"}, {"key": "k", "try": 1, "ok": True, "bcid": "1:r1_0"}]
    p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    ok = stats.tries_ok(p)
    assert (ok["0:r0_0"], ok["1:r1_0"]) == (False, True)


def test_unlisted_model_price_is_announced(capsys):
    claude.cost("claude-unknown-9", {"input_tokens": 10})
    claude.cost("claude-unknown-9", {"input_tokens": 10})
    err = capsys.readouterr().err
    assert err.count("claude-unknown-9") == 1
    claude.cost("claude-haiku-5-5", {"input_tokens": 10})
    assert capsys.readouterr().err == ""
