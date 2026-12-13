# SPDX-License-Identifier: Apache-2.0
import json
import shutil
import subprocess
from pathlib import Path

import pytest

from lawlean.leangen import emit

ROOT = Path(__file__).resolve().parents[2]
DOC = json.loads((ROOT / "sym/examples/L011357.sym.json").read_text(encoding="utf-8"))
UNITS = {
    "L011357.A15.P1": {"uid": "L011357.A15.P1", "parent": "L011357.A15", "label_ko": "제15조제1항",
                       "text": "개인정보처리자는 개인정보를 수집할 수 있으며 그 수집 목적의 범위에서 이용할 수 있다."},
}


@pytest.fixture(scope="module")
def res():
    return emit.emit_group(DOC, UNITS)


def test_pure_has_only_header_comments_and_ascii_identifiers(res):
    body = res["pure"].split("\n")
    header = [l for l in body if l.startswith("-- ")]
    assert any("법령ID: 011357" in l for l in header) and any("430ea6e8" in l for l in header)
    rest = [l for l in body if not l.startswith("-- ")]
    assert not any("--" in l or "/-" in l for l in rest)
    assert "«" not in res["pure"]
    assert "Sym.Actor" in res["pure"]


def test_human_reverses_to_pure(res):
    assert emit.human_to_pure(res["human"], res["conversion"]) == res["pure"]
    assert "«개인정보처리자»" in res["human"]
    assert "--| 문장 분리 후 2:" in res["human"]
    assert "--| 주체:" in res["human"]


def test_conversion_is_one_to_one(res):
    entries = res["conversion"]["entries"]
    assert len({e["ident"] for e in entries}) == len(entries) == len({e["term"] for e in entries})
    assert {"ident": "Actor", "term": "<<행위자>>"} in entries


def test_index_ranges_point_at_declarations(res):
    for d in res["index"]["decls"]:
        short = d["name"].removeprefix("Lawlean.Sym.L011357.")
        for version in ("pure", "human"):
            r = d[version]
            chunk = res[version].split("\n")[r["start"] - 1:r["end"]]
            assert any(l.startswith("def ") for l in chunk), (short, version)
    assert any(d["norm_id"] == "A15.P1.N1" for d in res["index"]["decls"] if "norm_id" in d)


def test_romanize_and_collisions():
    assert emit.romanize("개인정보") == "Gaeinjeongbo"
    ids = emit.identifiers(["가 나", "가나", "World"])
    assert len(set(ids.values())) == 3 and "World" not in ids.values()


def test_strip_comments_keeps_strings():
    assert emit.strip_comments('a "--x /- y" -- z\n/- b /- c -/ -/ d\n') == 'a "--x /- y"\n d\n'


@pytest.mark.skipif(not shutil.which("lake"), reason="needs lake")
def test_both_versions_build(res, tmp_path):
    subprocess.run(["lake", "build", "Lawlean.Sym"], cwd=ROOT / "lean", check=True, capture_output=True)
    for name in ("pure", "human"):
        p = tmp_path / f"{name}.lean"
        p.write_bytes(res[name].encode("utf-8"))
        r = subprocess.run(["lake", "env", "lean", str(p)], cwd=ROOT / "lean", capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, r.stdout + r.stderr
