# SPDX-License-Identifier: Apache-2.0
"""Every tracked source file carries the SPDX licence header (see scripts/dev/spdx.py for the exclude list)."""
from __future__ import annotations

import importlib.util
import shutil
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("spdx_tool", ROOT / "scripts" / "dev" / "spdx.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.mark.skipif(shutil.which("git") is None or not (ROOT / ".git").exists(), reason="needs a git checkout")
def test_every_source_file_has_spdx_header():
    missing, other, _skipped, covered = _load().scan()
    assert covered > 0
    assert not missing, "missing SPDX header (run scripts/dev/spdx.py --write): " + ", ".join(missing[:20])
    assert not other, "SPDX identifier other than Apache-2.0: " + ", ".join(other[:20])


def test_header_insertion_is_placed_and_idempotent():
    t = _load()
    cases = {
        "a.py": (b"#!/usr/bin/env python3\n# -*- coding: utf-8 -*-\nx = 1\n", 2),
        "b.sh": (b"#!/bin/sh\r\necho hi\r\n", 1),
        "c.html": (b"<!doctype html>\n<html></html>\n", 1),
        "d.css": (b'@charset "utf-8";\na{}\n', 1),
        "e.lean": (b"import X\n", 0),
    }
    for name, (data, line) in cases.items():
        out = t.with_header(name, data)
        lines = out.splitlines(keepends=True)
        assert b"SPDX-License-Identifier: Apache-2.0" in lines[line], name
        assert t.header_state(out) == "ok", name
        assert len(out.replace(b"\r\n", b"\n").split(b"\n")) == len(data.replace(b"\r\n", b"\n").split(b"\n")) + 1
        assert (b"\r\n" in out) == (b"\r\n" in data)


def test_unique_paths_dedupes_conflict_stages():
    assert _load().unique_paths(["b.py", "a.css", "a.css", "a.css"]) == ["a.css", "b.py"]
