# SPDX-License-Identifier: Apache-2.0
"""02_build_graph --overlay: a law of the overlay replaces the pinned law of the same 법령ID (G7.2)."""
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PY = sys.executable


def law(title: str, law_id: str, body: str, eff: str = "2020-01-01") -> str:
    return (f"---\n제목: {title}\n법령MST: 1{law_id}\n법령ID: '{law_id}'\n법령구분: 법률\n공포일자: 2019-01-01\n"
            f"공포번호: '1'\n시행일자: {eff}\n상태: 시행\n첨부파일: []\n---\n\n# {title}\n\n{body}\n")


PINNED_A = "##### 제1조 (목적)\n\n이 법은 시험이다.\n\n##### 제2조 (정의)\n\n「시험법」 제3조에 따른다.\n"
PINNED_B = "##### 제1조 (목적)\n\n목적이다.\n\n##### 제2조\n\n삭제 <2020.1.1>\n\n##### 제3조 (예외)\n\n예외이다.\n"
STUB_B = "##### 제1조\n\n삭제 <2027.1.1>\n"
NEW_B = "##### 제1조 (목적)\n\n목적이다.\n\n##### 제2조 (보충)\n\n보충이다.\n\n##### 제3조 (예외)\n\n예외이다.\n"


def write(root: Path, name: str, title: str, law_id: str, body: str, eff: str = "2020-01-01") -> None:
    d = root / "kr" / name
    d.mkdir(parents=True, exist_ok=True)
    (d / "법률.md").write_text(law(title, law_id, body, eff), encoding="utf-8")


def run(*args: str) -> None:
    subprocess.run([PY, *args], check=True, cwd=ROOT, capture_output=True, env={"PYTHONUTF8": "1", **__import__("os").environ})


def test_overlay_replaces_and_rebuilds_the_graph(tmp_path):
    repo, over, out = tmp_path / "repo", tmp_path / "overlay", tmp_path / "out"
    write(repo, "A법", "A법", "000001", PINNED_A)
    write(repo, "시험법", "시험법", "000002", PINNED_B)
    write(over, "시험법", "시험법", "000002", NEW_B)
    run("scripts/01_enumerate.py", "--repo", str(repo), "--out", str(out), "--no-tui", "-q")
    run("scripts/02_build_graph.py", "--out", str(out), "--no-tui", "-q")
    pinned = [json.loads(l) for l in (out / "edges.jsonl").open(encoding="utf-8")]
    dst = [e for e in pinned if e["kind"] == "ref"][0]
    assert dst["dst"] == "L000002.A3" and not dst.get("dst_missing")   # 제3조 exists in the pinned text
    # now with a text in which 제3조 is gone: rebuild on a copy with the overlay holding a different 시험법
    over2 = tmp_path / "overlay2"
    write(over2, "시험법", "시험법", "000002", "##### 제1조 (목적)\n\n목적이다.\n", eff="2026-01-01")
    out2 = tmp_path / "out2"
    run("scripts/01_enumerate.py", "--repo", str(repo), "--out", str(out2), "--no-tui", "-q")
    run("scripts/02_build_graph.py", "--out", str(out2), "--overlay", str(over2), "--no-tui", "-q")
    laws = {json.loads(l)["uid"]: json.loads(l) for l in (out2 / "laws.jsonl").open(encoding="utf-8")}
    assert laws["L000002"]["n_articles"] == 1 and laws["L000002"]["effective"] == "2026-01-01"
    assert laws["L000002"]["file"].startswith("overlay/")
    edges = [json.loads(l) for l in (out2 / "edges.jsonl").open(encoding="utf-8")]
    ref = [e for e in edges if e["kind"] == "ref"][0]
    assert ref["dst_missing"] == "L000002.A3"                         # built on the overlaid text
    report = json.loads((out2 / "overlay.json").read_text(encoding="utf-8"))
    assert [r["uid"] for r in report["replaced"]] == ["L000002"] and report["replaced"][0]["pinned_articles"] == 3
    assert (out2 / "overlay_replaced.jsonl").exists()
    man = json.loads((out2 / "manifest.json").read_text(encoding="utf-8"))
    assert man["stage"] == "graph" and man["params"]["overlay"] == str(over2)
    assert any(i.get("type") == "overlay" for i in man["inputs"])
    # a unit of the pinned text is gone from units.jsonl, none of another law is
    units = [json.loads(l)["uid"] for l in (out2 / "units.jsonl").open(encoding="utf-8")]
    assert "L000002.A3" not in units and "L000001.A2" in units
