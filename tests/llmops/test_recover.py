# SPDX-License-Identifier: Apache-2.0
"""Batch recovery against a mocked API and a tiny synthetic pipeline output. No network, no key."""
import importlib.util
import json
import os
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from lawlean.llm.claude import Claude  # noqa: E402
from lawlean.llmops import recover, runs  # noqa: E402
from lawlean.platform import interrupt  # noqa: E402

spec = importlib.util.spec_from_file_location("batch_recover", ROOT / "scripts" / "batch_recover.py")
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


def batch(i, status="ended", archived=None, created="2026-12-10T00:00:00Z"):
    return {"id": f"msgbatch_{i}", "created_at": created, "processing_status": status, "ended_at": None,
            "request_counts": {"succeeded": 2}, "archived_at": archived}


class FakeClient:
    def __init__(self, batches):
        self.messages = self
        self.batches = self
        self._b = batches

    def list(self, limit=20):
        return iter([type("B", (), {"to_dict": lambda s, mode=None, b=b: b})() for b in self._b])


def test_list_since_and_expiry():
    c = FakeClient([batch(1), batch(2, created="2026-11-01T00:00:00Z")])
    rows = recover.list_batches(c, "2026-12-01")
    assert [r["id"] for r in rows] == ["msgbatch_1"]
    assert rows[0]["results_expire_at"].startswith("2027-01-08")


def test_fetch_all_second_run_downloads_nothing(tmp_path, monkeypatch):
    fake = FakeClient([batch(1), batch(2), batch(3, "in_progress"), batch(4, archived="2026-12-11T00:00:00Z")])
    got = []

    def download(bid, path, tick=None):
        got.append(bid)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}\n", encoding="utf-8")

    monkeypatch.setattr(cli, "api", lambda: type("C", (), {"client": fake, "download": staticmethod(download)})())
    cli.main(["fetch-all", "--runs", str(tmp_path)])
    assert sorted(got) == ["msgbatch_1", "msgbatch_2"]
    cli.main(["fetch-all", "--runs", str(tmp_path)])
    assert len(got) == 2
    (rd,) = tmp_path.iterdir()
    assert "-batch-recover-" in rd.name
    m = json.loads((rd / "manifest.json").read_text(encoding="utf-8"))
    assert m["stage"] == "batch-recover" and len(m["outputs"]) == 3
    assert m["params"]["stats"]["downloaded"] == 0 and len(m["history"]) == 1


def writes(bid, path, tick):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("{}\n", encoding="utf-8")
    tick()


def test_fetch_all_runs_in_parallel(tmp_path):
    meet = threading.Barrier(3, timeout=20)        # only passes if three downloads are in flight at once

    def download(bid, path, tick):
        meet.wait()
        writes(bid, path, tick)

    stats = recover.fetch_all(FakeClient([batch(i) for i in range(3)]), download, tmp_path, workers=3, retries=0)
    assert stats["downloaded"] == 3 and stats["failed"] == 0


def test_fetch_all_failure_retry_and_resume(tmp_path, monkeypatch):
    fake = FakeClient([batch(1), batch(2), batch(3)])
    calls, broken = [], {"msgbatch_2"}

    def download(bid, path, tick):
        calls.append(bid)
        if bid in broken:
            raise OSError("boom")
        writes(bid, path, tick)

    monkeypatch.setattr(cli, "api", lambda: type("C", (), {"client": fake, "download": staticmethod(download)})())
    orig = recover.fetch_all
    monkeypatch.setattr(recover, "fetch_all", lambda *a, **k: orig(*a, **k, backoff=0))
    with pytest.raises(SystemExit) as e:
        cli.main(["fetch-all", "--runs", str(tmp_path), "--workers", "2"])
    assert e.value.code == 1 and calls.count("msgbatch_2") == 4
    (rd,) = tmp_path.iterdir()
    assert sorted(p.name for p in (rd / "batches").iterdir()) == ["msgbatch_1.jsonl", "msgbatch_3.jsonl"]
    assert json.loads((rd / "manifest.json").read_text(encoding="utf-8"))["status"] == "failed"
    calls.clear()
    broken.clear()
    cli.main(["fetch-all", "--runs", str(tmp_path)])
    assert calls == ["msgbatch_2"]
    assert json.loads((rd / "manifest.json").read_text(encoding="utf-8"))["status"] == "ok"


def test_fetch_all_stop_starts_nothing_new(tmp_path):
    intr = interrupt.Interrupt()

    def download(bid, path, tick):
        intr.stop.set()
        writes(bid, path, tick)

    stats = recover.fetch_all(FakeClient([batch(i) for i in range(4)]), download, tmp_path, workers=1, intr=intr)
    assert stats["downloaded"] + stats["cancelled"] == 4 and stats["cancelled"] >= 3


def test_download_leaves_no_partial_file(tmp_path):
    def results(bid):
        yield type("R", (), {"to_dict": lambda s: {"custom_id": "a"}})()
        raise ConnectionError("cut")

    c = Claude.__new__(Claude)
    c.client = type("C", (), {})()
    c.client.messages = type("M", (), {})()
    c.client.messages.batches = type("B", (), {"results": staticmethod(results)})()
    with pytest.raises(ConnectionError):
        c.download("msgbatch_1", tmp_path / "x.jsonl")
    assert list(tmp_path.iterdir()) == []


# ---------------------------------------------------------------- mapping
LAWS = ["L000001", "L000002"]


def pipeline_out(out: Path) -> None:
    (out / "parsed").mkdir(parents=True)
    with (out / "laws.jsonl").open("w", encoding="utf-8") as fh:
        for u in LAWS:
            fh.write(json.dumps({"uid": u, "law_id": u[1:], "title": u, "kind": "법률"}, ensure_ascii=False) + "\n")
    for u in LAWS:
        arts = [{"kind": "article", "num": n, "branch": 0, "label": f"제{n}조", "title": "", "children": [],
                 "text": "사업자는 기록을 보존하여야 한다."} for n in (1, 2, 3)]
        (out / "parsed" / f"{u}.json").write_text(json.dumps({"articles": arts}, ensure_ascii=False), encoding="utf-8")
    for f in ("edges.jsonl", "terms.jsonl", "term_uses.jsonl"):
        (out / f).write_text("", encoding="utf-8")
    (out / "law_edges.csv").write_text("source,target,type\n", encoding="utf-8")
    (out / "law_nodes.csv").write_text("id,parent\n" + "".join(f"{u},\n" for u in LAWS), encoding="utf-8")


def answer(key, good=True, src=True):
    name = "기록보존_" + key.replace(".", "_")
    norm = {"slot": "N1", "kind": "obligation", "vars": ["x"], "subject": "사업자(x)", "cond": "⊤",
            "act": f"∃ e. {name}(e) ∧ 행위자(e,x)", "tgt": "기록", "tgt_class": "record", "obj": "기록",
            "obj_class": "record"}
    vocab = [{"name": "사업자", "arity": 1, "kind": "prim"}, {"name": name, "arity": 1, "kind": "prim"}]
    if src:
        for v in vocab:
            v["src"] = key
    return {"vocab": vocab, "norms": [norm] if good else [], "sanctions": [], "deemings": []}


def line(cid, ans):
    if ans is None:
        return {"custom_id": cid, "result": {"type": "errored", "error": {"error": {"type": "overloaded_error"}}}}
    return {"custom_id": cid, "result": {"type": "succeeded", "message": {
        "model": "claude-haiku-5-5", "stop_reason": "end_turn", "usage": {"input_tokens": 100, "output_tokens": 50},
        "content": [{"type": "text", "text": json.dumps(ans, ensure_ascii=False)}]}}}


def write_batch(d: Path, bid: str, lines: list) -> None:
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{bid}.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in lines), encoding="utf-8")


def setup(tmp_path):
    out, rd = tmp_path / "out", tmp_path / "run"
    pipeline_out(out)
    cfg = recover.Config("t", kinds="법률")
    sym = recover.sym_run_module()
    plan = [k for k, _, _ in recover.make_plan(sym, sym.Store(out), out, cfg)]
    assert len(plan) == 6
    return out, rd, cfg, plan


def test_evidence():
    a = {"vocab": [{"src": "L000001.A2.P1"}], "sanctions": [{"id": "A2.P1", "src": "L000001.A2"}]}
    assert recover.check_evidence("L000001.A2", a) == "confirmed"
    assert recover.check_evidence("L000001.A3", a) == "conflict"
    assert recover.check_evidence("L000001.A3", {"deemings": [{"id": "A3.P1"}]}) == "confirmed"
    assert recover.check_evidence("L000001.A3", {"norms": []}) == "none"


def test_recover_recheck_stats(tmp_path):
    out, rd, cfg, plan = setup(tmp_path)
    # round 0: index 2 fails validation (no norm), index 3 has no ids, index 5 errored
    r0 = [line(f"r0_{i}", None if i == 5 else answer(k, good=i != 2, src=i != 3)) for i, k in enumerate(plan)]
    write_batch(rd / "batches", "msgbatch_a", r0)
    # round 1 = the failed ones in plan order (index 2 and 5); the first one does not name its article
    write_batch(rd / "batches", "msgbatch_b", [line("r1_0", answer(plan[2], src=False)), line("r1_1", answer(plan[5]))])
    write_batch(rd / "batches", "msgbatch_z", [line("other-task-1", {})])

    od = recover.recover(rd / "batches", rd, out, [cfg])["t"]
    rep = (rd / "recover_report.md").read_text(encoding="utf-8")
    assert "mapping rate: **8/8 (100.0%)**" in rep
    assert "than the index): **0**" in rep
    st = json.loads((od / "batch_state.json").read_text(encoding="utf-8"))
    assert [st["rounds"][1]["items"][c]["key"] for c in ("r1_0", "r1_1")] == [plan[2], plan[5]]

    env = {**os.environ, "PYTHONUTF8": "1", "LAWLEAN_BACKENDS": "", "LAWLEAN_BACKEND": ""}
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "13_sym_run.py"), "--out", str(out), "--run-dir", str(od),
                        "--recheck", *cfg.flags()], env=env, capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    rows = [json.loads(x) for x in (od / "answers.jsonl").open(encoding="utf-8")]
    assert {x["key"] for x in rows if x["ok"]} == set(plan)
    rep = json.loads((od / "report.json").read_text(encoding="utf-8"))     # the batch response's model, not the default client's
    assert rep["model"] == "claude-haiku-5-5"
    assert "`claude-haiku-5-5`" in (od / "report.md").read_text(encoding="utf-8")

    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "18_batch_stats.py"), "--out", str(out),
                        "--run-dir", str(od)], env=env, capture_output=True, text=True, encoding="utf-8", timeout=300)
    assert r.returncode == 0, r.stderr[-3000:]
    stats = json.loads((od / "batch_stats.json").read_text(encoding="utf-8"))
    assert (od / "batch_stats.md").exists()
    assert stats["accepted"]["n"] == 6 and stats["wasted"]["n"] == 1     # the errored request has no usage


def test_conflicting_ids_are_reported(tmp_path):
    out, rd, cfg, plan = setup(tmp_path)
    lines = [line(f"r0_{i}", answer(k)) for i, k in enumerate(plan)]
    lines[1] = line("r0_1", answer(plan[4]))
    write_batch(rd / "batches", "msgbatch_a", lines)
    recover.recover(rd / "batches", rd, out, [cfg])
    assert "than the index): **1**" in (rd / "recover_report.md").read_text(encoding="utf-8")
    assert plan[4] in (rd / "mismatches.tsv").read_text(encoding="utf-8")


def test_run_dirs(tmp_path):
    a = runs.new_run_dir(tmp_path, "batch-recover")
    assert runs.latest_run_dir(tmp_path, "batch-recover") == a
    assert runs.latest_run_dir(tmp_path, "other") is None


def test_align_shifted_plan_and_cited_ids():
    """The rebuilt plan has an article the submitted list did not (every later index shifts), one answer names
    only a cited article (with other slots) and one names nothing: the position decides."""
    cand = [f"L000001.A{n}" for n in range(1, 8)]
    sent = [k for k in cand if k != "L000001.A2"]           # index 1.. is plan position 2..
    named = [sent[0], sent[1], sent[2], "L000001.A1", None, sent[5]]
    items = [recover.Item("b", f"r0_{i}", 0, i, answer(k, src=True) if k else answer(sent[i], src=False), {}, "")
             for i, k in enumerate(named)]
    recover.align(items, cand, "t", lambda k: ["N1"] if k != "L000001.A1" else ["P1", "P2"])
    assert [i.key for i in items] == sent
    assert items[3].mismatch.startswith("index says L000001.A5")
    assert [len(g) for g in recover.submitted_lists([items[:2], items[2:], items[:1]])] == [6, 1]


def test_align_slots_overrule_the_position():
    """Two neighbours are swapped in the rebuilt plan: the answer's slots say which article it is."""
    cand = [f"L000001.A{n}" for n in range(1, 5)]
    sent = [cand[0], cand[2], cand[1], cand[3]]
    slots = {cand[1]: ["P1", "P2"]}
    items = []
    for i, k in enumerate(sent):
        a = answer(k)
        a["norms"] = [dict(a["norms"][0], slot=s) for s in slots.get(k, ["N1"])]
        items.append(recover.Item("b", f"r0_{i}", 0, i, a, {}, ""))
    recover.align(items, cand, "t", lambda k: slots.get(k, ["N1"]))
    assert [i.key for i in items] == sent


def test_map_recheck_passes_judge_workers(tmp_path, monkeypatch):
    out, rd, cfg, plan = setup(tmp_path)
    write_batch(rd / "batches", "msgbatch_a", [line(f"r0_{i}", answer(k)) for i, k in enumerate(plan)])
    (tmp_path / "cfg.json").write_text(json.dumps([cfg.__dict__], ensure_ascii=False), encoding="utf-8")
    calls, real = [], subprocess.run

    def run(cmd, *args, **kw):
        if "--recheck" not in cmd:                  # git calls for the manifest
            return real(cmd, *args, **kw)
        calls.append(cmd)
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(cli, "check_pins", lambda data: None)
    monkeypatch.setattr(cli.subprocess, "run", run)
    cli.main(["map", "--run-dir", str(rd), "--out", str(out), "--config", str(tmp_path / "cfg.json"),
              "--recheck", "--judge-workers", "10"])
    (cmd,) = calls
    assert cmd[cmd.index("--judge-workers") + 1] == "10"
    m = json.loads((rd / "manifest.json").read_text(encoding="utf-8"))
    assert m["model"] == "claude-haiku-5-5"


def test_rounds_beyond_the_default_retries(tmp_path):
    """A run with more retry rounds than 13's default: the replay must keep predicting retry lists (the retry
    without an article id in round 3 can only be placed that way)."""
    out, rd, cfg, plan = setup(tmp_path)
    write_batch(rd / "batches", "msgbatch_0",
                [line(f"r0_{i}", answer(k, good=i not in (2, 4))) for i, k in enumerate(plan)])
    for rnd in (1, 2):
        write_batch(rd / "batches", f"msgbatch_{rnd}", [line(f"r{rnd}_0", answer(plan[2], good=False)),
                                                        line(f"r{rnd}_1", answer(plan[4], good=False))])
    write_batch(rd / "batches", "msgbatch_3",
                [line("r3_0", answer(plan[2], src=False)), line("r3_1", answer(plan[4]))])
    od = recover.recover(rd / "batches", rd, out, [cfg])["t"]
    assert "mapping rate: **12/12 (100.0%)**" in (rd / "recover_report.md").read_text(encoding="utf-8")
    st = json.loads((od / "batch_state.json").read_text(encoding="utf-8"))
    assert [st["rounds"][3]["items"][c]["key"] for c in ("r3_0", "r3_1")] == [plan[2], plan[4]]


def test_recorded_models(tmp_path):
    from lawlean.llmops import recheck
    p = tmp_path / "answers.jsonl"
    assert recheck.recorded_models(p) == []
    p.write_text("".join(json.dumps(x) + "\n" for x in (
        {"key": "a", "model": "claude-haiku-5-5"}, {"key": "b", "model": None}, {"key": "c"},
        {"key": "d", "model": "claude-haiku-5-5"})), encoding="utf-8")
    assert recheck.recorded_models(p) == ["claude-haiku-5-5"]


def test_recorded_models_skips_a_truncated_line(tmp_path):
    from lawlean.llmops import recheck
    p = tmp_path / "answers.jsonl"
    p.write_text(json.dumps({"key": "a", "model": "m1"}) + "\n" + '{"key": "b", "model": "m2', encoding="utf-8")
    assert recheck.recorded_models(p) == ["m1"]
