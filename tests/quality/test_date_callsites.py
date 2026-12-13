# SPDX-License-Identifier: Apache-2.0
import json
import subprocess
import sys
from pathlib import Path

from lawlean.quality import dates

ROOT = Path(__file__).resolve().parents[2]


def test_meta_dates_and_run_table(tmp_path):
    assert dates.meta_dates({"공포일자": "19461011", "시행일자": None}) == {"promulgated": "1946-10-11", "effective": ""}
    laws = [{"uid": "L1", "promulgated": "1950-01-01", "effective": "9999-01-01", "mst": 7}]
    ld = dates.LawDates.for_run(tmp_path, laws)
    assert (ld.promulgated("L1.A2"), ld.effective("L1")) == ("1950-01-01", "")
    row = {"uid": "L1", "mst": "6", "promulgated_iso": "1949-05-05", "effective_iso": "1949-06-01"}
    (tmp_path / "law_dates.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    assert dates.LawDates.for_run(tmp_path, laws).promulgated("L1") == "1950-01-01"  # another version
    (tmp_path / "law_dates.jsonl").write_text(json.dumps({**row, "mst": "7"}) + "\n", encoding="utf-8")
    assert dates.LawDates.for_run(tmp_path, laws).promulgated("L1") == "1949-05-05"


def _run(script, *args):
    r = subprocess.run([sys.executable, str(ROOT / "scripts" / script), *map(str, args)], capture_output=True,
                       text=True, encoding="utf-8", env={**__import__("os").environ, "PYTHONUTF8": "1"})
    assert r.returncode == 0, r.stderr
    return r


def test_temporal_without_history(tmp_path):
    (tmp_path / "laws.jsonl").write_text("", encoding="utf-8")
    r = _run("03e_temporal.py", "drift", "--out", tmp_path, "--history-git", tmp_path / "none")
    assert "history unavailable" in r.stderr
    assert (tmp_path / "temporal" / "history_unavailable.txt").is_file()


def test_precedent_graph_without_history(tmp_path):
    for name in ("laws.jsonl", "units.jsonl"):
        (tmp_path / name).write_text("", encoding="utf-8")
    prec = {"uid": "J1", "court": "대법원", "decided": "2000-01-01", "case_no": "99다1"}
    (tmp_path / "docs_precedent.jsonl").write_text(json.dumps(prec, ensure_ascii=False) + "\n", encoding="utf-8")
    (tmp_path / "parsed").mkdir()
    (tmp_path / "parsed" / "J1.json").write_text(
        json.dumps({"holdings": [], "ref_articles": [[0, "민법 제750조"]], "ref_cases": []}, ensure_ascii=False),
        encoding="utf-8")
    r = _run("02c_precedent_graph.py", "--out", tmp_path, "--history-git", tmp_path / "none")
    assert "history unavailable" in r.stderr
    report = json.loads((tmp_path / "precedent_graph_report.json").read_text(encoding="utf-8"))
    assert report["history"].startswith("history unavailable")
