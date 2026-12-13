# SPDX-License-Identifier: Apache-2.0
"""Wave 13: the per-item loops of 01_enumerate and 02_build_graph give byte-identical outputs for --workers 1 and N,
and parallel.pmap keeps input order, runs the initializer once per worker and stops cleanly."""
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from lawlean.platform import parallel

ROOT = Path(__file__).resolve().parents[2]

ACT = """##### 제1조 (위임)

**①** 세부 사항은 대통령령으로 정한다.

**②** 기준은 보건복지부장관이 정하여 고시한다.

**③** 수수료는 조례로 정한다.

**④** 「을법」 제2조를 준용한다. 이 법에서 "사업"이란 영리 활동을 말한다.

##### 제2조

사업은 제1조제1항에 따른다.
"""
DECREE = "##### 제1조 (목적)\n\n이 영은 갑법에서 위임된 사항을 정한다. 법 제1조에 따른다.\n"
OTHER = "##### 제1조\n\n「갑법」 제1조를 준용한다.\n"


def law(law_id, mst, title, kind, body):
    return (f"---\n제목: {title}\n법령ID: '{law_id}'\n법령MST: {mst}\n법령구분: {kind}\n상태: 시행\n"
            f"공포일자: 2020-01-01\n---\n# {title}\n\n{body}")


def put(path: Path, doc) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, ensure_ascii=False), encoding="utf-8")


def run(*args):
    env = dict(os.environ, PYTHONUTF8="1")
    subprocess.run([sys.executable, *map(str, args)], check=True, env=env, capture_output=True)


def tree_hashes(root: Path) -> dict[str, str]:
    skip = {"manifest.json", "01.log", "02.log"}
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and p.name not in skip}


@pytest.fixture(scope="module")
def corpus(tmp_path_factory):
    tmp = tmp_path_factory.mktemp("par")
    kr = tmp / "repo" / "kr"
    for i, (d, f, args) in enumerate((("갑법", "법률.md", ("000001", 10, "갑법", "법률", ACT)),
                                      ("갑법", "시행령.md", ("000002", 20, "갑법 시행령", "대통령령", DECREE)),
                                      ("을법", "법률.md", ("000003", 30, "을법", "법률", OTHER)),
                                      ("병법", "법률.md", ("000004", 40, "병법", "법률", OTHER)),
                                      ("정법", "법률.md", ("000005", 50, "정법", "법률", OTHER)))):
        (kr / d).mkdir(parents=True, exist_ok=True)
        (kr / d / f).write_text(law(*args), encoding="utf-8")
    cache = tmp / "cache"
    put(cache / "lsDelegated" / "L000001-10.json", {"lsDelegated": {"법령": {"법령명": "갑법", "위임조문정보": [
        {"조정보": {"조문번호": "1"}, "위임정보": [
            {"위임행정규칙조문정보": {"위임행정규칙제목": "갑 기준 고시", "위임행정규칙일련번호": "2100000000001",
                                "조항호목": "제1조제2항", "링크텍스트": "정하여 고시한다"}, "위임구분": "위임행정규칙"},
            {"위임자치법규조문정보": {"위임자치법규제목": "서울특별시 갑 조례", "위임자치법규일련번호": "901",
                                "조항호목": "제1조제3항", "링크텍스트": "조례로"}, "위임구분": "위임자치법규"}]}]}}})
    for n in (1, 2, 3):
        put(cache / "admrul" / "00" / f"210000000000{n}.json", {"AdmRulService": {"행정규칙기본정보": {
            "행정규칙ID": f"7{n}", "행정규칙일련번호": f"210000000000{n}", "행정규칙명": f"갑 기준 고시 {n}", "행정규칙종류": "고시"}}})
        put(cache / "ordin" / "00" / f"90{n}.json", {"LawService": {"자치법규기본정보": {
            "자치법규ID": f"5{n}", "자치법규일련번호": f"90{n}", "자치법규명": f"서울특별시 갑 조례 {n}", "지자체기관명": "서울특별시"}}})
    return tmp, cache


def build(corpus, name, workers):
    tmp, cache = corpus
    out = tmp / name
    run(ROOT / "scripts" / "01_enumerate.py", "--repo", tmp / "repo", "--out", out, "--workers", workers, "--no-tui", "-q")
    run(ROOT / "scripts" / "02_build_graph.py", "--out", out, "--lawgo-cache", cache, "--settle", "0",
        "--workers", workers, "--no-tui", "-q")
    return out


def test_outputs_identical_for_one_and_many_workers(corpus):
    one, many = build(corpus, "w1", 1), build(corpus, "w2", 2)
    a, b = tree_hashes(one), tree_hashes(many)
    assert a == b
    assert "edges.jsonl" in a and "units.jsonl" in a and "parsed/L000001.json" in a
    man = json.loads((many / "manifest.json").read_text(encoding="utf-8"))
    assert "--workers 2" in man["params"]["command"]


# ── pmap ────────────────────────────────────────────────────────────────────────────────────────────────

STATE = {}


def _init(k):
    STATE["k"] = k


def _mul(x):
    return x * STATE["k"]


@pytest.mark.parametrize("workers", [1, 2])
def test_pmap_keeps_order_and_uses_initializer(workers):
    got = list(parallel.pmap(_mul, list(range(50)), workers, initializer=_init, initargs=(3,), chunksize=4))
    assert got == [i * 3 for i in range(50)]


def test_pmap_early_exit_leaves_no_process():
    import multiprocessing
    gen = parallel.pmap(_mul, list(range(200)), 2, initializer=_init, initargs=(1,), chunksize=2)
    assert next(gen) == 0
    gen.close()
    assert not multiprocessing.active_children()


def test_default_workers():
    assert parallel.default_workers(0) == min(8, os.cpu_count() or 2)
    assert parallel.default_workers(3) == 3
