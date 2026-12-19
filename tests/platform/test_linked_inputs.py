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
        src, view = _linked(tmp_path / str(i))
        before = _sha(src)
        write(view)
        assert _sha(src) == before, name
        assert _sha(view) != before, name


def test_result_write_with_an_extra_table_named_like_an_input(tmp_path):
    """The incident: official_amendment_content wrote its extra table `laws` to dest/laws.jsonl, the file it read."""
    from lawlean.official_net.common import Result
    src, view = _linked(tmp_path)
    before = _sha(src)
    cache = SimpleNamespace(write_snapshot=lambda p: atomicio.write_text(p, "") and "0", read={}, skipped={}, root=tmp_path)
    assert view.stat().st_nlink >= 2
    res = Result("official_amendment_content", "T", "T", {"substantive": ("s", "s")})
    res.step("laws", "Laws", "Laws", [{"uid": "L1"}])
    columns = [{"key": "uid", "title": "Instrument", "type": "law_id", "title_ko": "법령"}]
    res.write(view.parent, cache, [{"class": "substantive", "uid": "L1"}], columns, {}, [], {},
              extra={"laws": [{"uid": "L1", "pairs": 3}]})
    assert _sha(src) == before


def test_input_guard_fails_a_stage_that_writes_through_a_link(tmp_path):
    src, view = _linked(tmp_path)
    run = SimpleNamespace(path=lambda o: src)
    state = executor.input_state([(run, {"path": "laws.jsonl"})])
    assert executor.changed_inputs(state) == []
    atomicio.write_jsonl(view, [{"new": 1}])                     # replaced name: the source is untouched
    assert executor.changed_inputs(state) == []
    with view.open("w", encoding="utf-8") as fh:                  # truncate + write through the shared inode
        fh.write('{"uid": "other"}\n')
    assert executor.changed_inputs(state) == []                   # view was already replaced: a different inode
    src2, view2 = _linked(tmp_path / "again")
    run2 = SimpleNamespace(path=lambda o: src2)
    state2 = executor.input_state([(run2, {"path": "laws.jsonl"})])
    with view2.open("w", encoding="utf-8") as fh:
        fh.write('{"uid": "other", "more": "bytes"}\n')
    assert executor.changed_inputs(state2) == [src2.as_posix()]
