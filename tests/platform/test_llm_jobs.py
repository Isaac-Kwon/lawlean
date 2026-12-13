# SPDX-License-Identifier: Apache-2.0
"""LLM stages as per-law jobs, cherry-picked reruns and merges, against a mock endpoint (no model calls)."""
import json
import threading

import pytest

from daemon_util import LAW, Daemon, make_corpus
from lawlean.platform import config, executor, partial, pins, runs
from mock_llm import MockLLM, answer

A, B = "L000001", "L000002"


@pytest.fixture
def mock(monkeypatch):
    m = MockLLM()
    monkeypatch.setenv("OLLAMA_HOST", m.url)
    monkeypatch.setenv("LAWLEAN_BACKEND", "ollama")
    monkeypatch.setenv("LAWLEAN_MODEL", "mock")
    monkeypatch.delenv("LAWLEAN_BACKENDS", raising=False)
    yield m
    m.close()


@pytest.fixture
def ws(isolated, monkeypatch, mock):
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]}
                                                             for n in sorted(names)])
    make_corpus(isolated)
    second = isolated / "data" / "legalize-kr" / "kr" / "둘째법"
    second.mkdir(parents=True)
    (second / "법률.md").write_text(LAW.replace("시험법", "둘째법").replace("000001", "000002"), encoding="utf-8")
    cfg = config.load()
    for stage in ("01_enumerate", "02_build_graph"):
        assert executor.execute(cfg, stage).status == "succeeded"
    return isolated


def llm(stage="13_sym_run", params=None, **kw) -> runs.Run:
    params = {"retries": 0, "workers": 2, **(params or {})} if stage == "13_sym_run" else dict(params or {})
    run = executor.execute(config.load(), stage, params, confirm_llm=True, **kw)
    assert run.status == "succeeded", (run.m.get("error"), (run.dir / "logs" / "stage.log").read_text("utf-8")[-2000:])
    assert runs.validate(run.m) == []
    return run


def rows(run, name="answers.jsonl") -> dict:
    return {r["key"]: r for r in partial.rows_of(run.dir / name)}


def test_one_law_at_a_time_then_merge(ws, mock):
    a = llm(laws=[A])
    assert set(rows(a)) == {f"{A}.A1", f"{A}.A2", f"{A}.A3"} and a.m["scope"] == {"laws": [A]}
    b = llm(laws=["둘째법"])                                    # a title works too
    assert set(rows(b)) == {f"{B}.A1", f"{B}.A2", f"{B}.A3"}
    assert a.m["model"]["name"] == "mock" and a.m["model"]["usage"]["requests"] == 3
    assert a.m["counts"] == {"unit": "article", "total": 3, "ok": 3, "failed": 0}
    asked = len(mock.requests)
    merged = llm(merge=[a.id, b.id])
    assert len(mock.requests) == asked                          # no new model request
    assert rows(merged) == {**rows(a), **rows(b)}
    assert merged.m["scope"] == {"laws": [A, B]}
    assert {a.id, b.id} <= set(merged.m["parent_runs"])
    assert (merged.dir / "report.md").is_file()


def test_rerun_of_selected_articles_completes_the_base_run(ws, mock):
    base = llm(laws=[A, B])
    before = rows(base)
    mock.requests.clear()
    again = llm(articles=[f"{A}.A2"], base_run=base.id, params={"retries": 1})
    assert mock.asked_articles(A) == [f"{A}.A2"] and not mock.asked_articles(B)
    after = rows(again)
    assert set(after) == set(before)
    assert {k: v for k, v in after.items() if k != f"{A}.A2"} == {k: v for k, v in before.items() if k != f"{A}.A2"}
    assert again.m["base_run"] == base.id and base.id in again.m["parent_runs"]
    assert again.m["scope"] == {"articles": [f"{A}.A2"]} and again.m["counts"]["total"] == 6

    # merge a scoped run onto the base: its article replaces the base record, the rest stays
    merged = llm(merge=[again.id], base_run=base.id)
    assert rows(merged) == after


def test_bad_scopes_create_no_run(ws, mock):
    cfg = config.load()
    base = llm(laws=[A])
    n = len(runs.Store(cfg.out, cfg.workspace).all())
    for kw, text in (({"base_run": base.id}, "needs a scope"), ({"laws": ["L999999"]}, "not in the input"),
                     ({"articles": ["A1"]}, "exactly one law")):
        with pytest.raises((executor.StageError, partial.ScopeError), match=text):
            executor.prepare(cfg, "13_sym_run", {}, **kw)
    with pytest.raises(executor.StageError, match="does not take"):
        executor.prepare(cfg, "02_build_graph", {}, base_run=base.id)
    assert len(runs.Store(cfg.out, cfg.workspace).all()) == n


def test_classify_reruns_one_article(ws, mock):
    base = llm("04_llm_batch", {"task": "classify"}, laws=[A, B])
    name = f"llm/classify/{A}.jsonl"
    assert len(rows(base, name)) == 3 and base.m["counts"]["ok"] == 6
    mock.requests.clear()
    mock.reply = lambda prompt: {"category": "definition", "lean_ready": False}
    again = llm("04_llm_batch", {"task": "classify"}, articles=[f"{A}.A3"], base_run=base.id)
    assert len(mock.requests) == 1
    after = rows(again, name)
    assert after[f"{A}.A3"]["result"]["category"] == "definition"
    assert after[f"{A}.A1"] == rows(base, name)[f"{A}.A1"]
    assert rows(again, f"llm/classify/{B}.jsonl") == rows(base, f"llm/classify/{B}.jsonl")
    assert rows(base, name)[f"{A}.A3"]["result"]["category"] != "definition"      # the base run is untouched
    mock.requests.clear()
    merged = llm("04_llm_batch", merge=[again.id], base_run=base.id)
    assert not mock.requests and rows(merged, name) == after


def valid_norms(prompt: str) -> dict:
    """13_sym_run answers with a real norm, so that 14_sym_axes has something to fill."""
    reply = answer(prompt)
    if "tgt·obj" not in prompt and "(obligation)" in prompt:
        reply = {"vocab": [{"name": "시험자", "arity": 1, "kind": "prim"}, {"name": "신고", "arity": 1, "kind": "prim"}],
                 "norms": [{"slot": "N1", "kind": "obligation", "vars": ["x"], "subject": "시험자(x)", "cond": "시험자(x)",
                            "act": "∃ e. 신고(e) ∧ 행위자(e,x)", "tgt": "사실", "tgt_class": "record",
                            "obj": "신고", "obj_class": "proceeding"}]}
    return reply


def without_axes(run) -> None:
    """Make a sym run look like one written before the prompt asked for tgt/obj (what 14 is for)."""
    found = partial.rows_of(run.dir / "answers.jsonl")
    for r in found:
        for n in r["answer"]["norms"]:
            for f in ("tgt", "tgt_class", "obj", "obj_class"):
                n.pop(f, None)
    partial.write_rows(run.dir / "answers.jsonl", found)
    run.m["outputs"] = [runs.describe(run.dir / "answers.jsonl", "answers.jsonl", "sym_answers")
                        if o["path"] == "answers.jsonl" else o for o in run.m["outputs"]]
    run.save()


def test_axes_backfill_for_one_law(ws, mock):
    mock.reply = valid_norms
    sym = llm(laws=[A, B])
    with_norm = [k for k, r in rows(sym).items() if r["ok"] and not r["answer"]["norms"][0].get("skip")]
    assert {f"{A}.A2", f"{B}.A2"} <= set(with_norm), [r["errors"] for r in rows(sym).values()]
    without_axes(sym)
    base = llm("14_sym_axes")
    assert set(rows(base, "answers_axes.jsonl")) == set(with_norm)
    mock.requests.clear()
    again = llm("14_sym_axes", laws=[A], base_run=base.id)
    assert mock.requests and all(B not in p for p in mock.requests)
    assert set(rows(again, "answers_axes.jsonl")) == set(with_norm)
    filled = rows(again, "answers_with_axes.jsonl")
    assert set(filled) == set(rows(sym))
    assert filled[f"{B}.A2"]["answer"]["norms"][0]["tgt_class"] == "record"


def test_interrupted_llm_job_continues_without_asking_again(ws, mock, monkeypatch):
    release = threading.Event()

    def slow(prompt):
        if f"{A}.A3 제3조" in prompt and not release.is_set():
            release.wait(60)
        return answer(prompt)

    mock.reply = slow
    (ws / "lawlean.toml").write_text("[daemon]\ncpu_percent = 100\nmem_percent = 100\n", encoding="utf-8")
    daemon = Daemon()
    client = daemon.start()
    try:
        job = client.post("/v1/jobs", {"stage": "13_sym_run", "params": {"retries": 0, "workers": 1},
                                       "scope": {"laws": [A]}})
        answers = config.load().out / "runs" / job["run_id"] / "work" / "sym_run" / "run" / "answers.jsonl"
        deadline = threading.Event()
        for _ in range(600):
            if any(f"{A}.A3 제3조" in p for p in mock.requests) and answers.is_file():
                break
            deadline.wait(0.1)
        for _ in range(100):                                    # the daemon measures a few times a second
            progress = client.get(f"/v1/jobs/{job['job_id']}").get("progress") or {}
            if progress.get("done"):
                break
            deadline.wait(0.1)
        assert progress["total"] == 3 and progress["unit"] == "article"
        done_before = set(rows_from(answers))
        assert done_before and f"{A}.A3" not in done_before
        daemon.stop()                                           # the job becomes interrupted
        release.set()
        mock.requests.clear()
        client = daemon.start()                                 # a resumable job is queued again
        [done] = daemon.wait_jobs([job["job_id"]])
        assert done["status"] == "succeeded", done["error"]
        assert not set(mock.asked_articles(A)) & done_before
        manifest = client.get(f"/v1/runs/{job['run_id']}")
        assert len(manifest["invocations"]) == 2 and manifest["counts"]["total"] == 3
    finally:
        release.set()
        daemon.stop()


def rows_from(path):
    return {r["key"]: r for r in partial.rows_of(path)}


def test_per_law_jobs_through_the_cli(ws, mock, capsys):
    from lawlean.cli import main as cli
    daemon = Daemon()
    client = daemon.start()
    try:
        assert cli.main(["jobs", "submit", "13_sym_run", "--law", A, "--law", B, "--split-laws"]) == 1   # needs --yes
        assert cli.main(["jobs", "submit", "13_sym_run", "--law", A, "--law", B, "--split-laws", "--yes",
                         "--set", "retries=0"]) == 0
        ids = [line.split()[0] for line in capsys.readouterr().out.splitlines() if line.startswith("j")]
        assert len(ids) == 2
        jobs = daemon.wait_jobs(ids)
        assert [j["status"] for j in jobs] == ["succeeded"] * 2, [j["error"] for j in jobs]
        assert [j["scope"] for j in jobs] == [{"laws": [A]}, {"laws": [B]}]
        current = runs.Store(config.load().out, ws).current("13_sym_run")
        assert current and json.dumps(current.m["scope"])
    finally:
        daemon.stop()


def test_compare_takes_two_sym_runs(ws, mock):
    a, b = llm(laws=[A]), llm(laws=[A])
    mock.requests.clear()
    run = executor.execute(config.load(), "16_sym_compare", input_runs=[a.id, b.id])
    assert run.status == "succeeded", (run.dir / "logs" / "stage.log").read_text("utf-8")[-2000:]
    [report] = (run.dir / "sym_run").glob("compare_*.md")
    assert a.id in report.read_text("utf-8") and b.id in report.read_text("utf-8")
    assert {a.id, b.id} <= set(run.m["parent_runs"]) and not mock.requests
