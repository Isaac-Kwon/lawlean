# SPDX-License-Identifier: Apache-2.0
"""``lawlean-cli validate``: a run of a fake remote host pulled and checked here, and the checks on hand-made pulled runs."""
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from lawlean.platform import config, pins, runs, validate
from test_remote import run_cli, world  # noqa: F401  (the fixture)


def checks_of(doc):
    return {c["id"]: c for c in doc["checks"]}


def submit(world, capsys, *argv):  # noqa: F811
    code, out, err = run_cli(capsys, "flow", "plan", *argv, "--submit", "--json", "--host", "gpu1")
    assert code == 0, err
    jobs = [world.wait_job(s["job"]["job_id"]) for s in json.loads(out)["steps"]]
    assert all(j["status"] == "succeeded" for j in jobs), [j.get("error") for j in jobs]
    return [j["run_id"] for j in jobs]


def test_a_remote_run_is_validated_end_to_end(world, capsys):  # noqa: F811
    world.start_remote()
    enum_run, graph_run = submit(world, capsys, "graph.build")
    code, out, err = run_cli(capsys, "validate", graph_run, "--host", "gpu1", "--json")
    doc = json.loads(out)
    c = checks_of(doc)
    assert set(c) == set(validate.CHECKS) and doc["profile"] == "big-gpu"
    for name in ("pull", "manifest", "outputs", "parse", "corpus_pins"):
        assert c[name]["status"] == "ok", (name, c[name], err)
    for name in ("export", "verify_refs", "recheck", "lean_regenerate", "lean_build", "schema"):
        assert c[name]["status"] == "not_run" and c[name]["note"], (name, c[name])
    assert code == (1 if doc["summary"]["differs"] else 0)

    mine = runs.Store(world.local / "out", world.local).get(doc["validation_run"])
    assert mine.stage == "validate" and mine.status == "succeeded"
    assert mine.m["parent_runs"] == [graph_run] and mine.m["params"] == {"run": graph_run, "profile": "big-gpu", "lean_build": False}
    assert mine.m["inputs"][0]["file"] == "manifest.json" and not (mine.dir / "work").exists()
    assert {o["path"] for o in mine.m["outputs"]} == {"report.json", "report.md"}
    assert not (world.local / "out" / "current").exists()          # nothing pulled or checked became current
    text = (mine.dir / "manifest.json").read_text(encoding="utf-8") + (mine.dir / "report.md").read_text(encoding="utf-8")
    assert str(world.remote_ws.name) not in text and "invented-dest" not in text

    # a file changed here after the pull is a difference, with or without the host
    pulled = world.local / "out" / "runs" / graph_run
    (pulled / "edges.jsonl").write_text("{broken\n", encoding="utf-8")
    code, out, err = run_cli(capsys, "validate", graph_run, "--plain")
    assert code == 1, err
    assert "differs outputs" in out and "differs parse" in out and "not_run pull" in out


def test_a_check_run_is_run_again_here_and_compared(world, capsys):  # noqa: F811
    world.start_remote()
    enum_run, graph_run = submit(world, capsys, "graph.build")
    code, out, err = run_cli(capsys, "jobs", "submit", "17_check", "--host", "gpu1", "--allow-commit-mismatch")
    assert code == 0, err
    job = world.wait_job(world.client.get("/v1/jobs")["items"][-1]["job_id"]
                         if not out.strip() else out.split()[0])
    assert job["status"] == "succeeded", job.get("error")
    code, out, err = run_cli(capsys, "validate", job["run_id"], "--host", "gpu1", "--json")
    doc = json.loads(out)
    assert checks_of(doc)["recheck"]["status"] == "ok", (checks_of(doc)["recheck"], err)
    assert checks_of(doc)["pull"]["status"] == "ok"
    for inp in (enum_run, graph_run):                               # the inputs were pulled for the rerun
        assert runs.read(world.local / "out" / "runs" / inp / "manifest.json").m["pulled"]["complete"]


def test_the_verify_refs_run_of_the_host_is_run_again_here(world, capsys):  # noqa: F811
    for ws in (world.local, world.remote_ws):
        (ws / "data" / "collection" / "lawgo-api").mkdir(parents=True)
    world.start_remote()
    enum_run, graph_run = submit(world, capsys, "graph.build")
    theirs = world.remote_ws / "out" / "runs"
    for name in ("laws.jsonl", "units.jsonl"):          # verify_refs reads them from the graph directory
        (theirs / graph_run / name).write_bytes((theirs / enum_run / name).read_bytes())
    code, _, err = run_cli(capsys, "quality", "verify-refs", "--graph", graph_run, "--job", "--host", "gpu1",
                           "--allow-commit-mismatch")
    assert code == 0, err
    job = world.wait_job(world.client.get("/v1/jobs")["items"][0]["job_id"])
    assert job["stage"] == "tool_quality_verify_refs" and job["status"] == "succeeded", job
    for run_id in (graph_run, job["run_id"]):
        _, out, err = run_cli(capsys, "validate", run_id, "--host", "gpu1", "--json")
        c = checks_of(json.loads(out))["verify_refs"]
        assert c["status"] == "ok" and job["run_id"] in c["note"], (c, err)


def test_a_job_script_works_in_the_workspace_it_was_given(tmp_path, monkeypatch):
    """What the test above rests on: ``verify_refs`` takes its default law.go.kr cache from the job's workspace, not from
    a workspace that happens to lie above the checkout."""
    from lawlean.llmops import runs as script_runs
    above = tmp_path / "above"
    (above / "data" / "legalize-kr").mkdir(parents=True)
    checkout = above / "lawlean"
    monkeypatch.delenv("LAWLEAN_WORKSPACE", raising=False)
    assert script_runs.workspace(checkout) == above
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(tmp_path / "given"))
    assert script_runs.workspace(checkout) == tmp_path / "given"


def test_a_copy_that_does_not_match_the_manifest_of_the_host_is_a_difference(world, capsys):  # noqa: F811
    world.start_remote()
    enum_run, = submit(world, capsys, "collection.enumerate")
    theirs = world.remote_ws / "out" / "runs" / enum_run
    f = theirs / "laws.jsonl"
    f.write_bytes(f.read_bytes() + b"\n")                           # the file no longer has the recorded checksum
    code, out, err = run_cli(capsys, "validate", enum_run, "--host", "gpu1", "--json")
    c = checks_of(json.loads(out))
    assert code == 1, err
    assert c["pull"]["status"] == "differs" and c["outputs"]["status"] == "differs"


def test_without_a_host_only_a_pulled_run_is_validated(isolated, capsys):
    code, _, err = run_cli(capsys, "validate", "20261214-000000-01_enumerate-aaaa")
    assert code == 1 and "not a pulled run" in err
    code, _, err = run_cli(capsys, "validate", "../escape")
    assert code == 1 and "not a pulled run" in err


# ---------- hand-made pulled runs ----------

def make_pulled(ws: Path, stage: str, files: dict[str, str], params=None) -> str:
    """A succeeded run as `runs pull` leaves it, with these files; one output per file or top directory."""
    cfg = config.load(ws)
    run = runs.create(cfg.out, stage, 1, params=params or {}, code={"repo": "lawlean", "commit": "0" * 40, "dirty": False},
                      corpus={"lock_sha256": pins.lock_sha256(), "pins": []})
    for name, text in files.items():
        (run.dir / name).parent.mkdir(parents=True, exist_ok=True)
        (run.dir / name).write_text(text, encoding="utf-8", newline="\n")
    tops = sorted({n.split("/")[0] + "/" if "/" in n else n for n in files})
    run.set_status("running")
    run.m["outputs"] = [runs.describe(run.dir / t.rstrip("/"), t, "tool_output") for t in tops]
    run.m["pulled"] = {"profile": "big-gpu", "at": runs.now(), "complete": True}
    run.set_status("succeeded")
    return run.id


def sym_doc(gloss=""):
    return {"law": "L000001", "name": "t", "vocab": [{"name": "행위", "kind": "prim", "arity": 1, "src": "L000001.A1", "gloss": gloss}],
            "norms": [], "sanctions": [], "deemings": []}


def generated(doc) -> str:
    from lawlean.lean.symir import to_lean
    text, _ = to_lean(doc, allow_dangling=True, autofix=True)
    return text.replace("namespace Lawlean.Sym.", "namespace Lawlean.SymRun.").replace("end Lawlean.Sym.", "end Lawlean.SymRun.")


def sym_run(ws, doc, lean_text) -> str:
    return make_pulled(ws, "13_sym_run", {"lean/L000001.json": json.dumps(doc, ensure_ascii=False),
                                          "lean/L000001.lean": lean_text})


def test_lean_is_built_with_lake_only_when_asked(isolated, monkeypatch):
    run_id = sym_run(isolated, sym_doc(), generated(sym_doc()))
    ran = []
    monkeypatch.setattr(validate.shutil, "which", lambda name: "lake")
    monkeypatch.setattr(validate.runs, "code_info", lambda: {"repo": "lawlean", "commit": "0" * 40, "dirty": False})
    monkeypatch.setattr(validate.subprocess, "run",
                        lambda argv, **k: ran.append(argv) or SimpleNamespace(returncode=0, stdout="", stderr=""))
    assert checks_of(validate.validate(config.load(), run_id, plain=True, quiet=True))["lean_build"]["status"] == "not_run"
    assert not ran
    c = checks_of(validate.validate(config.load(), run_id, lean_build=True, plain=True, quiet=True))
    assert c["lean_build"]["status"] == "ok", c["lean_build"]
    assert ran[0] == ["lake", "build", "Lawlean.Sym"] and ran[1][:3] == ["lake", "env", "lean"]
    assert not Path(ran[1][3]).is_relative_to(config.load().out / "runs" / run_id)       # the file generated here


def test_lean_is_generated_again_and_only_built_on_request(isolated, monkeypatch):
    run_id = sym_run(isolated, sym_doc(), generated(sym_doc()))
    monkeypatch.setattr(validate.shutil, "which", lambda name: None)
    c = checks_of(validate.validate(config.load(), run_id, plain=True, quiet=True))
    assert c["lean_regenerate"]["status"] == "ok", c["lean_regenerate"]
    assert c["lean_build"]["status"] == "not_run" and "--lean-build" in c["lean_build"]["note"]
    c = checks_of(validate.validate(config.load(), run_id, lean_build=True, plain=True, quiet=True))
    assert c["lean_build"]["status"] == "not_run" and "lake" in c["lean_build"]["note"]


def test_lean_that_differs_from_the_generated_one_is_reported_and_never_compiled(isolated, monkeypatch):
    run_id = sym_run(isolated, sym_doc(), generated(sym_doc()) + "#eval (1 : Nat)\n")
    ran = []
    monkeypatch.setattr(validate.shutil, "which", lambda name: "lake")
    monkeypatch.setattr(validate.subprocess, "run", lambda *a, **k: ran.append(a) or pytest.fail("nothing may be run"))
    monkeypatch.setattr(validate.runs, "code_info", lambda: {"repo": "lawlean", "commit": "0" * 40, "dirty": False})
    c = checks_of(validate.validate(config.load(), run_id, lean_build=True, plain=True, quiet=True))
    assert c["lean_regenerate"]["status"] == "differs" and c["lean_build"]["status"] == "not_run" and not ran


@pytest.mark.parametrize("text", ["#eval 1", "run_cmd pure ()", "import Mathlib", "macro \"x\" : term => `(1)",
                                  "def f := IO.println \"x\""])
def test_lean_that_could_run_code_is_refused(text):
    assert validate.lean_refusal("import Lawlean.Sym\n" + text)


def test_generated_lean_is_not_refused():
    assert validate.lean_refusal(generated(sym_doc())) == ""


def test_text_from_the_data_that_breaks_out_of_a_comment_is_refused(isolated, monkeypatch):
    doc = sym_doc("x -/\n#eval (1 : Nat)\n/-")
    run_id = sym_run(isolated, doc, generated(doc))
    monkeypatch.setattr(validate.shutil, "which", lambda name: "lake")
    monkeypatch.setattr(validate.runs, "code_info", lambda: {"repo": "lawlean", "commit": "0" * 40, "dirty": False})
    monkeypatch.setattr(validate.subprocess, "run", lambda *a, **k: pytest.fail("nothing may be run"))
    c = checks_of(validate.validate(config.load(), run_id, lean_build=True, plain=True, quiet=True))
    assert c["lean_regenerate"]["status"] == "ok"
    assert c["lean_build"]["status"] == "not_run" and "#eval" in c["lean_build"]["note"]


def test_a_path_in_the_manifest_cannot_leave_the_run(isolated):
    run_id = make_pulled(isolated, "01_enumerate", {"laws.jsonl": "{}\n"})
    f = config.load().out / "runs" / run_id / "manifest.json"
    m = json.loads(f.read_text(encoding="utf-8"))
    m["outputs"][0]["path"] = "a/../../secret"
    f.write_text(json.dumps(m), encoding="utf-8")
    c = checks_of(validate.validate(config.load(), run_id, plain=True, quiet=True))
    assert c["outputs"]["status"] == "not_run" and "unsafe" in c["outputs"]["note"] and c["manifest"]["status"] == "differs"


def test_parameters_from_the_host_are_checked_before_they_reach_a_command(isolated):
    run_id = make_pulled(isolated, "17_check", {"check/defects.jsonl": ""}, params={"today": "--out=x"})
    c = checks_of(validate.validate(config.load(), run_id, plain=True, quiet=True))
    assert c["recheck"]["status"] == "not_run" and "option" in c["recheck"]["note"]


@pytest.mark.parametrize("bad", ["--out=x", "../x", "a\nb"])
def test_items_of_a_list_parameter_from_the_host_are_checked_too(bad):
    ctx = SimpleNamespace(run=SimpleNamespace(m={"params": {"names": ["ok", bad]}}))
    stage = SimpleNamespace(params={"names"}, schema=lambda: {"type": "object"})
    with pytest.raises(validate.Skip, match="option"):
        validate.replay_params(ctx, stage)


def test_a_tree_of_a_release_is_checked_file_by_file(isolated):
    manifest = {"schema": "lawlean.dataset_release/v1", "files": [{"path": "NOTICE.md", "sha256": "0" * 64}]}
    run_id = make_pulled(isolated, "tool_export_release", {"tool/manifest.json": json.dumps(manifest), "tool/NOTICE.md": "n\n"})
    c = checks_of(validate.validate(config.load(), run_id, plain=True, quiet=True))
    assert c["export"]["status"] == "differs" and "sha256" in c["export"]["details"][0]
