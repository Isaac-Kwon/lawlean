# SPDX-License-Identifier: Apache-2.0
"""TX9: the chain reads only text in force at the reference date; a later version is listed apart (fixtures)."""
from __future__ import annotations

from pathlib import Path

from lawlean.tax import chain, units

HEAD = "---\n제목: 소득세법\n법령MST: {mst}\n법령ID: '001565'\n법령구분: 법률\n시행일자: {ef}\n상태: 시행\n---\n\n# 소득세법\n\n"
BODY = {
    "new": "##### 제1조 (목적)\n\n미래 본문이다.\n\n##### 제2조 (표)\n\n┌───┬───┐\n│과세표준│세율│\n└───┴───┘\n",
    "old": "##### 제1조 (목적)\n\n현행 본문이다.\n",
}


def _write(p: Path, mst: str, ef: str, body: str) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(HEAD.format(mst=mst, ef=ef) + body, encoding="utf-8", newline="\n")


def _pinned(tmp_path: Path, ef: str = "2027-09-09") -> Path:
    _write(tmp_path / "legalize-kr" / "kr" / "소득세법" / "법률.md", "2", ef, BODY["new"])
    return tmp_path


def test_future_file_without_overlay_is_future_only(tmp_path):
    c = chain.Corpus(_pinned(tmp_path), "in_force", "2026-12-09")
    lf = c.files[("소득세법", "법률")]
    assert lf.status == "future_only" and lf.basis == "future_only" and lf.units == []
    assert c.by_uid == {}
    (f,) = c.future
    assert f["effective"] == "2027-09-09" and f["units"] == 2 and f["overlay"] is None and f["rate_table_units"] == 1


def test_future_file_uses_overlay_when_present(tmp_path):
    root = _pinned(tmp_path)
    _write(chain.overlay_file(root, "소득세법", "법률"), "1", "2026-01-01", BODY["old"])
    c = chain.Corpus(root, "in_force", "2026-12-09")
    lf = c.files[("소득세법", "법률")]
    assert lf.basis == "inforce_overlay" and lf.status == "in_force"
    assert [u.text for u in lf.units] == ["현행 본문이다."]
    (f,) = c.future
    assert f["units"] == 2 and f["overlay"]["effective"] == "2026-01-01"
    assert all(u.status == "in_force" for u in c.by_uid.values())


def test_reference_date_decides(tmp_path):
    root = _pinned(tmp_path)
    c = chain.Corpus(root, "in_force", "2027-12-31")
    assert c.files[("소득세법", "법률")].basis == "pinned" and c.future == [] and c.by_uid


def test_all_keeps_pinned_files_as_they_are(tmp_path):
    c = chain.Corpus(_pinned(tmp_path), "all", "2026-12-09")
    assert c.files[("소득세법", "법률")].status == "not_yet_effective" and c.future == []
