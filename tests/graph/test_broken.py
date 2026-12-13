# SPDX-License-Identifier: Apache-2.0
"""broken_refs.csv columns and grades (G7.2)."""
import csv
import json
import subprocess
import sys
from pathlib import Path

from lawlean.graph import broken as brk

sys.path.insert(0, str(Path(__file__).parent))
from test_overlay import ROOT, run, write  # noqa: E402


def g(**kw):
    base = dict(kind="deleted", via="ext", src_status="in_force", tgt_status="in_force", legacy=False, tgt_empty=False,
                tgt_in_image=False, old_cue=False)
    return brk.grade(**{**base, **kw})


def test_grade_rules_in_order():
    assert g() == ("confirmed", "deleted_target")
    assert g(kind="missing", via="ext+list") == ("confirmed", "missing_target_in_named_law")
    assert g(kind="missing", via="parent") == ("likely", "missing_target_in_parent_law")
    assert g(kind="missing", via="internal") == ("candidate", "missing_target_inside_one_law")
    assert g(legacy=True)[0] == "withdrawn" and g(legacy=True)[1] == "legacy_instrument"
    assert g(tgt_status="pending") == ("withdrawn", "text_not_in_force")
    assert g(src_status="unavailable") == ("withdrawn", "text_not_in_force")
    assert g(kind="missing", tgt_empty=True) == ("withdrawn", "target_law_without_articles")
    assert g(kind="missing", tgt_in_image=True) == ("withdrawn", "items_in_image_or_table")
    assert g(old_cue=True) == ("withdrawn", "pre_amendment_wording")
    assert g(kind="missing", old_cue=True)[0] != "withdrawn"        # the cue matters for deleted targets only


def test_helpers():
    assert brk.kind_of("삭제된 조문") == "deleted" and brk.kind_of("없는 단위") == "missing"
    assert brk.is_legacy("1947-12-31", "법률") and not brk.is_legacy("1948-07-17", "법률")
    assert brk.is_legacy("2000-01-01", "군정법령") and not brk.is_legacy("", "법률")
    assert brk.has_old_cue("법률 제1호로 개정되기 전의 제5조", 15, "제5조") and not brk.has_old_cue("제5조에 따라", 0, "제5조")
    assert brk.in_image_or_table(["가. <img src=x>"]) and not brk.in_image_or_table(["가. 글"])
    deleted = {"L1.A5"}
    assert brk.is_broken({"kind": "ref", "dst": "L1.A5.P1"}, deleted) == "삭제된 조문"
    assert brk.is_broken({"kind": "ref", "dst": "L1", "dst_missing": "L1.A9"}, deleted) == "없는 단위"
    assert brk.is_broken({"kind": "nonref", "dst": "L1.A5"}, deleted) is None
    assert brk.is_broken({"kind": "ref", "dst": "L1.A4"}, deleted) is None


def test_columns_on_a_small_corpus(tmp_path):
    repo, out = tmp_path / "repo", tmp_path / "out"
    src = ("##### 제1조 (목적)\n\n「대상법」 제2조 및 「대상법」 제9조에 따른다.\n\n##### 제2조\n\n"
           "「미래법」 제2조에 따른다.\n")
    write(repo, "원법", "원법", "000001", src)
    write(repo, "대상법", "대상법", "000002", "##### 제1조 (목적)\n\n목적이다.\n\n##### 제2조\n\n삭제 <2020.1.1>\n")
    write(repo, "미래법", "미래법", "000003", "##### 제1조 (목적)\n\n목적이다.\n\n##### 제2조\n\n삭제 <2027.1.1>\n",
          eff="2027-03-01")
    write(repo, "옛법", "옛법", "000004", "##### 제1조 (목적)\n\n「대상법」 제2조에 따른다.\n")
    run("scripts/01_enumerate.py", "--repo", str(repo), "--out", str(out), "--no-tui", "-q")
    # 옛법 is a pre-1948 law
    laws = [json.loads(l) for l in (out / "laws.jsonl").open(encoding="utf-8")]
    for l in laws:
        if l["uid"] == "L000004":
            l["promulgated"] = "1947-01-01"
    (out / "laws.jsonl").write_text("".join(json.dumps(l, ensure_ascii=False) + "\n" for l in laws), encoding="utf-8")
    run("scripts/02_build_graph.py", "--out", str(out), "--no-tui", "-q")
    run("scripts/03_analyses.py", "--out", str(out), "--today", "2026-12-09", "--no-tui", "-q")
    rows = list(csv.DictReader((out / "analysis" / "broken_refs.csv").open(encoding="utf-8")))
    by = {(r["src"], r["surface"]): r for r in rows}
    deleted = by[("L000001.A1", "「대상법」 제2조")]
    assert (deleted["kind"], deleted["src_in_force"], deleted["tgt_in_force"], deleted["legacy"], deleted["grade"]) == (
        "deleted", "in_force", "in_force", "false", "confirmed")
    missing = by[("L000001.A1", "「대상법」 제9조")]
    assert (missing["kind"], missing["grade"], missing["cause"]) == ("missing", "confirmed", "missing_target_in_named_law")
    later = by[("L000001.A2", "「미래법」 제2조")]
    assert (later["tgt_in_force"], later["grade"], later["cause"]) == ("pending", "withdrawn", "text_not_in_force")
    old = by[("L000004.A1", "「대상법」 제2조")]
    assert (old["legacy"], old["grade"], old["cause"]) == ("true", "withdrawn", "legacy_instrument")
    assert [int(r["start"]) for r in rows if r["src"] == "L000001.A1"] == sorted(int(r["start"]) for r in rows if r["src"] == "L000001.A1")
    summary = (out / "analysis" / "summary.md").read_text(encoding="utf-8")
    assert "| deleted | 1 | 0 | 0 | 2 | 3 |" in summary and "| deleted | in_force | pending | false | withdrawn | 1 |" in summary
