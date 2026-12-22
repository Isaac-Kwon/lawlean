# SPDX-License-Identifier: Apache-2.0
"""TX6: a tax_chain run's tax_view.json becomes analyses/tax/chain.json (no statute text, canonical, listed with provenance)."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "schemas"))
import validate  # noqa: E402

from lawlean.export import analyses, taxview  # noqa: E402

sys.path.insert(0, str(Path(__file__).parent))
from test_analyses import GOOD, build  # noqa: E402

FIXTURE = ROOT / "app" / "data" / "fixtures" / "export" / "analyses" / "tax" / "chain.json"
RUN = "20261220-101010-tax_chain-abcd"


def make_run(out: Path, status="succeeded", name=RUN, view=True) -> Path:
    run = out / "runs" / name
    run.mkdir(parents=True)
    (run / "manifest.json").write_text(json.dumps({"status": status, "code": {"commit": "c" * 40, "dirty": False},
                                                   "params": {"graph_run": "20261201-000000-graph-0000"}}), encoding="utf-8")
    if view:
        (run / "tax_view.json").write_text(FIXTURE.read_text(encoding="utf-8"), encoding="utf-8")
    return run


def keys(o, found):
    if isinstance(o, dict):
        for k, v in o.items():
            found.add(k)
            keys(v, found)
    elif isinstance(o, list):
        for v in o:
            keys(v, found)
    return found


def test_export_tax(tmp_path):
    make_run(tmp_path / "out")
    dest = tmp_path / "data"
    files, ref, run = taxview.export_tax(dest, tmp_path / "out", None, analyses.Log(None))
    assert run.name == RUN and files[0]["path"] == "tax/chain.json" and files[0]["family"] == "tax"
    assert ref["run_id"] == RUN and ref["stage"] == "tax_chain" and ref["code_commit"] == "c" * 40
    raw = (dest / "analyses" / "tax" / "chain.json").read_bytes()
    doc = json.loads(raw)
    assert raw.decode() == json.dumps(doc, ensure_ascii=False, sort_keys=True, separators=(",", ":")) + "\n"
    assert not keys(doc, set()) & taxview.TEXT_KEYS
    assert doc["meta"]["run"] == RUN and doc["spine"] and doc["tables"]


def test_check_analyses_accepts(tmp_path):
    make_run(tmp_path / "out")
    files, _, _ = taxview.export_tax(tmp_path / "scratch", tmp_path / "out", None, analyses.Log(None))
    data = (tmp_path / "scratch" / "analyses" / "tax" / "chain.json").read_text(encoding="utf-8")
    assert validate.check_analyses(build(tmp_path, {**GOOD, "tax/chain.json": data})) == 0


def test_adoption(tmp_path):
    out = tmp_path / "out"
    make_run(out, name="20261219-000000-tax_chain-aaaa")
    make_run(out, status="failed", name="20261220-000000-tax_chain-bbbb")
    make_run(out, name="20261221-000000-tax_chain-cccc", view=False)
    assert taxview.adopted_run(out).name == "20261219-000000-tax_chain-aaaa"
    with pytest.raises(analyses.ExportError):
        taxview.adopted_run(out, "20261221-000000-tax_chain-cccc")
    with pytest.raises(analyses.ExportError):
        taxview.adopted_run(tmp_path / "empty" if (tmp_path / "empty" / "runs").mkdir(parents=True) is None else out)
