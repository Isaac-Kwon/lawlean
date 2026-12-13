# SPDX-License-Identifier: Apache-2.0
"""A reader run writes view.json (docs/contracts/view.md)."""
from lawlean.platform import view


def test_reader_run_writes_the_view(tiny, tmp_path):
    from lawlean.reader import common, impact
    cfg = {"graph": tiny["graph"], "analyses": None, "max_depth": 3, "cap": 300, "today": "2026-12-09", "checks": []}
    res = impact.run(cfg, lambda n: tmp_path / n, {}, lambda s: None)
    assert common.write_view(tmp_path, "reader_impact", "Amendment impact index (RE3)", res)
    doc = view.load(tmp_path)
    assert doc["stage"] == "reader_impact" and {o["id"] for o in doc["outputs"]} >= {"impact_articles", "impact_units"}
    assert doc["steps"][0]["counts"] and any(v["kind"] == "counts" for v in doc["views"])
