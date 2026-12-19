# SPDX-License-Identifier: Apache-2.0
"""A stage's inputs are hard links to files of other runs: a writer must never change them in place (XH1)."""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from lawlean.platform import atomicio, executor


def _linked(tmp_path: Path, name: str = "laws.jsonl") -> tuple[Path, Path]:
    """An 'adopted' run file and the work/ view of it (same inode)."""
    src = tmp_path / "runs" / "r1" / name
    src.parent.mkdir(parents=True)
    src.write_text('{"uid": "L1"}\n', encoding="utf-8", newline="\n")
    view = tmp_path / "runs" / "r2" / "work" / name
    view.parent.mkdir(parents=True)
    try:
        os.link(src, view)
    except OSError:
        pytest.skip("no hard links here")
    return src, view


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_atomic_writes_leave_the_shared_inode_alone(tmp_path):
    src, view = _linked(tmp_path)
    before = _sha(src)
    n = atomicio.write_jsonl(view, [{"a": 1}, {"a": 2}])
    assert n == 2
    assert _sha(src) == before and src.read_text(encoding="utf-8") == '{"uid": "L1"}\n'
    assert view.read_text(encoding="utf-8") == '{"a": 1}\n{"a": 2}\n'
    assert not view.with_name(view.name + ".tmp").exists()


def test_failed_write_keeps_the_old_file(tmp_path):
    src, view = _linked(tmp_path)

    def rows():
        yield {"ok": 1}
        raise RuntimeError("boom")
    with pytest.raises(RuntimeError):
        atomicio.write_jsonl(view, rows())
    assert view.read_text(encoding="utf-8") == '{"uid": "L1"}\n'
    assert not view.with_name(view.name + ".tmp").exists()


def test_bytes_equal_plain_open(tmp_path):
    rows = [{"t": "법령", "n": 1}, {"t": "x", "n": [1, 2]}]
    a, b = tmp_path / "a.jsonl", tmp_path / "b.jsonl"
    atomicio.write_jsonl(a, rows, separators=(",", ":"))
    import json
    with b.open("w", encoding="utf-8", newline="\n") as fh:
        for r in rows:
            fh.write(json.dumps(r, ensure_ascii=False, separators=(",", ":")) + "\n")
    assert a.read_bytes() == b.read_bytes()


def _writers(tmp_path: Path):
    """Every writer helper this lane moved to atomicio, called with a path that is a linked input."""
    from lawlean.extract import run as extract_run
    from lawlean.llmops import lawgo_net
    from lawlean.official_net import common as net
    from lawlean.quality import stagerun
    from lawlean.reader import common as reader
    from lawlean.survey import common as survey
    rows = [{"x": 1}]
    return {
        "official_net.jsonl_write": lambda p: net.jsonl_write(p, rows),
        "extract.write_jsonl": lambda p: extract_run.write_jsonl(p, rows),
        "lawgo_net.write_jsonl": lambda p: lawgo_net.write_jsonl(p, rows),
        "lawgo_net.write_json": lambda p: lawgo_net.write_json(p, {"x": 1}),
        "stagerun.write_jsonl": lambda p: stagerun.write_jsonl(p, rows),
        "stagerun.write_text": lambda p: stagerun.write_text(p, ["x"]),
        "reader.write_jsonl": lambda p: reader.write_jsonl(p, rows),
        "survey.write_json": lambda p: survey.write_json(p, {"x": 1}),
    }


def test_every_touched_writer_keeps_a_linked_input(tmp_path):
    for i, (name, write) in enumerate(_writers(tmp_path).items()):
        src, view = _linked(tmp_path / str(i), "rows.jsonl")   # a free name: input names are refused
        before = _sha(src)
        write(view)
        assert _sha(src) == before, name
        assert _sha(view) != before, name


def test_result_write_refuses_an_extra_table_named_like_an_input(tmp_path):
    """The incident: official_amendment_content wrote its extra table `laws` to dest/laws.jsonl, the file it read.
    Result.write now refuses that name outright; the stage writes `amend_laws` (the file of the source run is intact)."""
    from lawlean.official_net.common import Result
    src, view = _linked(tmp_path)
    before = _sha(src)
    cache = SimpleNamespace(write_snapshot=lambda p: atomicio.write_text(p, "") and "0", read={}, skipped={}, root=tmp_path)
    assert view.stat().st_nlink >= 2
    columns = [{"key": "uid", "title": "Instrument", "type": "law_id", "title_ko": "법령"}]

    def write(name):
        res = Result("official_amendment_content", "T", "T", {"substantive": ("s", "s")})
        res.step(name, "Laws", "Laws", [{"uid": "L1"}])
        res.write(view.parent, cache, [{"class": "substantive", "uid": "L1"}], columns, {}, [], {},
                  extra={name: [{"uid": "L1", "pairs": 3}]})

    with pytest.raises(ValueError, match="input artifact"):
        write("laws")
    assert _sha(src) == before
    write("amend_laws")
    assert _sha(src) == before and (view.parent / "amend_laws.jsonl").is_file()


from lawlean.official_net.common import jsonl_write as net_jsonl_write  # noqa: E402
from lawlean.officialcheck import job as ocjob  # noqa: E402
from lawlean.platform import runs  # noqa: E402
from tests.platform.test_overlay_stage import chain  # noqa: E402,F401  (fixture: a pinned enumerate and graph run)


def test_plain_open_for_write_reaches_the_source(tmp_path):
    """The hazard itself: opening the linked path for writing rewrites the file of the source run."""
    src, dst = _linked(tmp_path)
    dst.write_text("overwritten\n", encoding="utf-8")
    assert src.read_text(encoding="utf-8") == "overwritten\n"


def test_atomicio_open_text_keeps_other_links_and_cleans_up(tmp_path):
    src, dst = _linked(tmp_path)
    before = src.read_bytes()
    atomicio.write_text(dst, "new\n")
    assert src.read_bytes() == before and dst.read_text(encoding="utf-8") == "new\n"
    with atomicio.open_text(src.parent / "other.jsonl") as fh:
        fh.write("x\n")
    src2, dst2 = _linked(tmp_path / "again")
    with atomicio.open_text(dst2) as fh:
        fh.write("new\n")
    assert src2.read_text(encoding="utf-8").startswith('{"uid"')
    src3, dst3 = _linked(tmp_path / "third")
    with pytest.raises(RuntimeError):
        with atomicio.open_text(dst3) as fh:
            fh.write("half")
            raise RuntimeError("stop")
    assert src3.read_text(encoding="utf-8").startswith('{"uid"') and dst3.read_text(encoding="utf-8").startswith('{"uid"')
    assert not [p for p in dst3.parent.iterdir() if p.suffix == ".tmp"]


def test_shared_writers_break_the_link_and_refuse_input_names(tmp_path):
    src, dst = _linked(tmp_path)
    before = src.read_bytes()
    with pytest.raises(ValueError, match="input artifact"):
        net_jsonl_write(dst, [{"a": 1}])                # the incident: the name of an input
    with pytest.raises(ValueError, match="input artifact"):
        ocjob.write_jsonl(dst.parent / "terms.jsonl", [])
    assert src.read_bytes() == before
    mine = dst.parent / "rows.jsonl"
    os.link(src, mine)                              # a free name that happens to be linked: the write is private
    net_jsonl_write(mine, [{"a": 1}])
    ocjob.write_json(mine, {"a": 1})
    assert src.read_bytes() == before


def test_verify_inputs_reports_a_changed_link(tmp_path):
    src, dst = _linked(tmp_path)
    sha = runs.sha256_file(src)
    item = [(src, sha, "run/laws.jsonl")]
    assert executor.verify_inputs(item) == []
    dst.write_text("overwritten\n", encoding="utf-8")
    assert executor.verify_inputs(item) == ["run/laws.jsonl"]
    src.unlink()
    assert executor.verify_inputs(item) == ["run/laws.jsonl"]


def test_run_fails_when_a_stage_writes_through_an_input_link(chain, monkeypatch):  # noqa: F811
    """A stage that opens the linked laws.jsonl for writing fails with a clear message (layer 2), and the same stage
    writing through the safe helper succeeds and leaves the enumerate run unchanged (layer 1)."""
    cfg, over, enum, graph = chain
    laws = enum.dir / "laws.jsonl"
    before = laws.read_bytes()

    def bad(stage, argv, env, work, log_path, echo):
        (work / "laws.jsonl").write_text("{}\n", encoding="utf-8")
        return 0

    monkeypatch.setattr(executor, "_spawn", bad)
    got = executor.execute(cfg, "01c_ccourt")
    assert got.status == "failed"
    assert "hard links" in got.m["error"]["message"] and "laws.jsonl" in got.m["error"]["message"]
    laws.write_bytes(before)                          # the test's own repair of the damage it simulated

    def good(stage, argv, env, work, log_path, echo):
        atomicio.write_text(work / "laws.jsonl", "{}\n")
        return 0

    monkeypatch.setattr(executor, "_spawn", good)
    got = executor.execute(cfg, "01c_ccourt")
    assert "hard links" not in str(got.m.get("error", ""))
    assert laws.read_bytes() == before
