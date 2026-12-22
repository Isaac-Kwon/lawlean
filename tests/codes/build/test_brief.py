# SPDX-License-Identifier: Apache-2.0
"""Tests of the chunk brief (F6.4): placeholders filled, hash stable, units and registry injected. No model is called."""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

from lawlean.codes.build import brief, emit, model, unitlist  # noqa: E402
from test_codes_build import FIX, LEAN, run_build  # noqa: E402


@pytest.fixture()
def units():
    return unitlist.load_dir(FIX)


def test_brief_is_complete_and_hash_is_stable(units):
    cu = units["헌법"]
    arts = brief.expand_range(cu, "A1..A3")
    assert [cu.short(a) for a in arts] == ["A1", "A2", "A3"]
    args = (ROOT / "prompts" / "f6", cu, "헌법", "constitution-001", arts, "X.codes", FIX, model.subject_classes(LEAN), model.FORMS,
            emit.existing_sources(LEAN), "py scripts/codes_build.py check ...")
    a, b = brief.compose(*args), brief.compose(*args)
    assert a["prompt_hash"] == b["prompt_hash"] and len(a["prompt_hash"]) == 64
    assert "{{" not in a["system"] + a["task"]
    assert "A1.P1 | 대한민국은 민주공화국이다." in a["task"]
    assert "never call a finding an \"error\"" in a["system"]
    assert {f["path"] for f in a["prompt_files"]} == {"prompts/f6/system.md", "prompts/f6/task.md"}
    with pytest.raises(ValueError):
        brief.expand_range(cu, "A9..A1")


def test_registry_is_injected_into_the_brief(units, tmp_path):
    _, root = run_build(units, tmp_path, write=True)
    cu = units["헌법"]
    out = brief.compose(ROOT / "prompts" / "f6", cu, "헌법", "constitution-002", ["L001444.A4"], "X", root, [], ["declaration"], {}, "cmd")
    assert "영토 = Territory" in out["task"] and "국민 = reuse Lawlean.Base.«국민»" in out["task"]
