# SPDX-License-Identifier: Apache-2.0
"""Which runs a pipeline step reads: the runs of the same invocation and, for stages that run once per corpus or
task, the run of that corpus or task. Stage scripts are not run; `executor.run_prepared` writes stand-in outputs."""
import pytest

from lawlean.cli import pipeline, schema
from lawlean.platform import config, executor, pins, runs, stages

CODE = {"repo": "lawlean", "commit": "a" * 40, "dirty": False}


@pytest.fixture
def work(isolated, monkeypatch):
    """A workspace where stages 'succeed' without scripts or a corpus; `work.fail` names a stage that fails."""
    cfg = config.load()

    class W:
        fail = None
        ran: list = []

    def fake_run(cfg, run, echo=None):
        run.set_status("running")
        if run.stage == W.fail:
            run.set_status("failed", {"message": "boom"})
            return run
        succeed(cfg, run)
        store = runs.Store(cfg.out, cfg.workspace)
        now, why = store.adopt_first(run, pins.pinned())
        run.m["adoption"] = {"current": now} if now else {"current": False, "reason": why}
        run.save()
        W.ran.append(run)
        return run

    monkeypatch.setattr(executor, "run_prepared", fake_run)
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]}
                                                            for n in sorted(names)])
    monkeypatch.setattr(runs, "code_info", lambda: CODE)
    W.cfg, W.ran = cfg, []
    W.store = runs.Store(cfg.out, cfg.workspace)
    return W


def succeed(cfg, run):
    stage = stages.get(run.stage)
    corpus = run.m["params"].get("corpus")
    outputs = []
    for o in stage.outputs:
        if o.artifact.endswith(("_admrule", "_ordinance", "_precedent")) and not o.artifact.endswith(f"_{corpus}"):
            continue
        for rel in o.paths():
            path = run.dir / rel
            if rel.endswith("/"):
                path.mkdir(parents=True, exist_ok=True)
                path = path / f"{run.id}.txt"
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(run.id + rel, encoding="utf-8")
            outputs.append(runs.describe(run.dir / rel.rstrip("/"), rel, o.artifact))
    run.m["outputs"] = outputs
    run.set_status("succeeded")


def old_run(work, stage, **params):
    """A run of an earlier day, not made current."""
    run = runs.create(work.cfg.out, stage, code=CODE, corpus={"lock_sha256": "0" * 64, "pins": []}, params=params)
    run.m["created_at"] = "2026-01-01T00:00:00+00:00"
    run.set_status("running")
    succeed(work.cfg, run)
    return run


def sources(run):
    return {i["artifact"]: i["run_id"] for i in run.m["inputs"]}


def rules(work, **v):
    return pipeline.run(work.cfg, schema.find("pipeline", "rules"), v, quiet=True)


def by_step(work):
    return {(r.stage, r.m["params"].get("corpus")): r for r in work.ran}


def test_steps_read_the_runs_of_this_pipeline_per_corpus(work, capsys):
    stale = old_run(work, "01_enumerate")
    work.store.adopt(stale, pins.pinned())
    for corpus in ("admrule", "ordinance"):
        work.store.adopt(old_run(work, "01b_enumerate_ext", corpus=corpus), pins.pinned())
    assert rules(work) == 0
    assert "01b_enumerate_ext skipped: the precedent corpus precedent-kr is not pinned" in capsys.readouterr().err
    made = by_step(work)
    enum = made["01_enumerate", None].id
    adm, ordin = (made["01b_enumerate_ext", c].id for c in ("admrule", "ordinance"))
    for stage in ("02a_alias_table", "02_build_graph", "03_analyses"):
        assert sources(made[stage, None])["units"] == enum
    for corpus, own in (("admrule", adm), ("ordinance", ordin)):
        got = sources(made["02b_ext_graph", corpus])
        assert got["parsed_docs"] == own and got["docs_admrule"] == adm and got["docs_ordinance"] == ordin
    for stage in ("02a_alias_table", "03b_ext_analyses", "03c_open_texture"):
        got = sources(made[stage, None])
        assert got["units_admrule"] == adm and got["units_ordinance"] == ordin and "units_precedent" not in got
    got = sources(made["03b_ext_analyses", None])
    assert got["edges_admrule"] == made["02b_ext_graph", "admrule"].id
    assert got["edges_ordinance"] == made["02b_ext_graph", "ordinance"].id
    assert work.store.current("01_enumerate").id == enum
    assert work.store.current_for("01b_enumerate_ext", "admrule", pins.pinned()).id == adm
    assert work.store.current_for("01b_enumerate_ext", "ordinance", pins.pinned()).id == ordin


def test_a_failed_step_is_not_current_and_from_stage_reads_the_steps_before_it(work):
    assert rules(work) == 0
    before = {s: work.store.current(s).id for s in ("02_build_graph", "03_analyses")}
    work.ran.clear()
    work.fail = "02_build_graph"
    assert rules(work) == 1
    enum = by_step(work)["01_enumerate", None].id
    assert work.store.current("01_enumerate").id == enum
    assert {s: work.store.current(s).id for s in before} == before
    ext = {c: by_step(work)["01b_enumerate_ext", c].id for c in ("admrule", "ordinance")}
    work.fail = None
    work.ran.clear()
    assert rules(work, from_stage="02_build_graph") == 0
    made = by_step(work)
    assert sources(made["02_build_graph", None])["units"] == enum
    for c in ("admrule", "ordinance"):
        assert sources(made["02b_ext_graph", c])["parsed_docs"] == ext[c]


def test_single_stage_reads_the_right_corpus_without_per_corpus_pointers(work):
    """A workspace from before per-corpus pointers: one pointer, naming the admrule run."""
    work.store.adopt(old_run(work, "01_enumerate"), pins.pinned())
    adm = old_run(work, "01b_enumerate_ext", corpus="admrule")
    ordin = old_run(work, "01b_enumerate_ext", corpus="ordinance")
    runs.atomic_write(work.store.pointer("01b_enumerate_ext"), adm.id + "\n")
    got = sources(executor.execute(work.cfg, "02b_ext_graph", {"corpus": "ordinance"}))
    assert got["parsed_docs"] == ordin.id and got["docs_ordinance"] == ordin.id and got["docs_admrule"] == adm.id


def test_manual_runs_keep_the_first_run_per_corpus(work):
    work.store.adopt(old_run(work, "01_enumerate"), pins.pinned())

    def run(corpus):
        return executor.execute(work.cfg, "01b_enumerate_ext", {"corpus": corpus})

    def current(corpus):
        return work.store.current_for("01b_enumerate_ext", corpus, pins.pinned()).id

    adm, ordin, again = run("admrule"), run("ordinance"), run("ordinance")
    assert [r.m["adoption"]["current"] for r in (adm, ordin, again)] == [True, True, False]
    assert current("admrule") == adm.id and current("ordinance") == ordin.id
    work.store.adopt(again, pins.pinned())
    assert current("ordinance") == again.id and current("admrule") == adm.id


def test_lean_drafts_read_the_ir_answers(work):
    for stage in ("01_enumerate", "02_build_graph"):
        work.store.adopt(old_run(work, stage), pins.pinned())
    first = old_run(work, "04_llm_batch", task="classify")
    work.store.adopt(first, pins.pinned())
    ir = old_run(work, "04_llm_batch", task="ir")
    got = sources(executor.execute(work.cfg, "04_llm_batch", {"task": "lean"}, confirm_llm=True))
    assert got["llm_answers"] == ir.id
