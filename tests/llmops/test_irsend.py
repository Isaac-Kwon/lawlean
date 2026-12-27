# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

import pytest

from lawlean.llmops import irbatch as IB
from lawlean.llmops import irsend

ROOT = Path(__file__).resolve().parents[2]
CFG = {"model": "claude-haiku-5-5", "max_tokens": 100, "alts": False, "prompt_version": "sym/p7",
       "prompts": ["system_base.md", "task_sym_v6.md", "task_sym_effect_v4.md"], "cache_ttl": "1h",
       "prices_usd_per_mtok": {}, "answer_schema": False}
STATE = lambda root: ("c0ffee", False)
BUILT = {"key": "L000001.A1", "law": "L000001", "lexicon": "", "lex": [], "text": "x", "packet": "p",
         "slots": [{"slot": "N1", "unit": "L000001.A1", "hint": "declaration", "tail": "x"}]}
GOOD = {"vocab": [], "norms": [{"slot": "N1", "skip": "definition"}], "sanctions": [], "deemings": []}


class Trial:
    @staticmethod
    def check(ans, uid, slots, vocab, law, accepted):
        return {}, ([] if [n.get("slot") for n in ans.get("norms") or []] == ["N1"] else ["slots"])


class Client:
    def __init__(self, answers):
        self.answers, self.bodies, self.messages = list(answers), [], self

    def create(self, **body):
        self.bodies.append(body)
        stop, ans = self.answers.pop(0)
        return {"stop_reason": stop, "content": [{"type": "text", "text": json.dumps(ans)}], "usage": {"output_tokens": 5}}


def make(tmp_path):
    d = tmp_path / "run"
    IB.init(d / "build", CFG, ROOT / "prompts", [(BUILT["key"], BUILT["law"], 1)], [])
    R = IB.Run(d / "build", ROOT / "prompts")
    body = R.params(R.request(BUILT["key"], BUILT, ""))
    (d / "requests.jsonl").write_text(json.dumps({"key": BUILT["key"], "body": body}) + "\n", encoding="utf-8")
    (d / "built.jsonl").write_text(json.dumps(BUILT) + "\n", encoding="utf-8")
    (d / "README.md").write_text("x", encoding="utf-8")
    (d / "sample").mkdir()
    (d / "sample" / "articles.jsonl").write_text("{}\n", encoding="utf-8")
    irsend.freeze(d, ROOT, STATE)
    return d


def run(d, client):
    return irsend.send_run(d, client, ROOT, STATE, Trial, workers=1, say=lambda *_: None)


@pytest.mark.parametrize("stop", ["refusal", "max_tokens", "schema_enforcement_failed"])
def test_a_bad_stop_is_a_rejected_answer_with_one_repair(tmp_path, stop):
    d = make(tmp_path)
    client = Client([(stop, GOOD), (stop, GOOD)])
    assert run(d, client) == 0 and len(client.bodies) == 2
    row = json.loads((d / "answers.jsonl").read_text(encoding="utf-8"))
    assert row["status"] == "rejected" and row["first_errors"]


def test_a_p7_answer_records_its_version_and_is_not_sent_twice(tmp_path):
    d = make(tmp_path)
    client = Client([("end_turn", GOOD)])
    run(d, client)
    assert run(d, client) == 0 and len(client.bodies) == 1
    assert json.loads((d / "answers.jsonl").read_text(encoding="utf-8"))["answer"]["prompt_version"] == "sym/p7"


def test_nothing_is_sent_when_a_file_or_the_commit_differs(tmp_path):
    d = make(tmp_path)
    client = Client([])
    with pytest.raises(IB.Stop):
        irsend.send_run(d, client, ROOT, lambda root: ("0ther", False), Trial)
    (d / "built.jsonl").write_text("{}\n", encoding="utf-8")
    with pytest.raises(IB.Stop):
        run(d, client)
    assert client.bodies == []


def test_one_arm_is_sent_alone_and_its_repair_keeps_thinking_off(tmp_path):
    d = make(tmp_path)
    (d / "FROZEN.tsv").unlink()
    row = json.loads((d / "requests.jsonl").read_text(encoding="utf-8"))
    (d / "requests.jsonl").unlink()
    (d / "requests.T1.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    off = dict(row, body=dict(row["body"], thinking={"type": "disabled"}))
    (d / "requests.T0.jsonl").write_text(json.dumps(off) + "\n", encoding="utf-8")
    irsend.freeze(d, ROOT, STATE)
    with pytest.raises(IB.Stop):
        run(d, Client([]))                                   # an arm has to be named
    client = Client([("refusal", GOOD), ("end_turn", GOOD)])
    irsend.send_run(d, client, ROOT, STATE, Trial, workers=1, say=lambda *_: None, arm="T0")
    assert [b.get("thinking") for b in client.bodies] == [{"type": "disabled"}] * 2
    assert json.loads((d / "arms" / "T0" / "answers.jsonl").read_text(encoding="utf-8"))["status"] == "accepted"
    assert not (d / "arms" / "T1").exists()
