# SPDX-License-Identifier: Apache-2.0
"""The parent of a subordinate law where several laws have one title (lawlean/corpus/parents.py), with invented laws."""
import json
import subprocess
import sys
from pathlib import Path

from lawlean.corpus.ids import normalize_title
from lawlean.corpus.parents import fix_parents, load_laws
from lawlean.llmops import lawgo

ROOT = Path(__file__).resolve().parents[2]


def law(uid, title, promulgated, parent=None, root=None, n=5, **more):
    return {"uid": uid, "title": title, "title_norm": normalize_title(title), "promulgated": promulgated, "status": "시행",
            "n_articles": n, "parent_uid": parent, "law_uid_root": root or parent, **more}


def rows():
    """갑법 of 1921, of 1970 (repealed text) and in force; its decrees and rule of two times. Every link starts at the 1921 law,
    as when stage 01 saw it last."""
    return [law("L1", "갑법", "2026-01-01"), law("L2", "갑법", "1921-04-29", n=100), law("L3", "갑법", "1970-01-01"),
            law("L4", "갑법 시행령", "2019-10-08", "L2"),               # in force, older than the last amendment of its act
            law("L5", "갑법시행령", "1971-02-01", "L2"),                # superseded by L4
            law("L6", "갑법 시행규칙", "2025-05-05", "L4", "L2"),
            law("L7", "갑법시행규칙", "1971-03-01", "L4", "L2")]        # superseded by L6


def parents(found):
    return {r["uid"]: (r["parent_uid"], r["law_uid_root"]) for r in found if r["uid"] > "L3"}


def test_a_decree_in_force_takes_the_newest_act_and_a_superseded_one_the_act_of_its_time():
    found = rows()
    changed = fix_parents(found)
    assert parents(found) == {"L4": ("L1", "L1"), "L5": ("L3", "L3"), "L6": ("L4", "L1"), "L7": ("L5", "L3")}
    assert ("L4", "parent_uid", "L2", "L1") in changed
    assert not fix_parents(found)                                  # nothing left to change


def test_when_it_cannot_be_told_the_newest_stays():
    """Only the latest amendment of the old act is in the corpus, later than the old decree; the one law old enough is
    from before the Republic."""
    found = [law("L1", "을법", "2024-01-01"), law("L2", "을법", "1940-03-20"), law("L3", "을법 시행령", "1962-01-22", "L2"),
             law("L4", "을법 시행령", "2024-05-07", "L2")]
    fix_parents(found)
    assert [r["parent_uid"] for r in found[2:]] == ["L1", "L1"]


def test_a_single_title_and_a_link_from_law_go_kr_are_left_alone():
    found = [law("L1", "병법", "2020-01-01"), law("L2", "병법 시행령", "2000-01-01", "L1"),
             law("L3", "정법", "2020-01-01"), law("L4", "정법", "1950-01-01"),
             law("L5", "무령", "2000-01-01", "L4", parent_by="lawgo")]
    assert fix_parents(found) == [] and found[4]["parent_uid"] == "L4"


def test_readers_of_an_existing_file_get_the_right_parent(tmp_path):
    f = tmp_path / "laws.jsonl"
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows())
    f.write_text(text, encoding="utf-8")
    assert load_laws(f)[3]["parent_uid"] == "L1" and lawgo.laws_of(tmp_path)["L4"]["parent_uid"] == "L1"
    assert f.read_text(encoding="utf-8") == text                   # the file of the run is not edited


def test_stage_01_writes_the_right_parent(tmp_path):
    def put(folder, name, title, law_id, date):
        d = tmp_path / "corpus" / "kr" / folder
        d.mkdir(parents=True, exist_ok=True)
        (d / name).write_text(f"---\n제목: {title}\n법령MST: {law_id}\n법령ID: '{law_id:06d}'\n법령구분: 법률\n공포일자: {date}\n"
                              f"시행일자: {date}\n상태: 시행\n---\n# {title}\n\n##### 제1조 (목적)\n\n이 법은 시험한다.\n",
                              encoding="utf-8")

    put("갑법", "법률(법률).md", "갑법", 1, "2026-01-01")
    put("갑법", "조선총독부법률.md", "갑법", 2, "1921-04-29")        # sorts last: the one a title index would keep
    put("갑법", "시행령.md", "갑법 시행령", 3, "2025-01-01")
    out = tmp_path / "out"
    subprocess.run([sys.executable, str(ROOT / "scripts" / "01_enumerate.py"), "--repo", str(tmp_path / "corpus"), "--out", str(out),
                    "--workers", "1"], check=True, capture_output=True)
    written = {r["uid"]: r for r in map(json.loads, (out / "laws.jsonl").read_text(encoding="utf-8").splitlines())}
    assert written["L000003"]["parent_uid"] == written["L000003"]["law_uid_root"] == "L000001"
