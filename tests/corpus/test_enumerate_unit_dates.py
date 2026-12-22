# SPDX-License-Identifier: Apache-2.0
"""XW1: 01_enumerate --unit-dates adds optional in_force/effective to units; without it the output is unchanged."""
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BODY = "##### 제1조 (목적)\n\n**①** 첫째 항이다.\n\n##### 제2조 (시행)\n\n둘째 조이다.\n"
DOC = ("---\n제목: 갑법\n법령ID: '000001'\n법령MST: 10\n법령구분: 법률\n상태: 시행\n공포일자: 2020-01-01\n---\n# 갑법\n\n" + BODY)


def run(repo: Path, out: Path, *extra) -> list[dict]:
    env = dict(os.environ, PYTHONUTF8="1")
    subprocess.run([sys.executable, str(ROOT / "scripts" / "01_enumerate.py"), "--repo", str(repo), "--out", str(out),
                    "--workers", "1", "--no-tui", "-q", *map(str, extra)], check=True, env=env, capture_output=True)
    return [json.loads(l) for l in (out / "units.jsonl").read_text(encoding="utf-8").splitlines()]


def test_unit_dates_optional_and_additive(tmp_path):
    repo = tmp_path / "repo"
    (repo / "kr" / "갑법").mkdir(parents=True)
    (repo / "kr" / "갑법" / "법률.md").write_text(DOC, encoding="utf-8")
    base = run(repo, tmp_path / "a")
    base_bytes = (tmp_path / "a" / "units.jsonl").read_bytes()
    assert all("in_force" not in u for u in base)
    # an empty dates file changes nothing, byte for byte
    empty = tmp_path / "empty.jsonl"
    empty.write_text("", encoding="utf-8")
    run(repo, tmp_path / "b", "--unit-dates", empty)
    assert (tmp_path / "b" / "units.jsonl").read_bytes() == base_bytes
    rows = tmp_path / "ud.jsonl"
    rows.write_text(json.dumps({"uid": "L000001.A2", "law": "L000001", "effective": "20270101"}) + "\n"
                    + json.dumps({"uid": "L000001.A1", "law": "L000001", "effective": "20200101"}) + "\n", encoding="utf-8")
    got = run(repo, tmp_path / "c", "--unit-dates", rows)
    by = {u["uid"]: u for u in got}
    assert by["L000001.A2"]["in_force"] is False and by["L000001.A2"]["effective"] == "2027-01-01"
    assert by["L000001.A1.P1"]["in_force"] is True
    assert by["L000001.A2"]["flag_basis"] == "article"
    stripped = [{k: v for k, v in u.items() if k not in ("in_force", "effective", "flag_basis")} for u in got]
    assert stripped == base
