# SPDX-License-Identifier: Apache-2.0
"""TD6 judges polarity from the reading of the labelled clause; without one it is unchanged."""
import pytest

from lawlean.annot import readings
from lawlean.lean import transdefects as TD


def norm(kind, act="¬ ∃ e. 훼손(e)"):
    return {"id": "A1.N1", "src": "L000001.A1.P1", "kind": kind, "vars": ["x"], "subject": "사업자(x)", "cond": "⊤",
            "act": act}


def td6(kind, reading, act="¬ ∃ e. 훼손(e)"):
    return [f for f in TD.norm_findings(norm(kind, act), reading) if f["class"] == "TD6"]


@pytest.mark.parametrize("reading", readings.READINGS)
@pytest.mark.parametrize("kind", TD.DUTY)
def test_negated_act_is_a_defect_only_under_prohibition(reading, kind):
    got = td6(kind, reading)
    assert bool(got) == (reading == "prohibition")
    if got:
        assert got[0]["detail"] == f"negated act under {kind} (reading prohibition)"


@pytest.mark.parametrize("reading", (None, *readings.READINGS))
def test_positive_act_is_never_flagged(reading):
    assert td6("prohibition", reading, "∃ e. 훼손(e)") == []


@pytest.mark.parametrize("kind", ("obligation", "prohibition", "power"))
def test_without_a_reading_as_before(kind):
    assert [f["detail"] for f in td6(kind, None)] == ([f"negated act under {kind}"] if kind in TD.DUTY else [])


def test_status_rows_take_readings_by_norm_id():
    docs = {"L000001": {"law": "L000001", "vocab": [], "norms": [norm("prohibition")]}}
    assert TD.status_rows(docs)[0][0]["classes"].get("TD6") == 1
    assert "TD6" not in TD.status_rows(docs, readings={"L000001.A1.N1": "no_power"})[0][0]["classes"]
    assert TD.status_rows(docs, readings={"L000001.A1.N1": "prohibition"})[0][0]["classes"]["TD6"] == 1
    assert "TD6" not in TD.DEFAULT_GATE and not TD.POLARITY_GATES
