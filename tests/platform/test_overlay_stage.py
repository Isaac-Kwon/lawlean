# SPDX-License-Identifier: Apache-2.0
"""02_build_graph with `overlay` as a stage: inputs copied, overlaid text kept and read downstream, never adopted."""
import json

import pytest

from lawlean.platform import config, executor, pins, runfiles, runs

PINNED = "##### 제1조 (목적)\n\n이 법은 시험이다.\n\n##### 제2조 (예외)\n\n고정본문의 예외이다.\n"
IN_FORCE = "##### 제1조 (목적)\n\n시행본문의 목적이다.\n"
CITER = "##### 제1조 (목적)\n\n「시험법」 제2조에 따른다.\n"


def law(title: str, law_id: str, body: str) -> str:
    return (f"---\n제목: {title}\n법령MST: 1{law_id}\n법령ID: '{law_id}'\n법령구분: 법률\n공포일자: 2019-01-01\n"
            f"공포번호: '1'\n시행일자: 2020-01-01\n상태: 시행\n첨부파일: []\n---\n\n# {title}\n\n{body}\n")


def write(root, name: str, law_id: str, body: str):
    d = root / "kr" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "법률.md").write_text(law(name, law_id, body), encoding="utf-8")


@pytest.fixture
def chain(isolated, monkeypatch):
    repo = isolated / "data" / "legalize-kr"
    write(repo, "인용법", "000001", CITER)
    write(repo, "시험법", "000002", PINNED)
    over = isolated / "data" / "collection" / "inforce-20261209"
    write(over, "시험법", "000002", IN_FORCE)
    (over / "manifest.json").write_text('{"version_list_run": "L1"}', encoding="utf-8")
    monkeypatch.setattr(pins, "verify", lambda cfg, names: [{"name": n, "commit": pins.pinned()[n]} for n in sorted(names)])
    cfg = config.load()
    enum = executor.execute(cfg, "01_enumerate")
    graph = executor.execute(cfg, "02_build_graph")
    assert [enum.status, graph.status] == ["succeeded"] * 2, [enum.m.get("error"), graph.m.get("error")]
    return cfg, over, enum, graph


def convert_run(cfg, listed: str = "L1") -> runs.Run:
    """A succeeded inforce_convert run as the stage leaves it."""
    run = runs.create(cfg.out, "inforce_convert", code=runs.code_info(),
                      corpus={"lock_sha256": pins.lock_sha256(), "pins": []},
                      command=["python", "lawlean/scripts/02e_inforce.py", "convert", "--overlay",
                               "data/collection/inforce-20261209"])
    (run.dir / "inforce_convert.json").write_text(json.dumps({"version_list_run": listed}), encoding="utf-8")
    run.set_status("running")
    run.m["outputs"] = [runs.describe(run.dir / "inforce_convert.json", "inforce_convert.json", "inforce_convert")]
    run.set_status("succeeded")
    return run


def snapshot(run: runs.Run) -> dict:
    return {p.relative_to(run.dir).as_posix(): p.read_bytes() for p in run.dir.rglob("*")
            if p.is_file() and p.name != ".lock"}


def units_of(path) -> str:
    return (path / "units.jsonl").read_text(encoding="utf-8")


def test_overlay_run_is_a_variant_built_on_copies(chain):
    cfg, over, enum, graph = chain
    before = snapshot(enum)
    conv = convert_run(cfg)
    got = executor.execute(cfg, "02_build_graph", {"overlay": conv.id})
    assert got.status == "succeeded", got.m
    assert snapshot(enum) == before                                  # the parent is never changed
    assert conv.id in got.m["parent_runs"] and got.m["params"]["overlay"] == conv.id
    files = [i for i in got.m["inputs"] if i.get("artifact") == "overlay"]
    assert [(i["type"], i["file"]) for i in files] == [("file", "data/collection/inforce-20261209/kr/시험법/법률.md")]
    assert files[0]["sha256"] == runs.sha256_file(over / "kr" / "시험법" / "법률.md")
    assert {"laws", "units", "parsed_docs", "overlay_report"} <= {o["artifact"] for o in got.m["outputs"]}
    assert "시행본문" in units_of(got.dir) and "고정본문" not in units_of(got.dir)
    assert got.m["adoption"]["current"] is False
    store = runs.Store(cfg.out, cfg.workspace)
    assert store.current("02_build_graph").id == graph.id


def test_later_stages_read_the_overlaid_text(chain):
    cfg, over, enum, graph = chain
    got = executor.execute(cfg, "02_build_graph", {"overlay": str(over)})
    done = executor.execute(cfg, "03_analyses", input_runs=[got.id])
    assert done.status == "succeeded", done.m
    assert {i["run_id"] for i in done.m["inputs"]} == {got.id}       # no file of the pinned enumeration
    assert done.m["adoption"]["current"] is False                    # also with no current 03 run yet
    broken = (done.dir / "analysis" / "broken_refs.csv").read_text(encoding="utf-8-sig")
    assert "L000002.A2" in broken                                    # 제2조 is gone in the in-force text

    with runfiles.Views(cfg.workspace) as views:                     # what verify_refs --graph reads
        view = views.graph(got.dir, required=("laws.jsonl", "units.jsonl", "edges.jsonl", "parsed/"))
        assert "시행본문" in units_of(view)
        assert "고정본문" not in (view / "parsed" / "L000002.json").read_text(encoding="utf-8")

    tool = executor.execute(cfg, "tool_quality_verify_refs", {"graph": got.id})
    assert tool.status == "succeeded", tool.m
    assert got.id in tool.m["parent_runs"] and enum.id not in tool.m["parent_runs"]
    assert tool.m["adoption"]["current"] is False


def test_an_adopted_overlay_graph_still_brings_its_own_text(chain):
    cfg, over, enum, graph = chain
    got = executor.execute(cfg, "02_build_graph", {"overlay": str(over)})
    runs.Store(cfg.out, cfg.workspace).adopt(got, pins.pinned())      # on request
    done = executor.execute(cfg, "03_analyses")
    assert {i["run_id"] for i in done.m["inputs"]} == {got.id}


def test_bad_overlays_create_no_run(chain):
    cfg, over, enum, graph = chain
    n = len(list((cfg.out / "runs").iterdir()))
    stale = convert_run(cfg, listed="other")
    for ref, what in ((stale.id, "now holds"), (graph.id, "not an inforce_convert"), ("nowhere", "neither"),
                      (str(cfg.data / "legalize-kr" / "kr"), "no kr/")):
        with pytest.raises(executor.StageError, match=what):
            executor.prepare(cfg, "02_build_graph", {"overlay": ref})
    assert len(list((cfg.out / "runs").iterdir())) == n + 1
