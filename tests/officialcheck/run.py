# SPDX-License-Identifier: Apache-2.0
"""Run one analysis in-process and read its outputs."""
import json

from lawlean.officialcheck import job as jobs
from lawlean.platform import view


def analyse(func, tmp_path, graph, cache, **kw):
    dest = tmp_path / "out"
    with jobs.Job(dest, graph, cache, kw.pop("data", tmp_path / "data"), settle=0, **kw) as job:
        func(job)
    doc = view.load(dest)
    assert doc is not None and not view.validate(doc)
    assert {s["id"] for s in doc["steps"]} and any(v["kind"] == "table" for v in doc["views"])
    for o in doc["outputs"]:
        assert (dest / o["path"]).is_file()
    return job, dest


def rows(dest, name="rows.jsonl"):
    return [json.loads(x) for x in (dest / name).read_text(encoding="utf-8").splitlines() if x]
