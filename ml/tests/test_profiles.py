# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from pathlib import Path

import pytest

from lawlean_ml import experiment, profiles

EXAMPLE = Path(__file__).resolve().parents[1] / "profiles.example.toml"


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in ("LAWLEAN_ML_PROFILE", "LAWLEAN_ML_MACHINE", "LAWLEAN_ML_PROFILES"):
        monkeypatch.delenv(k, raising=False)


def test_example_file_loads_and_selects(monkeypatch):
    assert {m["profile"] for m in profiles.load_machines(EXAMPLE).values()} == {"local-12g", "large-unified"}
    monkeypatch.setenv("LAWLEAN_ML_MACHINE", "example-server")
    assert profiles.current(path=EXAMPLE).name == "large-unified"
    monkeypatch.setenv("LAWLEAN_ML_PROFILE", "cpu")
    assert profiles.current(path=EXAMPLE).name == "cpu"


def test_errors():
    with pytest.raises(profiles.ProfileError):
        profiles.current()
    with pytest.raises(profiles.ProfileError):
        profiles.get("big-box")


def test_can_run():
    get = profiles.get
    assert profiles.can_run(get("local-12g"), get("cpu"))
    assert not profiles.can_run(get("legacy-15g"), get("local-12g"))     # no bf16
    assert not profiles.can_run(get("infer-10g"), get("local-12g"))


def test_experiment_record(tmp_path):
    rec = experiment.record("e1", "eval", "cpu", data=[{"run_id": "r1", "manifest_sha256": "0" * 64}],
                            libraries=["pytest"], scores={"answered": 1.0})
    assert rec["libraries"]["pytest"] and experiment.write(rec, tmp_path).is_file()
    assert "profile must be a profile name" in experiment.validate(dict(rec, profile="my-box"))
    bad = dict(rec, notes="written to C:" + "\\Users\\" + "someone\\x")
    assert any(e.startswith("privacy") for e in experiment.validate(bad))
    assert experiment.validate(dict(rec, host="x")) == ["unknown field host"]
