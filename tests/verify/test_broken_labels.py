# SPDX-License-Identifier: Apache-2.0
"""Hand labels of broken references (G7.1): shape, and the regression check against a graph run."""
import json
import os
import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from lawlean.verify import broken  # noqa: E402


def test_label_file_shape():
    labels = broken.read_labels()
    assert len(labels) == 208 and len({l["key"] for l in labels}) == 208
    assert {l["set"] for l in labels} == {"broken"}
    assert {l["expect"] for l in labels} == {"flagged", "cleared", "withdrawn"}
    assert all(len(l["key"].split("|")) == 3 for l in labels)
    verdicts = Counter(l["verdict"] for l in labels)
    assert verdicts["GENUINE_DELETED"] + verdicts["GENUINE_MISSING"] == 63
    assert all(l["expect"] == "flagged" for l in labels if l["verdict"].startswith("GENUINE"))
    assert all(l["expect"] == "withdrawn" for l in labels if l["verdict"] in ("PARSER_MISSING_UNIT", "INTENTIONAL_OLD"))


def test_outcome_rules():
    lab = lambda e: {"key": "S|제1조|T", "expect": e}  # noqa: E731
    row = lambda g: {"S", "제1조"} and {("S", "제1조"): [{"target": "T", "grade": g}]}  # noqa: E731
    assert broken.outcome(lab("flagged"), row("confirmed")) == "kept" and broken.outcome(lab("flagged"), {}) == "lost"
    assert broken.outcome(lab("cleared"), {}) == "cleared" and broken.outcome(lab("cleared"), row("candidate")) == "residue"
    assert broken.outcome(lab("withdrawn"), row("withdrawn")) == "graded_withdrawn"
    assert broken.outcome(lab("withdrawn"), row("likely")) == "not_withdrawn"


@pytest.mark.skipif("LAWLEAN_BROKEN_CSV" not in os.environ, reason="needs analysis/broken_refs.csv of a G7 run")
def test_regression_against_a_run():
    """LAWLEAN_BROKEN_CSV=<run>/analysis/broken_refs.csv: every genuine row but the listed one stays flagged, every
    wrong reading is gone except the listed residue, and a withdrawn-expected row that stays is graded withdrawn."""
    res = broken.check(broken.read_labels(), broken.flagged_from_csv(os.environ["LAWLEAN_BROKEN_CSV"]), True)
    assert res["lost"] == ["L001616.A53.P2|같은 조 제2항|L001616.A44.P2"]
    listed = {l["key"] for l in broken.read_labels() if l.get("residue")}
    assert {k for k, _ in res["residue"]} <= listed
    flagged = broken.flagged_from_csv(os.environ["LAWLEAN_BROKEN_CSV"])
    stays = [l["key"] for l in broken.read_labels() if broken.outcome(l, flagged) == "not_withdrawn"]
    assert stays == ["L008775.A9.P6|제3항|L008775.A9.P3"]   # a move note in the unit text, no cue the rules read
