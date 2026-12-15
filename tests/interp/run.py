# SPDX-License-Identifier: Apache-2.0
"""Run one interpretation analysis in-process and read its outputs."""
import importlib
import json
from types import SimpleNamespace

from lawlean.interp.job import IJob
from lawlean.platform import view

ARGS = dict(fields=None, threshold=None, index=None, findings=None, questions=None, top=None, min_amendments=None, runs=None)


def analyse(item, tmp_path, graph, cache, **kw):
    """`item`: module name of lawlean.interp (index, findings, ...); kw: job options and script arguments."""
    dest = tmp_path / "out"
    args = SimpleNamespace(**{**ARGS, **{k: kw.pop(k) for k in list(kw) if k in ARGS}})
    func = importlib.import_module("lawlean.interp." + item).run
    with IJob(dest, graph, cache, kw.pop("data", tmp_path / "data"), settle=0, **kw) as job:
        job.args = args
        func(job)
    doc = view.load(dest)
    assert doc is not None and not view.validate(doc)
    assert {s["id"] for s in doc["steps"]} and any(v["kind"] == "table" for v in doc["views"])
    for o in doc["outputs"]:
        assert (dest / o["path"]).is_file()
    return job, dest


def rows(dest, name="rows.jsonl"):
    return [json.loads(x) for x in (dest / name).read_text(encoding="utf-8").splitlines() if x]
