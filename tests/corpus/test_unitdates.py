# SPDX-License-Identifier: Apache-2.0
"""XK1: per-unit in-force flag, staged articles of the 2026-12-12 set, version-order oddities, F7 staged request list.

The staged dates are fixture values (2027-01-01): the real 조문시행일자 sit in the law.go.kr cache of the main host. The
unit text and ids come from the pinned corpus (read only); tests skip when it is absent.
"""
import json
from pathlib import Path

import pytest

from lawlean.corpus import inforce, unitdates
from lawlean.corpus.ids import make_uid
from lawlean.corpus.parse import parse_file

KR = Path(__file__).resolve().parents[4] / "data" / "legalize-kr" / "kr"
pytestmark = pytest.mark.skipif(not KR.is_dir(), reason="pinned corpus not available")
DATE = "20261212"
FUTURE = "20270101"

# law -> staged article numbers (num, branch) of the staged-article set (not yet in force on 2026-12-12) that the pinned text holds
STAGED = {
    "형사소송법": [(59, 3), (197, 4), (260, 0), (261, 0)],
    "행정소송법": [(9, 0), (10, 0)],
    "질서위반행위규제법": [(25, 0)],
    "법원조직법": [(10, 0)],
    "국세기본법": [(2, 0), (21, 0)],
}


def units_of(name):
    doc = parse_file(KR / name / "법률.md")
    law_id = str(doc["meta"]["법령ID"])
    out = []

    def rec(node, parts):
        p = parts + [(node["kind"], node["num"], node["branch"])]
        out.append({"uid": make_uid(law_id, p), "law_uid": "L" + law_id})
        for c in node["children"]:
            rec(c, p)

    for a in doc["articles"]:
        rec(a, [])
    return doc, out


def rows_for(name, nums, units):
    law_id = "L" + str(parse_file(KR / name / "법률.md")["meta"]["법령ID"])
    return [{"uid": make_uid(law_id[1:], [("article", n, b)]), "law": law_id, "effective": FUTURE} for n, b in nums]


@pytest.mark.parametrize("name", sorted(STAGED))
def test_staged_articles_flagged_not_in_force(name):
    doc, units = units_of(name)
    nums = STAGED[name]
    rows = rows_for(name, nums, units)
    existing = {u["uid"] for u in units}
    rows = [r for r in rows if r["uid"] in existing]          # the pinned text may lack an article
    assert rows, f"no staged article of {name} in the pinned text"
    flags = unitdates.flag_units(units, rows, None, DATE)
    staged = {r["uid"] for r in rows}
    for u in units:
        art = unitdates.article_of(u["uid"])
        if art in staged:
            assert flags[u["uid"]]["in_force"] is False
            assert flags[u["uid"]]["effective"] == "2027-01-01"
            assert unitdates.header_note(flags[u["uid"]]).startswith("not yet in force")
        else:
            assert u["uid"] not in flags                       # no date known: no flag
    assert {r["uid"] for r in unitdates.staged_articles(rows, DATE)} == staged


def test_articles_dated_before_are_in_force():
    flags = unitdates.flag_units([{"uid": "L1.A1"}, {"uid": "L1.A1.P1"}],
                                 [{"uid": "L1.A1", "effective": "20200101"}], None, DATE)
    assert flags["L1.A1.P1"] == {"in_force": True, "effective": "2020-01-01", "basis": "article"}
    assert unitdates.header_note(flags["L1.A1"]) == ""
    assert unitdates.flag_status("99991231", DATE) is None and unitdates.flag_status("", DATE) is None


def test_annotate_is_additive():
    u = [{"uid": "L1.A1", "text": "x"}, {"uid": "L1.A2"}]
    n = unitdates.annotate(u, {"L1.A1": {"in_force": False, "effective": "2027-01-01", "basis": "article"}})
    assert n == 1 and u[0]["in_force"] is False and "in_force" not in u[1]
    assert u[0]["flag_basis"] == "article" and "flag_basis" not in u[1]


def frontmatter(name):
    meta = parse_file(KR / name / "법률.md")["meta"]
    return str(meta["법령MST"]), str(meta["시행일자"]).replace("-", "")


@pytest.mark.parametrize("name", ["상법", "국가공무원법", "지방공무원법"])
def test_version_order_oddity_is_decided_by_effective_date(name):
    mst, ef = frontmatter(name)
    # a later MST that takes effect earlier than the pinned one (the oddity), and one that takes effect after the date
    rows = [{"mst": mst, "ef": ef, "promulgated": "20200101", "no": "1", "code": "", "amend": "", "title": name},
            {"mst": str(int(mst) + 1000), "ef": "20000101", "promulgated": "20300101", "no": "2", "code": "",
             "amend": "", "title": name},
            {"mst": str(int(mst) + 2000), "ef": "20271231", "promulgated": "20261201", "no": "3", "code": "",
             "amend": "", "title": name}]
    sel = inforce.select_versions(rows, DATE)
    if ef <= DATE:
        assert sel["mst"] == mst
    else:
        assert sel["mst"] == str(int(mst) + 1000)             # the pinned text is the staged one
    # law-level fallback: every version later than the date -> units flagged by the law
    later = [r for r in rows if r["ef"] > DATE]
    flags = unitdates.flag_units([{"uid": "L9.A1", "law_uid": "L9"}], [], {"L9": later}, DATE)
    assert flags["L9.A1"]["in_force"] is False and flags["L9.A1"]["basis"] == "law"
    assert unitdates.flag_units([{"uid": "L9.A1", "law_uid": "L9"}], [], {"L9": rows}, DATE) == {}


def test_staged_request_list_covers_same_mst_laws():
    laws = [{"uid": "L000010", "law_id": "000010", "mst": "5", "title": "A", "effective": "2026-10-02", "file": "kr/A/법률.md",
             "n_articles": 3, "kind": "법률"},
            {"uid": "L000011", "law_id": "000011", "mst": "6", "title": "B", "effective": "2026-10-02", "file": "kr/B/법률.md",
             "n_articles": 3, "kind": "법률"}]
    versions = {"000010": [{"mst": "5", "ef": "20261002", "promulgated": "20260901", "no": "1", "code": "", "amend": "", "title": "A"}],
                "000011": [{"mst": "6", "ef": "20261002", "promulgated": "20260901", "no": "1", "code": "", "amend": "", "title": "B"}]}
    base = inforce.plan(laws, versions, "20261212")
    assert base == []                                          # same MST, nothing listed before XK1
    staged = {"L000010": ["L000010.A260", "L000010.A261"]}
    extra = inforce.plan_staged(laws, versions, staged, "20261212")
    rows = inforce.merge_plans(base, extra)
    assert [r["uid"] for r in rows] == ["L000010"]
    r = rows[0]
    assert (r["reason"], r["mst"], r["ef"], r["need_overlay"], r["same_mst"]) == (["staged_articles"], "5", "20261002", True, True)
    assert json.loads(json.dumps(r))["staged_articles"] == ["L000010.A260", "L000010.A261"]


def test_export_unit_record_carries_optional_flag():
    from lawlean.export.build import _unit_record
    base = {"uid": "L1.A1", "kind": "article", "title": "t", "text": "x"}
    assert set(_unit_record(base)) == {"uid", "hash"}
    rec = _unit_record({**base, "in_force": False, "effective": "2027-01-01"})
    assert rec["in_force"] is False and rec["effective"] == "2027-01-01"
    assert _unit_record({**base, "in_force": True, "effective": "2020-01-01"}) == _unit_record(base)
    schema = json.loads((Path(__file__).resolve().parents[2] / "schemas" / "export.v2.json").read_text(encoding="utf-8"))
    import jsonschema
    jsonschema.validate(rec, {"$ref": "#/$defs/unit", "$defs": schema["$defs"]})
