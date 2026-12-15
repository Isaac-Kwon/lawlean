# SPDX-License-Identifier: Apache-2.0
"""`lawlean-cli pipeline official`: runs the official-data steps, skips a step whose data is missing, stops on a real failure."""
import pytest

from lawlean.cli import pipeline, schema
from lawlean.platform import config, executor, stages


def test_official_is_a_native_pipeline_of_the_registry():
    cmd = schema.find("pipeline", "official")
    assert cmd.kind == "native" and cmd.resource_class != "llm"
    steps = schema.PIPELINES["official"][1]
    assert steps[:2] == ["lawgo_build", "lawgo_reconcile"]
    assert steps[2:] == [s.id for s in stages.STAGES if s.id.startswith("official_")]
    assert "skipped" in cmd.description and "건너뛰" in cmd.description_ko


def test_a_step_without_its_data_is_skipped_and_the_rest_run(isolated, capsys, monkeypatch):
    cfg = config.load()
    seen = []

    def fake(cfg, sid, params, *a, **k):
        seen.append(sid)
        if sid == "lawgo_reconcile":
            raise executor.StageError("missing_input: lawgo_reconcile needs laws from 01_enumerate; run that stage")
        raise AssertionError(sid)

    monkeypatch.setattr(executor, "execute", fake)
    assert pipeline.run(cfg, schema.find("pipeline", "official"), {}, quiet=True) == 0
    err = capsys.readouterr().err
    assert seen == ["lawgo_reconcile"]                             # lawgo_build has no collected data: skipped before running
    assert "lawgo_build skipped: no collected law.go.kr answers" in err
    assert "lawgo_reconcile skipped: lawgo_reconcile needs laws" in err


def test_other_failures_still_stop_the_sequence(isolated, monkeypatch):
    cfg = config.load()
    (cfg.data / "collection" / "lawgo-api").mkdir(parents=True)
    (cfg.data / "collection" / "lawgo-api" / "x").write_text("1", encoding="utf-8")

    def boom(*a, **k):
        raise executor.StageError("pin_mismatch: legalize-kr")

    monkeypatch.setattr(executor, "execute", boom)
    with pytest.raises(executor.StageError, match="pin_mismatch"):
        pipeline.run(cfg, schema.find("pipeline", "official"), {}, quiet=True)


def test_reader_similar_without_a_query_is_skipped_not_failed(isolated, capsys, monkeypatch):
    cfg = config.load()
    seen = []
    monkeypatch.setattr(schema, "PIPELINES", {"official": ("x", ["tool_analysis_reader_similar"])})
    monkeypatch.setattr(schema, "SKIP_MISSING", ())              # skipping for no query does not depend on the pipeline kind
    monkeypatch.setattr(executor, "execute", lambda *a, **k: seen.append(a[1]))
    assert pipeline.run(cfg, schema.find("pipeline", "official"), {}, quiet=True) == 0
    assert seen == []
    assert "tool_analysis_reader_similar skipped: no query given" in capsys.readouterr().err
    assert pipeline.skip_reason(cfg, "tool_analysis_reader_similar", {"article": ["L000001-1"]}) is None
