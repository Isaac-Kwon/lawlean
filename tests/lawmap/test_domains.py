# SPDX-License-Identifier: Apache-2.0
from pathlib import Path

import pytest

from lawlean.lawmap import build, domains as dm

DATA = Path(__file__).resolve().parents[2]
for _p in DATA.parents:
    if (_p / "data" / "legalize-kr" / "kr").is_dir():
        CORPUS = _p / "data" / "legalize-kr"
        break
else:
    CORPUS = None


def test_unknown_ministry_is_an_error_not_other():
    with pytest.raises(dm.UnmappedMinistry):
        dm.map_ministry("존재하지않는부")


def test_renames_map_to_the_successor_domain():
    assert dm.map_ministry("건설교통부").domain == dm.map_ministry("국토교통부").domain == "land_transport"
    assert dm.map_ministry("보건복지부1").current == "보건복지부"
    assert dm.map_ministry("노동부").domain == "labour"
    for old, (new, rel, why) in dm.RENAMES.items():
        assert rel in ("renamed", "variant") and why
        assert dm.map_ministry(old).domain == dm.map_ministry(new).domain


def test_every_rule_domain_exists():
    for key, domain, why in dm.DOMAIN_RULES:
        assert domain in dm.DOMAINS and why
    for key, domain, why in dm.KIND_RULES:
        assert domain in dm.DOMAINS


def test_table_rows_have_reasons_and_known_domains():
    t = dm.load_table()
    assert t
    for r in t.values():
        assert r.domain in dm.DOMAINS and r.reason and r.rule


def test_committed_table_header_records_source_and_method():
    head = [ln for ln in dm.TABLE.read_text(encoding="utf-8").splitlines() if ln.startswith("#")]
    text = "\n".join(head)
    assert "source:" in text and "method:" in text and "430ea6e8" in text


@pytest.mark.skipif(CORPUS is None, reason="pinned corpus not on this machine")
def test_every_ministry_at_the_pin_is_mapped_and_table_is_current():
    commit, counts = dm.pinned_ministries(CORPUS)
    assert commit.startswith("430ea6e8"), "the checkout moved off the pin"
    table = dm.load_table()
    missing = sorted(set(counts) - set(table))
    assert not missing, f"ministries at the pin without a table row: {missing}"
    extra = sorted(set(table) - set(counts))
    assert not extra, f"table rows for ministries not at the pin: {extra}"
    assert dm.TABLE.read_text(encoding="utf-8") == dm.render_table(counts, commit)   # made by the rules, not by hand


def laws():
    return [
        {"uid": "L1", "kind": "법률", "ministries": ["국토교통부"]},
        {"uid": "L2", "kind": "대통령령", "ministries": [], "parent_uid": "L1"},
        {"uid": "L3", "kind": "건설부령", "ministries": []},
        {"uid": "L4", "kind": "법률", "ministries": []},
        {"uid": "L5", "kind": "대통령령", "ministries": ["법무부"]},
        {"uid": "L6", "kind": "군정법령", "ministries": []},
        {"uid": "L7", "kind": "법률", "ministries": []},
        {"uid": "L8", "kind": "대통령령", "ministries": [], "parent_uid": "L7"},
    ]


def test_domain_fallback_order():
    ls = laws()
    table = dm.load_table()
    parent = {x["uid"]: x.get("parent_uid") for x in ls}
    parent["L4"] = None
    got = build.assign_domains(ls, parent, table)
    assert got["L1"]["source"] == "ministry" and got["L1"]["domain"] == "land_transport"
    assert got["L2"]["source"] == "parent" and got["L2"]["domain"] == "land_transport"
    assert got["L3"]["source"] == "kind" and got["L3"]["domain"] == "land_transport"
    assert got["L6"]["domain"] == "legacy_orders"
    assert got["L4"]["domain"] == "unassigned" and got["L7"]["domain"] == "unassigned"
    assert all(g["domain"] in dm.DOMAINS for g in got.values())          # every law has a domain


def test_family_fills_a_ministryless_parent():
    ls = [{"uid": "L1", "kind": "법률", "ministries": []}, {"uid": "L2", "kind": "대통령령", "ministries": ["교육부"], "parent_uid": "L1"}]
    got = build.assign_domains(ls, {"L1": None, "L2": "L1"}, dm.load_table())
    assert got["L1"]["source"] == "family" and got["L1"]["domain"] == "education_culture"


def test_law_with_unmapped_ministry_fails():
    with pytest.raises(dm.UnmappedMinistry):
        build.assign_domains([{"uid": "L1", "kind": "법률", "ministries": ["새로생긴부"]}], {"L1": None}, dm.load_table())
