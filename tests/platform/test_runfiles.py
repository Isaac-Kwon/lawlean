# SPDX-License-Identifier: Apache-2.0
"""Run arguments of the tools on a contract-layout run tree: a 02 run without laws/units/parsed (they are in its 01
run), tool runs with their results under tool/, and old flat directories."""
import argparse
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from lawlean.platform import config, executor, runfiles, runs
from lawlean.quality import runio

ROOT = Path(__file__).resolve().parents[2]


def _load(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


survey = _load("survey_cli_runfiles", ROOT / "scripts" / "survey.py")
reader = _load("reader_cli_runfiles", ROOT / "scripts" / "reader.py")
tiny = _load("reader_tiny_runfiles", ROOT / "tests" / "reader" / "conftest.py").tiny

R01 = "20260102-000000-01_enumerate-aaaa"
R02 = "20260102-000001-02_build_graph-bbbb"
RER = "20260102-000002-tool_analysis_extract_rules-cccc"
RLC = "20260102-000003-tool_analysis_survey_legal_checks-dddd"


def _run(ws: Path, rid: str, outputs: dict[str, str], sources: tuple = ()) -> Path:
    """A succeeded run holding the files already copied into it; `sources`: (run dir, artifact) it was built from."""
    d = ws / "out" / "runs" / rid
    inputs = []
    for src, artifact in sources:
        for o in runs.read(src / "manifest.json").outputs(artifact):
            inputs.append({"type": "run", "run_id": src.name, "file": o["path"], "sha256": o["sha256"], "artifact": artifact})
    m = {"schema": runs.SCHEMA, "run_id": rid, "stage": {"id": rid[16:-5], "version": 1}, "origin": "executed",
         "status": "succeeded", "created_at": runs.now(), "started_at": runs.now(), "ended_at": runs.now(),
         "inputs": inputs, "corpus": {"lock_sha256": "0" * 64, "pins": []}, "params": {},
         "code": {"repo": "lawlean", "commit": "0" * 40, "dirty": False}, "model": None,
         "outputs": [runs.describe(d / p.rstrip("/"), p, a) for p, a in outputs.items()],
         "parent_runs": sorted({i["run_id"] for i in inputs})}
    (d / "manifest.json").write_text(json.dumps(m), encoding="utf-8")
    return d


@pytest.fixture
def tree(tiny, tmp_path, monkeypatch):
    ws, flat = tmp_path / "ws", tiny["graph"]
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(ws))
    monkeypatch.setenv("LAWLEAN_USER_CONFIG", str(tmp_path / "user.toml"))
    monkeypatch.delenv("LAWLEAN_OUT", raising=False)
    monkeypatch.delenv("LAWLEAN_DATA", raising=False)
    monkeypatch.setattr(runio, "pins", lambda data, names=(), lock=None: {
        n: {"pin": "0" * 40, "head": "0" * 40, "head_matches_pin": True} for n in names})
    out = ws / "out" / "runs"
    one, two, er = out / R01, out / R02, out / RER
    for d in (one, two, er / "tool"):
        d.mkdir(parents=True)
    for f in ("laws.jsonl", "units.jsonl"):
        shutil.copy(flat / f, one / f)
    laws = [{**json.loads(x), "n_articles": 2, "n_deleted_articles": 0, "ministries": ["법무부"]}     # as 01_enumerate writes
            for x in (flat / "laws.jsonl").read_text(encoding="utf-8").splitlines()]
    long = "누구든지 이 법에 따른 신고를 하려는 경우에는 대통령령으로 정하는 서류를 갖추어 관할 행정기관의 장에게 제출하여야 한다."
    with (one / "units.jsonl").open("a", encoding="utf-8", newline="\n") as fh:         # enough text for the similar index
        for uid, law in (("L000001.A6", "L000001"), ("L000003.A2", "L000003")):
            fh.write(json.dumps({"uid": uid, "parent": law, "law_uid": law, "kind": "article", "label_ko": uid, "title": "제출",
                                 "text": long, "deleted": False, "tags": [], "path": None, "n_children": 0},
                                ensure_ascii=False) + "\n")
    (one / "laws.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in laws), encoding="utf-8")
    shutil.copytree(flat / "parsed", one / "parsed")
    for f in ("edges.jsonl", "terms.jsonl", "term_uses.jsonl"):
        shutil.copy(flat / f, two / f)
    (two / "law_edges.csv").write_text("source,target,type,weight\nL000003,L000001,ref,1\n", encoding="utf-8")
    (two / "law_nodes.csv").write_text("id\nL000001\n", encoding="utf-8")
    shutil.copy(tiny["extract"] / "mutatis.jsonl", er / "tool" / "mutatis.jsonl")
    for f, row in (("delegations.jsonl", {"law": "L000001", "article": "L000001.A3", "unit": "L000001.A3.P1",
                                          "instrument": "대통령령", "what": "방법", "sentence": "대통령령으로 정하는 바에 따라",
                                          "status": "decided", "why": None, "type": "delegation"}),
                   ("sanctions.jsonl", {"law": "L000001", "article": "L000001.A3", "unit": "L000001.A3.P1", "category": "형벌",
                                        "head_sentence": "3년 이하의 징역에 처한다.", "amounts": [{"kind": "term", "months": 36}],
                                        "condition": "제3조를 위반한 자", "status": "decided", "type": "sanction",
                                        "breach": {"status": "decided", "refs": [{"uid": "L000001.A3.P1"}]}})):
        (er / "tool" / f).write_text(json.dumps(row, ensure_ascii=False) + "\n", encoding="utf-8")
    _run(ws, R01, {"laws.jsonl": "laws", "units.jsonl": "units", "parsed/": "parsed_docs"})
    _run(ws, R02, {"edges.jsonl": "edges", "terms.jsonl": "terms", "term_uses.jsonl": "term_uses",
                   "law_edges.csv": "law_graph", "law_nodes.csv": "law_graph"},
         ((one, "laws"), (one, "units"), (one, "parsed_docs")))
    _run(ws, RER, {"tool/": "tool_output"})
    return {"ws": ws, "flat": flat, "one": one, "two": two, "er": er}


def test_a_flat_directory_is_used_as_it_is(tree):
    with runfiles.Views(tree["ws"]) as views:
        assert views.graph(tree["flat"]) == tree["flat"]


def test_view_maps_back_to_the_producing_runs_and_is_removed(tree):
    with runfiles.Views(tree["ws"]) as views:
        g = views.graph(R02, required=("laws.jsonl", "parsed/", "edges.jsonl"))
        assert g.name == R02 and runfiles.run_id_of(g) == R02
        assert runfiles.real(g) == tree["two"]
        assert runfiles.real(g / "laws.jsonl") == tree["one"] / "laws.jsonl"
        assert runfiles.real(g / "parsed" / "L000001.json") == tree["one"] / "parsed" / "L000001.json"
        assert (g / "parsed" / "L000001.json").is_file() and (g / "edges.jsonl").is_file()
    assert not g.exists() and (tree["one"] / "parsed" / "L000001.json").is_file()


def test_missing_file_names_the_run(tree):
    with runfiles.Views(tree["ws"]) as views, pytest.raises(FileNotFoundError, match="units_x.jsonl.*parent runs"):
        views.graph(R02, required=("units_x.jsonl",))


def test_survey_on_contract_runs(tree, capsys):
    legal = tree["ws"] / "out" / "runs" / RLC
    assert survey.main(["legal-checks", "--graph", R02, "--out", str(legal / "tool")]) == 0
    _run(tree["ws"], RLC, {"tool/": "tool_output"})
    for cmd, extra in (("network", []), ("complexity", []), ("delegation-scope", ["--rules", RER]),
                       ("penalty", ["--rules", RER]), ("procedure-periods", ["--legal", RLC])):
        out = tree["ws"] / "o" / cmd
        assert survey.main([cmd, "--graph", R02, "--out", str(out), *extra]) == 0, cmd
    doc = json.loads((tree["ws"] / "o" / "penalty" / "survey_manifest.json").read_text(encoding="utf-8"))
    read = {(i["run"], i["file"]) for i in doc["inputs"]}
    assert {(R01, "laws.jsonl"), (R01, "units.jsonl"), (RER, "sanctions.jsonl")} <= read
    assert doc["params"]["graph_run"] == R02 and doc["params"]["rules_run"] == RER


def test_reader_on_contract_runs(tree):
    for cmd, extra in (("impact", []), ("bundle", ["--extract-rules", RER]), ("obligations", ["--extract-rules", RER]),
                       ("similar", ["--text", "누구든지 이 법에 따른 신고를 하려는 경우에는 대통령령으로 정하는 서류를 갖추어 관할 행정기관의 장에게 제출하여야 한다."])):
        out = tree["ws"] / "o" / cmd
        assert reader.main([cmd, "--graph", R02, "--dest", str(out), "--plain", *extra]) == 0, cmd
    doc = json.loads((tree["ws"] / "o" / "bundle" / "reader_manifest.json").read_text(encoding="utf-8"))
    laws = next(i for i in doc["inputs"] if i["file"] == "laws.jsonl")
    assert laws["run"] == R01 and laws["path"] == f"out/runs/{R01}/laws.jsonl"


def test_tool_stage_records_the_runs_it_read(tree):
    """The CLI/daemon path: run ids as parameters, the script in its own process (which checks the real corpus pin:
    the temporary workspace points at the pinned repository, read only)."""
    real = next((p / "data" / "legalize-kr" / ".git" for p in (ROOT, *ROOT.parents)
                 if (p / "data" / "legalize-kr" / ".git").is_dir()), None)
    if real is None:
        pytest.skip("no pinned legalize-kr checkout")
    (tree["ws"] / "data" / "legalize-kr").mkdir(parents=True)
    (tree["ws"] / "data" / "legalize-kr" / ".git").write_text(f"gitdir: {real.as_posix()}\n", encoding="utf-8")
    cfg = config.load()
    run = executor.execute(cfg, "tool_analysis_survey_network", {"graph": R02})
    log = run.dir / "logs" / "stage.log"
    assert run.status == "succeeded", log.read_text(encoding="utf-8", errors="replace")
    assert run.m["parent_runs"] == [R01, R02]
    assert {"laws.jsonl", "edges.jsonl"} <= {i["file"] for i in run.m["inputs"]}
    assert not (run.dir / "work").exists() and (run.dir / "tool" / "survey_manifest.json").is_file()


def test_graph_scripts_on_contract_runs(tree, tmp_path):
    """verify_refs, compare_graphs, lawmap, 03_analyses (--graph) and the run arguments of extract_rules."""
    ws = tree["ws"]
    verify = _load("verify_cli_runfiles", ROOT / "scripts" / "verify_refs.py")
    compare = _load("compare_cli_runfiles", ROOT / "scripts" / "compare_graphs.py")
    lawmap = _load("lawmap_cli_runfiles", ROOT / "scripts" / "lawmap.py")
    extract = _load("extract_cli_runfiles", ROOT / "scripts" / "extract_rules.py")
    mp = pytest.MonkeyPatch()
    mp.setattr("sys.argv", ["verify_refs.py", "--graph", str(tree["two"]), "--cache", str(tmp_path / "cache"),
                            "--to", str(tmp_path / "verify"), "--workers", "1", "--no-tui"])
    assert verify.main() == 0
    mp.setattr("sys.argv", ["compare_graphs.py", "--old", str(tree["two"]), "--new", str(tree["two"]),
                            "--to", str(tmp_path / "compare"), "--no-tui"])
    assert compare.main() == 0
    mp.undo()
    assert lawmap.main(["run", "--graph", R02, "--dest", str(tmp_path / "lawmap"), "--plain"]) == 0
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / "03_analyses.py"), "--graph", str(tree["two"]),
                        "--out", str(tmp_path / "analyses"), "--today", "2026-12-09", "--no-tui"],
                       capture_output=True, text=True, encoding="utf-8")
    assert r.returncode == 0 or "law_order.json" in r.stderr, r.stderr       # the tiny graph has no law order
    gate, rec = ws / "out" / "runs" / "gate", ws / "out" / "runs" / "answers"
    for d, f in ((gate / "tool", "best.jsonl"), (gate / "tool", "articles.jsonl"), (rec, "answers.jsonl")):
        d.mkdir(parents=True, exist_ok=True)
        (d / f).write_text("", encoding="utf-8")
    args = argparse.Namespace(graph=Path(R02), gate=gate, answers=rec, name="haiku_laws", workspace=ws,
                              corpus=ws / "lawlean" / "out")
    with runfiles.Views(ws) as views:
        extract.resolve_args(args, views)
        assert (args.graph / "parsed" / "L000001.json").is_file() and (args.gate / "best.jsonl").is_file()
        assert (args.answers / "sym_run" / "haiku_laws" / "answers.jsonl").is_file()
