# SPDX-License-Identifier: Apache-2.0
"""F6.1: exact unit lister of the six basic codes (lawlean/codes/units.py, futures.py, scripts/codes_units.py).

Counts at the pin are the exact values behind the heuristic table of PLAN_F6 §2. Corpus tests skip when the pinned
legalize-kr checkout is absent.
"""
from __future__ import annotations

import hashlib
import json
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from lawlean.codes import futures, units  # noqa: E402
from lawlean.quality import runio  # noqa: E402

REPO = runio.workspace() / "data" / "legalize-kr"
needs_corpus = pytest.mark.skipif(not (REPO / "kr").is_dir(), reason="pinned legalize-kr corpus not checked out")

# (total, deleted, future) per kind: article, paragraph, item, subitem
EXPECTED = {
    "헌법": ((130, 0, 0), (234, 0, 0), (25, 0, 0), (0, 0, 0)),
    "민법": ((1193, 77, 0), (1034, 3, 0), (206, 3, 0), (0, 0, 0)),
    "상법": ((1188, 41, 4), (1679, 19, 17), (727, 9, 0), (7, 0, 0)),
    "형법": ((402, 7, 0), (315, 3, 0), (59, 1, 0), (0, 0, 0)),
    "민사소송법": ((527, 0, 3), (657, 0, 6), (144, 0, 0), (3, 0, 0)),
    "형사소송법": ((619, 13, 5), (932, 18, 25), (269, 5, 0), (0, 0, 0)),
}
KINDS = ("article", "paragraph", "item", "subitem")


@pytest.fixture(scope="module")
def loaded():
    return {c: units.load_code(c, REPO, "2026-12-09") for c in units.CODES}


@needs_corpus
def test_exact_counts_match_plan_section_2(loaded, capsys):
    tot = {k: 0 for k in KINDS}
    for code, cu in loaded.items():
        c = units.counts(cu.units)
        got = tuple((c[k]["total"], c[k]["deleted"], c[k]["future"]) for k in KINDS)
        print(code, got)
        assert got == EXPECTED[code], code
        for k in KINDS:
            tot[k] += c[k]["total"]
    assert tot == {"article": 4059, "paragraph": 4851, "item": 1430, "subitem": 10}      # PLAN_F6 §2 totals
    assert sum(units.counts(cu.units)["article"]["deleted"] for cu in loaded.values()) == 138


@needs_corpus
def test_ids_unique_and_parents_exist(loaded):
    for cu in loaded.values():
        ids = [u["unit_id"] for u in cu.units]
        assert len(ids) == len(set(ids))
        s = set(ids)
        assert all(u["parent_id"] is None or u["parent_id"] in s for u in cu.units)
        assert all(u["unit_id"].startswith(cu.law_id) for u in cu.units)
    civil = {u["unit_id"] for u in loaded["민법"].units}
    assert "L001706.A14_2" in civil and "L001706.A5.P1" in civil


@needs_corpus
def test_future_tags_of_known_cases(loaded):
    tag = lambda code, art: {u["future_tag"] for u in loaded[code].units if u["unit_id"].split(".")[1] == art and u["kind"] == "article"}
    assert tag("민사소송법", "A13") == {"future:2028-03-01"}
    assert tag("상법", "A542_14") == {"future:2027-01-01"}
    assert tag("상법", "A382_3") == {None}                      # named with a date already past
    assert tag("형사소송법", "A220_2") == {"future:2027-08-04"}
    assert not any(u["future_tag"] for u in loaded["헌법"].units)


@needs_corpus
def test_rerun_gives_identical_hashes(tmp_path):
    import codes_units
    a, b = tmp_path / "a", tmp_path / "b"
    assert codes_units.main(["--codes", "헌법", "형법", "--out", str(a), "--plain"]) == 0
    assert codes_units.main(["--codes", "헌법", "형법", "--out", str(b), "--plain"]) == 0
    for f in ("units_constitution.jsonl", "units_criminal.jsonl", "buchik_criminal.jsonl", "counts.json"):
        assert (a / f).read_bytes() == (b / f).read_bytes(), f
    man = json.loads((a / "codes_manifest.json").read_text(encoding="utf-8"))
    assert man["corpus_pins"]["legalize-kr"] == "430ea6e88c58155121b8e0ea48b900a0a425aac3"
    assert {o["file"] for o in man["outputs"]} >= {"units_constitution.jsonl", "counts.json"}
    row = json.loads((a / "units_constitution.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert row["text_sha256"] == hashlib.sha256(row["text"].encode("utf-8")).hexdigest()


def test_refuses_moved_head(tmp_path, monkeypatch, capsys):
    import codes_units
    monkeypatch.setattr(codes_units.runio, "pins", lambda *a, **k: {"legalize-kr": {"pin": "a" * 40, "head": "b" * 40, "head_matches_pin": False}})
    assert codes_units.main(["--codes", "헌법", "--out", str(tmp_path / "x"), "--plain"]) == 2
    assert "pin_mismatch" in capsys.readouterr().err and not (tmp_path / "x").exists()


def test_date_expressions():
    prom = date(2026, 9, 29)
    assert futures.date_expr("이 법은 2028년 3월 1일부터 시행한다", None) == "2028-03-01"
    assert futures.date_expr("공포 후 6개월이 경과한 날부터 시행한다", prom) == "2027-03-29"
    assert futures.date_expr("공포 후 1년이 경과한 날", prom) == "2027-09-29"
    assert futures.date_expr("공포한 날부터 3년을 넘지 아니하는 범위에서 대통령령으로 정하는 날", prom) == "2029-09-29"
    assert futures.date_expr("대통령령으로 정하는 날", prom) == "decree"
    assert futures.date_expr("공포한 날부터 시행한다", prom) == "2026-09-29"
    assert futures.date_expr("이 법은 시행한다", prom) is None
    assert futures.add_months(date(2026, 8, 31), 6) == date(2027, 2, 28)


def test_block_rule_named_articles_and_other_laws():
    block = {"promulgation": "제20991호,2025.7.22", "text": "", "articles": [{"label": "제1조", "title": "시행일", "text":
             "이 법은 공포 후 1년이 경과한 날부터 시행한다. 다만, 제382조의3의 개정규정은 공포한 날부터 시행하고, "
             "제364조, 제368조 및 제542조의14의 개정규정은 2027년 1월 1일부터 시행한다."}]}
    r = futures.block_rule(block, "상법")
    assert r["default"] == "2026-07-22" and r["mark"] == "2025.7.22"
    assert r["exceptions"] == [([(382, 3)], "2025-07-22"), ([(364, 0), (368, 0), (542, 14)], "2027-01-01")]
    other = {"promulgation": "제21857호,2026.8.4", "text": "", "articles": [{"label": "제1조", "title": "시행일", "text":
             "이 법은 2026년 10월 2일부터 시행한다. 다만, 다음 각 호의 개정규정은 해당 각 호의 구분에 따른 날부터 시행한다.\n"
             "1. 제197조의4의 개정규정: 공포 후 6개월이 경과한 날\n"
             "4. 부칙 제15조제23항에 따라 개정되는 법률 제21765호 군인사법 일부개정법률 제59조의3제4항의 개정규정: 2026년 12월 10일"}]}
    r = futures.block_rule(other, "형사소송법")
    assert r["exceptions"] == [([(197, 4)], "2027-02-04")]


def test_decree_only_counts_when_recent():
    assert futures.is_future("decree", "2026-12-09", "2026-09-29")
    assert not futures.is_future("decree", "2026-12-09", "2016-12-02")
    assert futures.is_future("2027-01-01", "2026-12-09") and not futures.is_future("2026-12-09", "2026-12-09")
