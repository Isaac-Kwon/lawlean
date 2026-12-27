# SPDX-License-Identifier: Apache-2.0
"""The batch rerun with a mock client: nothing here touches the network or reads a key."""
import importlib.util
import json
from pathlib import Path

import pytest

from lawlean.llmops import irbatch as IB

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location("sym_trial_irb", ROOT / "scripts" / "sym_trial.py")
trial = importlib.util.module_from_spec(spec)
spec.loader.exec_module(trial)

CFG = json.loads((ROOT / "configs" / "ir_batch.json").read_text(encoding="utf-8"))


def built(key):
    law = key.split(".")[0]
    return {"law": law, "slots": [{"slot": "N1", "unit": key}], "packet": "조문 " + key, "lexicon": "", "lex": [],
            "text": "신고하여야 한다."}


def build(keys):
    return {k: (None if k.endswith(".A9") else built(k)) for k in keys}


def good():
    return {"vocab": [{"name": "갑", "arity": 1, "kind": "prim"}, {"name": "신고", "arity": 1, "kind": "prim"}],
            "norms": [{"slot": "N1", "kind": "obligation", "vars": ["x"], "subject": "갑(x)", "cond": "갑(x)",
                       "act": "∃ e. 신고(e) ∧ 행위자(e,x)", "tgt": "신고", "tgt_class": "act", "obj": "갑",
                       "obj_class": "act"}], "sanctions": [], "deemings": []}


class Mock:
    """Answers each submitted request by a rule: key -> list of behaviours, one per time it is sent."""

    def __init__(self, plan=None, fail_submit=False):
        self.batches, self.sent, self.plan, self.fail_submit = {}, [], plan or {}, fail_submit

    def submit(self, requests):
        if self.fail_submit:
            raise ConnectionError("lost")
        bid = f"msgbatch_{len(self.batches) + 1}"
        self.batches[bid] = requests
        self.sent += requests
        return bid

    def status(self, bid):
        return {"status": "ended"}

    def download(self, bid, path):
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = []
        for cid, params in self.batches[bid]:
            key = params["messages"][0]["content"].split("조문 ")[1].split()[0]
            todo = self.plan.get(key) or []
            what = todo.pop(0) if todo else "good"
            if what == "errored":
                lines.append({"custom_id": cid, "result": {"type": "errored"}})
                continue
            text = {"good": json.dumps(good(), ensure_ascii=False), "bad": "{\"norms\": []}"}.get(what, "")
            msg = {"model": params["model"], "stop_reason": what if what in ("refusal", "max_tokens") else "end_turn",
                   "content": [{"type": "thinking", "thinking": ""}, {"type": "text", "text": text}],
                   "usage": {"input_tokens": 1000, "cache_read_input_tokens": 6000, "output_tokens": 500,
                             "output_tokens_details": {"thinking_tokens": 200}}}
            lines.append({"custom_id": cid, "result": {"type": "succeeded", "message": msg}})
        path.write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines), encoding="utf-8")
        return path


def new_run(tmp_path, n=4, **over):
    rows = [(f"L000001.A{i}", "L000001", 1 if i <= n else 2) for i in range(1, n + 3)]
    IB.init(tmp_path, dict(CFG, canary_requests=2, part_requests=3, **over), ROOT / "prompts", rows, [])
    return IB.Run(tmp_path, ROOT / "prompts")


def go(run, client, **kw):
    kw = {"max_usd": 100.0, "approved": True, "say": lambda m: None, **kw}
    return run.drive(kw.pop("tranche", 1), build, trial, kw.pop("max_usd"), client=client, **kw)


def test_no_submit_without_flag(tmp_path):
    run = new_run(tmp_path)
    m = Mock()
    assert go(run, None, approved=False, max_usd=None) == "built"
    assert not m.sent and not run.state["parts"]
    assert (tmp_path / "requests" / "part-0001.jsonl.gz").is_file()


def test_rounds_repair_refusal_and_request_fields(tmp_path):
    run = new_run(tmp_path)
    m = Mock({"L000001.A1": ["bad"], "L000001.A2": ["refusal"], "L000001.A3": ["errored"], "L000001.A4": ["max_tokens"]})
    assert go(run, m, max_usd=None) == "done"
    last = {k: s["rows"][-1]["status"] for k, s in run.progress().items()}
    assert last == {"L000001.A1": "accepted", "L000001.A2": "refused", "L000001.A3": "accepted", "L000001.A4": "accepted"}
    keys = [p["messages"][0]["content"].split("조문 ")[1].split()[0] for _, p in m.sent]
    assert keys.count("L000001.A1") == 2 and keys.count("L000001.A2") == 1 and keys.count("L000001.A4") == 2
    p = m.sent[0][1]
    assert p["model"] == "claude-haiku-5-5" and p["max_tokens"] == 128000
    assert "thinking" not in p and "output_config" not in p
    assert [x["messages"] for c, x in m.sent if "조문 L000001.A4" in x["messages"][0]["content"]][0] == \
           [x["messages"] for c, x in m.sent if "조문 L000001.A4" in x["messages"][0]["content"]][1]
    q = run.quality()["tranche1"]
    assert q["truncated"] == 1 and q["refused"] == 1 and q["format_errors"] == 1
    assert p["system"][0]["cache_control"] == {"type": "ephemeral", "ttl": "1h"}
    assert "temperature" not in p
    assert all(len(cid) <= 64 for cid, _ in m.sent)
    s = run.summary()
    assert sum(v["thinking"] for v in s["phases"].values()) > 0 and s["spent_usd"] > 0
    # done: a second run sends nothing
    n = len(m.sent)
    assert go(IB.Run(tmp_path, ROOT / "prompts"), m) == "done" and len(m.sent) == n


def test_cap_stops_before_a_part(tmp_path):
    run = new_run(tmp_path)
    m = Mock()
    with pytest.raises(IB.Stop) as e:
        go(run, m, max_usd=1e-4)
    assert e.value.code == IB.EXIT_CAP and not m.sent
    # a cap that allows the first part but not the second
    first = run.estimate([run.request(k, built(k), "") for k in ("L000001.A1", "L000001.A2")], CFG["max_tokens"])
    run.cfg["margin"] = 1e6
    with pytest.raises(IB.Stop):
        go(run, m, max_usd=first * 1.01)
    assert len(m.batches) == 1 and run.spent() <= first


def test_resume_collects_without_resending(tmp_path):
    run = new_run(tmp_path)
    m = Mock()
    made = run.next_part(1, build)
    run.submit(m, *made)
    again = IB.Run(tmp_path, ROOT / "prompts")
    assert go(again, m) == "done"
    keys = [cid for cid, _ in m.sent]
    assert len(keys) == len(set(keys)) == 4


def test_interrupted_submission_is_not_resent(tmp_path):
    run = new_run(tmp_path)
    with pytest.raises(ConnectionError):
        go(run, Mock(fail_submit=True))
    again = IB.Run(tmp_path, ROOT / "prompts")
    m = Mock()
    with pytest.raises(IB.Stop) as e:
        go(again, m)
    assert e.value.code == IB.EXIT_UNRESOLVED and not m.sent
    again.resolve("part-0001", None)
    assert go(again, m) == "done"


def test_second_tranche_needs_the_first_and_compare(tmp_path):
    run = new_run(tmp_path)
    m = Mock()
    with pytest.raises(IB.Stop, match="tranche 1"):
        go(run, m, tranche=2)
    go(run, m)
    assert go(run, m, tranche=2) == "done"
    stored = {f"L000001.A{i}": {"norms": [{"slot": "N1", "kind": "permission"}]} for i in range(1, 7)}
    report, sample = IB.compare(run, stored, n=100)
    assert report["changed_slots"] == 6 and report["by_old_class"]["permission"]["new"] == {"obligation": 6}
    assert len(sample) == 6
    assert (tmp_path / "report.md").is_file()


def test_prompt_change_is_refused(tmp_path):
    new_run(tmp_path)
    cfg = json.loads((tmp_path / "config.json").read_text(encoding="utf-8"))
    cfg["system_sha256"] = "0"
    (tmp_path / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
    with pytest.raises(IB.Stop, match="prompts differ"):
        IB.Run(tmp_path, ROOT / "prompts")
