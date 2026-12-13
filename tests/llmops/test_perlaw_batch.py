# SPDX-License-Identifier: Apache-2.0
"""13_sym_run --per-law batch rounds with a mocked Message Batches client (no network, no key)."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llm import claude  # noqa: E402
from tests.llmops.test_perlaw import keys, pipeline_out  # noqa: E402


class FakeClaude:
    """Answers every request with a refusal: each article is final after its first try."""
    backend, model, host, seed, num_ctx, capacity, workers = "anthropic", "claude-haiku-5-5", "mock", 0, 0, 0, 1
    batches: list = []

    def ping(self):
        return [self.model]

    def build_params(self, system, user, think=None, ttl=None):
        return {"system": system, "user": user}

    def submit(self, requests):
        FakeClaude.batches.append(requests)
        return f"msgbatch_{len(FakeClaude.batches)}"

    def status(self, bid):
        n = len(FakeClaude.batches[int(bid.split('_')[1]) - 1])
        return {"id": bid, "status": "ended", "processing": 0, "succeeded": n, "errored": 0, "canceled": 0, "expired": 0}

    def results(self, bid, raw_dir=None):
        for cid, _ in FakeClaude.batches[int(bid.split('_')[1]) - 1]:
            yield claude.parse_result({"custom_id": cid, "result": {"type": "succeeded", "message": {
                "model": self.model, "stop_reason": "refusal", "content": [], "usage": {}}}}, self.model)


def test_definitions_round_then_the_rest(tmp_path, monkeypatch):
    out, rd = tmp_path / "out", tmp_path / "run"
    pipeline_out(out)
    from lawlean.llm import pool
    monkeypatch.setattr(pool, "make_client", lambda *a, **k: FakeClaude())
    monkeypatch.setenv("LAWLEAN_BACKENDS", "")
    spec = importlib.util.spec_from_file_location("sym_run_batch", ROOT / "scripts" / "13_sym_run.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(sys, "argv", ["13", "--out", str(out), "--run-dir", str(rd), "--scope", "all", "--per-law",
                                      "--prep-procs", "1"])
    FakeClaude.batches = []
    mod.main()
    state = json.loads((rd / "batch_state.json").read_text(encoding="utf-8"))
    per_round = [[r["items"][c]["key"] for c in r["items"]] for r in state["rounds"]]
    assert per_round == [keys((1, 3), (2, 3)), keys((1, 1), (1, 2), (2, 1), (2, 2))]
    assert [len(b) for b in FakeClaude.batches] == [1, 1, 2, 2]          # one batch per law in each round
