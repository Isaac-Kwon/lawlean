# SPDX-License-Identifier: Apache-2.0
"""The review list: its criterion, its file, and that a listed clause is not silently taken as constitutive."""
import pytest

from lawlean.annot import irscore, readings, readings_review as review

LIMIT = "행정기관은 법률에 근거하지 아니한 규제로 국민의 권리를 제한하거나 의무를 "


def test_criterion():
    assert review.criterion("L001444.A37.P2", "", "침해할 수 없다") == "constitution"
    assert review.criterion("L001360.A4.P3", LIMIT, "부과할 수 없다") == "public_limit"
    assert review.criterion("L000001.A1", "국가는 국민의 자유를 ", "침해할 수 없다") == "public_limit"
    assert review.criterion("L000001.A1", "신탁행위로 위탁자의 권리를 ", "제한할 수 없다") == ""      # no public body
    assert review.criterion("L000001.A1", "장관은 처분을 ", "할 수 없다") == ""


def rec(uid="L001444.A1", value="no_power", source="hs2"):
    return {"uid": uid, "start": 0, "end": 2, "text_sha256": "a" * 64, "span_text": "없다", "codebook": "hs2-cannot",
            "labels": {"label": value}, "tier": "silver", "facets": {"function": "rule", "bearer": None},
            "lineage": {"source": source, "copied_from": None}}


def row(status="needs_owner", ir_kind="", decided=""):
    return {"uid": "L001444.A1", "start": "0", "end": "2", "text_sha256": "a" * 64, "law": "법", "reading": "no_power",
            "span_text": "없다", "sentence": "없다", "criterion": "constitution", "reason": "r", "status": status,
            "ir_kind": ir_kind, "decided": decided}


def grouped(listed):
    t = readings.Table(readings.read_rows(), review=listed)
    return irscore.group_labels([rec()], t)[("L001444.A1", 0, 2, "a" * 64)]


def test_listed_clause_has_no_default_until_decided():
    open_ = grouped([row()])
    assert open_["needs_owner"] and open_["reading"] == "none"
    confirmed = grouped([row("decided", "constitutive", "2027-01-02")])
    assert not confirmed["needs_owner"] and confirmed["rows"][0]["ir_kinds"] == "constitutive"
    breachable = grouped([row("decided", "prohibition", "2027-01-02")])
    assert breachable["reading"] == "no_power" and breachable["rows"][0]["ir_kinds"] == "prohibition"
    assert breachable["rows"][0]["violated_by"] == "yes"
    assert not grouped([])["needs_owner"]


def test_file_round_trip_keeps_decisions(tmp_path):
    p = tmp_path / "list.tsv"
    p.write_text(review.dump([row("decided", "prohibition", "2027-01-02")]), encoding="utf-8")
    old = review.read(p)
    assert review.keep_decisions([row()], old)[0]["ir_kind"] == "prohibition"
    assert review.keep_decisions([], old) == old
    p.write_text(review.dump([row("decided")]), encoding="utf-8")
    with pytest.raises(ValueError):
        review.read(p)


def test_shipped_list_is_decided_and_starts_with_the_constitution():
    rows = review.read()
    assert rows and rows[0]["criterion"] == "constitution" and not review.problems(rows)
    assert {r["status"] for r in rows} == {"decided"} and {r["decided"] for r in rows} == {"2026-12-25"}
    kinds = [r["ir_kind"] for r in rows]
    assert (kinds.count("prohibition"), kinds.count("constitutive")) == (7, 10)
    by = {r["uid"]: r["ir_kind"] for r in rows}
    assert by["L001444.A37.P2"] == "prohibition" and by["L001444.A70"] == "constitutive"
