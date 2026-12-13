# SPDX-License-Identifier: Apache-2.0
import subprocess

from lawlean.quality import dates


def _git(repo, *a):
    subprocess.run(["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True,
                   capture_output=True)


def test_pre1970_written_value_and_restored_original(tmp_path):
    repo = tmp_path / "admrule-kr"
    (repo / "a").mkdir(parents=True)
    body = ("---\n행정규칙ID: '7'\n행정규칙명: 가\n현행여부: 'Y'\n발령일자: 1970-01-01\n시행일자: 9999-12-31\n"
            "발령일자보정: true\n발령일자원문: '19461011'\n---\n\n# 가\n")
    (repo / "a" / "본문.md").write_text(body, encoding="utf-8")
    _git(tmp_path, "init", str(repo))
    _git(repo, "add", "a")
    _git(repo, "commit", "-m", "x")
    (repo / "a" / "본문.md").write_text("changed after the commit", encoding="utf-8")
    [r] = list(dates.iter_corpus("admrule", tmp_path, "HEAD"))
    assert (r["uid"], r["promulgated_iso"], r["effective_iso"], r["date_restored"]) == ("R7", "1946-10-11", None, True)


def test_as_of_classes():
    recs = [{"uid": "L1", "promulgated_iso": "1950-01-01", "effective_iso": "1950-02-01"},
            {"uid": "L2", "promulgated_iso": "2020-01-01", "effective_iso": "2030-01-01"},
            {"uid": "L3", "promulgated_iso": "2021-01-01", "effective_iso": "2000-01-01"}]
    got = {r["uid"]: r["as_of_status"] for r in dates.as_of(recs, "2020-06-01")}
    assert got == {"L1": "in_force", "L2": "pending", "L3": "unavailable"}
    assert dates.LawDates(recs).promulgated("L1.A3.P1") == "1950-01-01"


def test_history_unavailable_is_reported_not_raised(tmp_path):
    hist, note = dates.open_history(tmp_path / "missing")
    assert hist is None and note.startswith("history unavailable")
