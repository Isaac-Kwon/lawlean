# SPDX-License-Identifier: Apache-2.0
import json
import os
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from lawlean.reader import docx_min, obligations, tables

from .conftest import EXTRACT, GRAPH, real

ROOT = Path(__file__).resolve().parents[2]
J = json.loads((Path(__file__).parent / "judged" / "judged_obligations.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def tb():
    return obligations.Tables(tables.load_actors(ROOT / "vocab" / "actors.tsv"), tables.load_filings(ROOT / "vocab" / "filings.tsv"))


def test_tables_have_a_reason_on_every_row():
    for a in tables.load_actors(ROOT / "vocab" / "actors.tsv"):
        assert a["reason"] and a["class"] in ("private", "authority", "body") and a["match"] in ("exact", "suffix")
    for f in tables.load_filings(ROOT / "vocab" / "filings.tsv"):
        assert f["reason"] and f["noun"]


def test_actor_filing_recipient(tb):
    t = "식품접객업자는 총리령으로 정하는 바에 따라 시장ㆍ군수ㆍ구청장에게 신고하여야 한다."
    label, row, kind = tb.actor(t)
    assert kind == "table" and "식품접객업자" in label or label.endswith("업자")
    assert [f["noun"] for f in tb.filings_in(t)] == ["신고"]
    assert tb.recipients(t) == ["시장ㆍ군수ㆍ구청장"]


def test_clause_actor_and_quoted_duty_not_a_filing(tb):
    label, row, kind = tb.actor("제1항에 따른 등록을 하려는 자는 금융위원회에 등록신청서를 제출하여야 한다.")
    assert kind == "clause"
    assert tb.filings_in("신고하여야 한다는 뜻이다.") == []


def test_inspection_noun_needs_받아야(tb):
    assert tb.filings_in("보험자는 검사하여야 한다.") == []
    assert [f["noun"] for f in tb.filings_in("검사를 받아야 한다.")] == ["검사"]


def test_deadline():
    assert obligations.deadlines("받은 날부터 10일 이내에 통지하여야 한다.")[0]["surface"] == "10일 이내"


def test_sanction_index_links_exact_and_ancestor(tmp_path):
    p = tmp_path / "s.jsonl"
    rows = [{"unit": "L1.A9.P1", "article": "L1.A9", "status": "decided", "category": "과태료", "amounts": {}, "breach": {"refs": [{"uid": "L1.A5.P1"}, {"uid": "L1.A6"}]}},
            {"unit": "L1.A9.P2", "article": "L1.A9", "status": "undecided", "breach": {"refs": [{"uid": "L1.A5.P1"}]}}]
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    idx = obligations.SanctionIndex(p)
    ex = idx.for_unit("L1.A5.P1")
    assert [s["match"] for s in ex] == ["exact"] and "uncertain" not in ex[0]
    anc = idx.for_unit("L1.A6.P2")
    assert anc[0]["match"] == "ancestor" and anc[0]["uncertain"]


def test_docx_is_valid_zip_and_deterministic(tmp_path):
    blocks = [("h1", "제목"), ("p", "본문 & <x>"), ("table", [["a", "b"], ["c", "d"]])]
    a, b = tmp_path / "a.docx", tmp_path / "b.docx"
    docx_min.write_docx(a, blocks)
    docx_min.write_docx(b, blocks)
    assert a.read_bytes() == b.read_bytes()
    with zipfile.ZipFile(a) as z:
        assert z.testzip() is None and "word/document.xml" in z.namelist()
        assert "본문 &amp; &lt;x&gt;" in z.read("word/document.xml").decode("utf-8")


def test_judged_file_is_complete():
    assert len(J["laws"]) == 10
    for law in J["laws"]:
        assert law["why"] and law["verdict"] in ("correct", "partly", "wrong") and len(law["units"]) == 3
        assert all(u["why"] and u["verdict"] in ("correct", "partly", "wrong") for u in law["units"])


@pytest.fixture(scope="module")
def sheets(tmp_path_factory):
    d = tmp_path_factory.mktemp("obl")
    args = [sys.executable, str(ROOT / "scripts" / "reader.py"), "obligations", "--graph", str(GRAPH), "--extract-rules", str(EXTRACT),
            "--export", "none", "--dest", str(d), "--plain"]
    for l in J["laws"]:
        args += ["--law", l["law"]]
    r = subprocess.run(args, capture_output=True, text=True, encoding="utf-8", env={**os.environ, "PYTHONUTF8": "1", "PYTHONPATH": str(ROOT)}, cwd=ROOT)
    assert r.returncode == 0, r.stderr
    return {l["law"]: json.loads((d / "obligations" / f"{l['law']}.json").read_text(encoding="utf-8")) for l in J["laws"]}


@real
def test_judged_units(sheets):
    for law in J["laws"]:
        items = {it["unit"]: it for a in sheets[law["law"]]["actors"] for it in a["items"]}
        assert sheets[law["law"]]["later_text"] == law["later_text"]
        for u in law["units"]:
            it = items[u["unit"]]
            assert it["actor"] == u["actor"], u["unit"]
            assert u["noun"] in [f["noun"] for f in it["filings"]], u["unit"]
