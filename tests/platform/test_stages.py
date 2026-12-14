# SPDX-License-Identifier: Apache-2.0
import dataclasses
import json

import pytest
from jsonschema import Draft202012Validator

from lawlean.cli import main as cli
from lawlean.platform import config, executor, pins, runs, stages

LAW = """---
제목: 시험법
법령MST: 1
법령ID: '000001'
법령구분: 법률
소관부처:
- 시험부
공포일자: 2020-01-01
공포번호: '1'
시행일자: 2020-01-01
상태: 시행
---

# 시험법

##### 제1조 (정의)

이 법에서 "시험자"란 시험을 하는 사람을 말한다.

##### 제2조 (의무)

시험자는 제1조에 따라 신고하여야 한다.
"""


@pytest.fixture
def corpus(isolated, monkeypatch):
    d = isolated / "data" / "legalize-kr" / "kr" / "시험법"
    d.mkdir(parents=True)
    (d / "법률.md").write_text(LAW, encoding="utf-8")
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]} for n in sorted(names)])
    return isolated


def test_registry_entries_follow_the_stage_contract():
    schema = json.loads((config.repo_root() / "schemas" / "stage.v1.json").read_text(encoding="utf-8"))
    ids = [s.id for s in stages.STAGES]
    assert len(ids) == len(set(ids))
    for s in stages.STAGES:
        Draft202012Validator(schema).validate(s.spec())
        assert s.module or (config.repo_root() / "scripts" / s.script).is_file(), s.script
        for i in s.inputs:
            assert i.from_stage in stages.BY_ID, (s.id, i)
            assert i.artifact in stages.ART, (s.id, i)


def test_unset_param_drops_its_flag(tmp_path, isolated):
    st = stages.get("03_analyses")
    argv = executor.expand_command(config.load(), st, {}, tmp_path)
    assert "--today" not in argv
    argv = executor.expand_command(config.load(), stages.get("15_sym_merge"), {"all_tries": True}, tmp_path)
    assert argv[-1] == "--all-tries"


def test_chain_links_manifests(corpus):
    cfg = config.load()
    a = executor.execute(cfg, "01_enumerate", laws=["L000001"])
    b = executor.execute(cfg, "02_build_graph")
    c = executor.execute(cfg, "03_analyses")
    assert [r.status for r in (a, b, c)] == ["succeeded"] * 3, [r.m.get("error") for r in (a, b, c)]
    assert a.m["scope"] == {"laws": ["L000001"]}
    assert b.m["parent_runs"] == [a.id]
    assert c.m["parent_runs"] == sorted([a.id, b.id])
    assert c.m["params"]["today"] == pins.pinned_at()
    store = runs.Store(cfg.out, cfg.workspace)
    assert store.current("02_build_graph").id == b.id
    assert not (c.dir / "work").exists() and (c.dir / "analysis" / "summary.md").is_file()
    assert any(x.startswith("lawlean/scripts/") for x in c.m["command"])
    a2 = executor.execute(cfg, "01_enumerate", laws=["L000001"])
    assert store.current("01_enumerate").id == a.id          # later runs are not adopted by themselves
    lines = cli.diff_runs(a, a2)
    assert lines == [] or all("output" in x for x in lines)


def test_errors_before_a_run_is_created(corpus):
    cfg = config.load()
    with pytest.raises(executor.StageError, match="missing_input"):
        executor.execute(cfg, "02_build_graph")
    with pytest.raises(executor.StageError, match="law not found"):
        executor.execute(cfg, "01_enumerate", laws=["L999999"])
    with pytest.raises(executor.StageError, match="--yes"):
        executor.execute(cfg, "13_sym_run")
    with pytest.raises(executor.StageError, match="bad params"):
        executor.execute(cfg, "01_enumerate", {"nope": 1})
    assert runs.Store(cfg.out, cfg.workspace).all() == []


def test_pin_mismatch_creates_no_run(isolated):
    cfg = config.load()
    (isolated / "data" / "legalize-kr").mkdir(parents=True)
    with pytest.raises(pins.PinError):
        executor.execute(cfg, "01_enumerate")
    assert runs.Store(cfg.out, cfg.workspace).all() == []


def test_failing_script_marks_the_run_failed(corpus, monkeypatch):
    cfg = config.load()
    broken = dataclasses.replace(stages.get("01_enumerate"), script="no_such_script.py")
    monkeypatch.setitem(stages.BY_ID, "01_enumerate", broken)
    r = executor.execute(cfg, "01_enumerate")
    assert r.status == "failed" and r.m["error"]["message"]
    assert runs.Store(cfg.out, cfg.workspace).current("01_enumerate") is None


def _state(cfg):
    return runs.Store(cfg.out, cfg.workspace)


def test_scoped_run_adoption_is_recorded_and_printed(corpus, capsys):
    cfg = config.load()
    a = executor.execute(cfg, "01_enumerate", laws=["L000001"])
    assert a.m["scope"] and a.m["adoption"] == {"current": True}
    assert cli.adoption_line(a) == f"run {a.id} is now current for 01_enumerate"
    b = executor.execute(cfg, "01_enumerate", laws=["L000001"])
    assert b.m["adoption"]["current"] is False and "scoped run" in b.m["adoption"]["reason"]
    line = cli.adoption_line(b)
    assert "was not made current" in line and f"runs adopt {b.id}" in line
    assert runs.read(b.dir / "manifest.json").m["adoption"] == b.m["adoption"]
    assert cli.report_run(b) == 0
    cap = capsys.readouterr()
    assert cap.out.strip() == b.id and "runs adopt" in cap.err
    assert cli.report_run(b, True) == 0
    j = json.loads(capsys.readouterr().out)
    assert j["current"] is False and j["adoption_reason"] and j["run_id"] == b.id


def test_dangling_pointer_does_not_block_adoption(corpus):
    import shutil
    cfg = config.load()
    a = executor.execute(cfg, "01_enumerate")                       # full enumerate
    b = executor.execute(cfg, "02_build_graph")                     # full graph
    st = _state(cfg)
    assert st.current("01_enumerate").id == a.id and st.current("02_build_graph").id == b.id
    for r in (a, b):
        shutil.rmtree(r.dir)
    assert st.dangling("01_enumerate")
    a2 = executor.execute(cfg, "01_enumerate")
    assert a2.m["adoption"] == {"current": True} and st.current("01_enumerate").id == a2.id
    b2 = executor.execute(cfg, "02_build_graph")
    assert b2.m["adoption"] == {"current": True} and st.current("02_build_graph").id == b2.id
    c = executor.execute(cfg, "02_build_graph")                     # a healthy pointer is kept
    assert c.m["adoption"]["current"] is False and st.current("02_build_graph").id == b2.id


def test_missing_pointer_target_error_names_cause_and_fix(corpus):
    import shutil
    cfg = config.load()
    a = executor.execute(cfg, "01_enumerate")
    shutil.rmtree(a.dir)
    with pytest.raises(runs.RunError, match="does not exist.*runs ls.*runs adopt") as e:
        _state(cfg).current("01_enumerate")
    assert a.id in str(e.value)
    with pytest.raises(runs.RunError, match="runs adopt"):          # a later stage reads the same pointer
        executor.execute(cfg, "02_build_graph")
