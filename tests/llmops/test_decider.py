# SPDX-License-Identifier: Apache-2.0
"""Decider questions against a fake transport. No network, no key."""
import json
import sys
import urllib.error
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llmops import decider  # noqa: E402

PURE = """namespace X
def A1.P1.N1 : NormB Entity :=
  { src := "L000001.A1.P1"
    kind := .obligation
    act := fun w x => True }
def A2.P1 : SanctionB :=
  { src := "L000001.A2.P1", sort := "과태료" }
"""


def write(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def setup(tmp_path):
    write(tmp_path / "out" / "units.jsonl", [
        {"uid": "L000001.A1.P1", "text": "사업자는 기록을 보존하여야 한다."},
        {"uid": "L000001.A1.P1.I1", "text": "거래 기록"},
        {"uid": "L000001.A1.P11", "text": "다른 항"},
        {"uid": "L000001.A2.P1", "text": "위반한 자에게는 과태료를 부과한다."}])
    lean = tmp_path / "lean" / "laws" / "L000001" / "lean"
    lean.mkdir(parents=True)
    (lean / "pure.lean").write_text(PURE, encoding="utf-8")
    (lean / "index.json").write_text(json.dumps({"decls": [
        {"norm_id": "A1.P1.N1", "article": "L000001.A1", "pure": {"start": 2, "end": 5}},
        {"norm_id": "A2.P1", "article": "L000001.A2", "pure": {"start": 6, "end": 7}},
        {"article": "L000001.A1", "name": "vocabulary", "pure": {"start": 1, "end": 1}}]}), encoding="utf-8")
    return ["--units", str(tmp_path / "out"), "--lean-run", str(tmp_path / "lean"), "--runs", str(tmp_path / "runs")]


def reply(choice):
    def post(url, body, key):
        name = next(iter(body["questions"]))
        return {"answers": {name: {"choice": choice[name], "confidence": 0.9, "probabilities": {}}}}
    return post


def test_build(tmp_path):
    setup(tmp_path)
    reqs, missing = decider.build(decider.Units(tmp_path / "out"), tmp_path / "lean", None,
                                  ["faithful", "norm_kind"], "m")
    by_key = {r["key"]: r for r in reqs}
    assert not missing and len(reqs) == 4
    state = by_key["faithful:L000001.A1.P1:A1.P1.N1"]["body"]["state"]
    assert "거래 기록" in state and "다른 항" not in state and "kind := .obligation" in state
    assert by_key["norm_kind:L000001.A1.P1"]["expected"] == ["duty"]
    assert by_key["norm_kind:L000001.A2.P1"]["expected"] == ["penalty", "power"]


def test_sym_kinds(tmp_path):
    write(tmp_path / "answers.jsonl", [
        {"key": "L000001.A1", "ok": True, "answer": {"norms": [{"kind": "permission"}]}},
        {"key": "L000001.A1", "ok": False, "answer": {"norms": [{"kind": "prohibition"}]}},
        {"key": "L000001.A2", "ok": True, "answer": {"norms": [{"kind": "obligation", "skip": "x"}]}}])
    assert decider.sym_kinds(tmp_path) == {"L000001.A1": {"permission"}}


def test_dry_run_then_answers_and_resume(tmp_path, capsys):
    argv = setup(tmp_path)
    assert decider.main(argv + ["--dry-run"]) == 0
    rd = Path(json.loads(capsys.readouterr().out)["run"])
    assert (rd / "requests.jsonl").exists() and not (rd / "results.jsonl").exists()

    client = decider.Decider("k", rpm=0, post=reply({"faithful": "equivalent", "norm_kind": "permission"}))
    assert decider.main(argv + ["--run-dir", str(rd), "--limit", "1"], client) == 0
    assert decider.main(argv + ["--run-dir", str(rd)], client) == 0
    last = json.loads(capsys.readouterr().out.splitlines()[-1])
    assert last["skipped"] == 1 and last["ok"] == 3
    text = (rd / "report.md").read_text(encoding="utf-8")
    assert "faithful: 2/2 agree" in text and "norm_kind: 0/2 agree" in text


def http_error(code):
    def post(url, body, key):
        raise urllib.error.HTTPError(url, code, "x", {}, None)
    return post


def test_rate_limit_and_auth_stop_the_run(tmp_path):
    body = {"questions": {"norm_kind": {}}}
    for code in (401, 429):
        slept = []
        client = decider.Decider("k", rpm=0, post=http_error(code), sleep=slept.append)
        st = decider.answer_all(client, [{"key": "a", "uid": "a", "question": "norm_kind", "expected": [],
                                          "body": {**body, "model": "m"}}] * 2, tmp_path / f"r{code}.jsonl")
        assert "stopped" in st and st["ok"] == 0
        assert len(slept) == (0 if code == 401 else 2)


def test_pacing():
    now, slept = [0.0], []
    client = decider.Decider("k", rpm=20, post=reply({"norm_kind": "duty"}), sleep=slept.append,
                             clock=lambda: now[0])
    body = {"questions": {"norm_kind": {}}}
    client.ask(body)
    client.ask(body)
    assert slept == [3.0]
