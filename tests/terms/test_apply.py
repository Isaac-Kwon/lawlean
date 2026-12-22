# SPDX-License-Identifier: Apache-2.0
"""judge(): the three outcomes, the policy, the worklist, and the golden counts of the holders-6122 candidates."""
import csv
import json

import pytest

from lawlean.terms import apply as ap
from lawlean.terms import load
from lawlean.terms.closure import Closure

from .conftest import FIX, make_data, rel, term, treaty_rel

LEX = {"국민": "국민", "사람": "사람", "외국인": "외국인", "재외국민": "재외국민", "누구든지": "누구든지", "법인": "법인", "모든 국민": "국민", "누구": "누구든지"}


def judge(d=None, **kw):
    d = d or make_data(**kw)
    return ap.Judge(d, Closure(d), LEX)


def test_statutory_relation_explains_and_inferred_is_provisional():
    j = judge()
    r = j.judge("L000001.A1", "재외국민", "L000001.A2", "사람")
    assert r["rel_outcome"] == "explained_by_relation" and r["rel_status"] == "statutory" and r["rel_effect"] == "narrower"
    assert r["rel_ids"] == "TR-4; TR-1" and r["rel_queue"] == "no"
    r = j.judge("L000001.A1", "외국인", "L000001.A2", "사람")
    assert r["rel_outcome"] == "explained_inferred_provisional" and r["rel_status"] == "inferred" and r["rel_queue"] == "yes"


def test_policy_decides_whether_inferred_is_provisional():
    r = judge(policy={"inferred_outcome": "explained"}).judge("L000001.A1", "외국인", "L000001.A2", "사람")
    assert r["rel_outcome"] == "explained_by_relation" and r["rel_status"] == "inferred" and r["rel_queue"] == "no"
    r = judge(policy={"inferred_review_queue": False}).judge("L000001.A1", "외국인", "L000001.A2", "사람")
    assert r["rel_outcome"] == "explained_inferred_provisional" and r["rel_queue"] == "no"


def test_same_class_distinct_and_wider():
    j = judge()
    assert j.judge("L000001.A1", "국민", "L000001.A2", "모든 국민")["rel_effect"] == "same_class"
    assert j.judge("L000001.A1", "국민", "L000001.A2", "외국인")["rel_effect"] == "distinct"
    assert j.judge("L000001.A1", "사람", "L000001.A2", "국민")["rel_effect"] == "wider"


def test_scoped_sense_resolves_by_unit_law_and_family():
    d = make_data()
    j = ap.Judge(d, Closure(d), LEX)
    assert j.resolve("L000001.A5", "재외국민") == ["재외국민@L000001"]
    assert j.resolve("L000002.A5", "재외국민") == ["?재외국민"]            # no sense for this law
    assert j.resolve("L000002.A5", "국민") == ["국민"]


def test_open_relation_comes_first_and_keeps_its_status():
    disputed = rel("TR-5", "disjoint", "국민", "법인", "disputed", scope={"type": "law", "uid": "L000001"},
                   readings=[{"id": "a", "type": "disjoint", "reported": []}, {"id": "b", "type": "overlap", "reported": []}])
    j = judge(make_data(extra_rels=[disputed], policy={}))
    r = j.judge("L000001.A1", "국민", "L000001.A2", "법인")
    assert r["rel_outcome"] == "open_relation" and r["rel_status"] == "disputed" and r["rel_ids"] == "TR-5"
    assert j.judge("L000002.A1", "국민", "L000002.A2", "법인")["rel_outcome"] == "no_relation"        # outside its scope: the relation does not apply


def test_treaty_extension_is_inferred_so_the_outcome_is_provisional_and_names_it():
    d = make_data(extra_rels=[treaty_rel("TR-6", scope={"type": "unit", "uid": "L000001.A2"})])
    assert d.rel("TR-6").status == "inferred"
    r = ap.Judge(d, Closure(d), LEX).judge("L000001.A2", "국민", "L000001.A3", "누구든지")
    assert r["rel_outcome"] == "explained_inferred_provisional" and "TR-6" in r["rel_ids"] and "treaty_extension" in r["rel_effect"] and r["rel_queue"] == "yes"
    r = ap.Judge(d, Closure(d), LEX).judge("L000001.A5", "국민", "L000001.A3", "누구든지")      # outside the unit the extension does not apply
    assert "TR-6" not in r["rel_ids"]


def test_a_treaty_extension_left_unknown_by_policy_opens_the_row():
    d = make_data(extra_rels=[treaty_rel("TR-6", scope={"type": "unit", "uid": "L000001.A2"})], policy={"treaty_status": "unknown"})
    r = ap.Judge(d, Closure(d), LEX).judge("L000001.A2", "국민", "L000001.A3", "누구든지")
    assert r["rel_outcome"] == "open_relation" and r["rel_status"] == "unknown"


def test_no_relation_goes_to_the_worklist_ordered_by_count():
    j = judge()
    rows = [{"uid_a": "L000001.A1", "holder_a": "국민", "uid_b": "L000001.A2", "holder_b": "법인", "scope": "same_article"}] * 2 + [
        {"uid_a": "L000001.A1", "holder_a": "외국인", "uid_b": "L000001.A3", "holder_b": "법인", "scope": "same_article"}]
    out, work = ap.apply_rows(j, rows)
    assert [o["rel_outcome"] for o in out] == ["no_relation"] * 3 and [o["rel_queue"] for o in out] == ["yes"] * 3
    assert work[0]["term_a"] == "국민" and work[0]["candidates"] == 2 and work[1]["candidates"] == 1


def test_a_term_missing_from_the_layer_is_a_worklist_row_not_a_dropped_candidate():
    j = judge()
    rows = [{"uid_a": "L000009.A1", "holder_a": "재외국민", "uid_b": "L000009.A2", "holder_b": "사람", "scope": ""}]
    out, work = ap.apply_rows(j, rows)
    assert len(out) == 1 and out[0]["rel_outcome"] == "no_relation" and work[0]["kind"] == "term"


def test_sibling_outlier_hint_is_a_policy():
    r = judge().judge("L000001.A1", "재외국민", "L000001.A2", "사람", "same_article")
    assert r["sibling_outlier"] == "candidate" and r["rel_queue"] == "yes"
    r = judge(policy={"sibling_outlier": "off"}).judge("L000001.A1", "재외국민", "L000001.A2", "사람", "same_article")
    assert r["sibling_outlier"] == "" and r["rel_queue"] == "no"


def test_no_row_is_dropped_and_input_columns_are_kept():
    j = judge()
    rows = [{"rank": "1", "uid_a": "L000001.A1", "holder_a": "국민", "uid_b": "L000001.A2", "holder_b": "사람", "scope": "x", "extra": "keep"}]
    out, _ = ap.apply_rows(j, rows)
    assert out[0]["extra"] == "keep" and all(c in out[0] for c in ap.COLUMNS)
    s = ap.summarize(out)
    assert sum(s["candidates"].values()) == 1


@pytest.fixture(scope="module")
def seed_judge():
    d = load.load_data()
    return ap.Judge(d, Closure(d))


def read(p):
    with p.open(encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh, delimiter="\t"))


def test_golden_counts_of_the_holders_candidates_with_the_seed(seed_judge):
    """63 candidates. The prototype seed gave 54 explained (10 statutory, 44 inferred) / 9 open / 0 without a relation. With TR-0035
    dropped and the treaty extensions inferred: 57 explained (10 statutory, 47 provisional), 4 open, 2 without a relation."""
    out, work = ap.apply_rows(seed_judge, read(FIX / "holders_candidates.tsv"))
    s = ap.summarize(out)
    assert len(out) == 63
    assert s["candidates"] == {"explained_by_relation/statutory": 10, "explained_inferred_provisional/inferred": 47,
                               "open_relation/disputed": 3, "open_relation/unknown": 1, "no_relation": 2}
    open_ids = {i for o in out if o["rel_outcome"] == "open_relation" for i in o["rel_ids"].split("; ")}
    assert "TR-0059" in open_ids
    treaty = [o for o in out if "TR-0136" in o["rel_ids"] or "TR-0137" in o["rel_ids"] or "TR-0138" in o["rel_ids"]]
    assert treaty and all(o["rel_outcome"] == "explained_inferred_provisional" and "treaty_extension" in o["rel_effect"] for o in treaty)
    gap = [o for o in out if o["uid_a"] == "L010444.A35.P1"]                     # 가족관계등록법 35②: TR-0035 is not recorded, so nothing explains it
    assert gap and all(o["rel_outcome"] == "no_relation" and o["rel_ids"] == "" for o in gap)
    assert {w["term_a"] for w in work} == {"재외국민@L010444"} and work[0]["candidates"] == 2


def test_low_priority_rows_are_tagged_too(seed_judge):
    out, _ = ap.apply_rows(seed_judge, read(FIX / "holders_low_priority.tsv"))
    assert len(out) == 12 and all(o["rel_outcome"] in ap.OUTCOMES for o in out)
