# SPDX-License-Identifier: Apache-2.0
"""TX3: the generated Lean constants of 소득세법 제55조 are the corpus table (byte-identical regeneration), and the Tax modules
hold no `sorry` and no `axiom`."""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from lawlean.tax import leanspec, ratetable, units

ROOT = Path(__file__).resolve().parents[2]
DATA = next((p / "data" for p in ROOT.parents if (p / "data" / "legalize-kr").is_dir()), None)
TAX = ROOT / "lean" / "Lawlean" / "Tax"


@pytest.mark.skipif(DATA is None, reason="pinned corpus not present")
def test_generated_file_is_the_regenerated_text():
    assert leanspec.OUT.read_text(encoding="utf-8") == leanspec.generate(DATA)


@pytest.mark.skipif(DATA is None, reason="pinned corpus not present")
def test_every_number_in_the_generated_file_comes_from_the_table():
    rows = leanspec.table(DATA)
    text = leanspec.OUT.read_text(encoding="utf-8")
    for r in rows:
        assert f"base := {r['base']}," in text and f"rateNum := {r['rate_num']}, rateDen := {r['rate_den']}" in text
    assert len(re.findall(r"theorem continuity_\d+", text)) == len(rows) - 1


def test_no_sorry_no_axiom_in_the_tax_modules():
    for f in TAX.rglob("*.lean"):
        body = re.sub(r"/-.*?-/", "", f.read_text(encoding="utf-8"), flags=re.S)
        body = re.sub(r"--.*", "", body)
        assert not re.search(r"\bsorry\b|^\s*axiom\b|native_decide", body, re.M), f
