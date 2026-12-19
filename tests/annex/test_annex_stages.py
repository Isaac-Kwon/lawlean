# SPDX-License-Identifier: Apache-2.0
"""N4 and N5a on hand-made worlds: annex lists, files, pinned units and sanction records."""
import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).parent))
from lawlean.annex import registry  # noqa: E402
from lawlean.platform import view  # noqa: E402
from test_readers import hwpx  # noqa: E402


def script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def lines(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def rows_of(path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines()]


def put(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data if isinstance(data, bytes) else data.encode("utf-8"))


def link(seq, elis=False):
    return f"/LSW/flDownload.do?{'gubun=ELIS&' if elis else ''}flSeq={seq}"


@pytest.fixture
def world(tmp_path):
    g, cache = tmp_path / "graph", tmp_path / "cache"
    lines(g / "laws.jsonl", [
        {"uid": "L000001", "title": "시험법", "kind": "법률", "parent_uid": None},
        {"uid": "L000002", "title": "시험법 시행령", "kind": "대통령령", "parent_uid": "L000001"}])
    lines(g / "units.jsonl", [{"uid": u, "kind": k, "deleted": d} for u, k, d in [
        ("L000001.A34", "article", False), ("L000001.A34.P1", "paragraph", False), ("L000001.A34.P1.I16", "item", False),
        ("L000001.A9", "article", True), ("L000002.A5", "article", False)]])
    # annex 1: fines of the decree; annex 2: a form (not read); annex 3: a PDF; annex 4: file not collected
    table = [["위반행위", "근거 법조문", "과태료 금액"], ["가. 신고를 하지 않은 경우", "법 제34조제1항제16호", "700만원"],
             ["나. 보고를 하지 않은 경우", "법 제9조", "백만원"], ["다. 기록을 하지 않은 경우", "법 제34조제1항", "이백만원"],
             ["라. 그 밖의 경우", "법 제99조제1항", "50만원"]]
    put(cache / "files/01/100001.hwpx", hwpx(["[별표 1]"], [table]))
    put(cache / "files/03/100003.pdf", b"%PDF-1.4 x")
    base = {"관련법령ID": "000002", "관련법령일련번호": "5", "관련법령명": "시험법 시행령", "별표종류": "별표"}
    lines(cache / "licbyl/all.json", [])
    (cache / "licbyl/all.json").write_text(json.dumps({"licBylSearch": {"licbyl": [
        {**base, "별표번호": "000100", "별표명": "과태료의 부과기준(제5조 관련)", "별표서식파일링크": link(100001)},
        {**base, "별표번호": "000200", "별표명": "서식", "별표종류": "서식", "별표서식파일링크": link(100002)},
        {**base, "별표번호": "000300", "별표명": "과징금 부과기준", "별표서식파일링크": link(100003)},
        {**base, "별표번호": "000400", "별표명": "행정처분기준", "별표서식파일링크": link(100004)},
        {**base, "별표번호": "000100", "관련법령일련번호": "4", "별표명": "과태료의 부과기준 (older version)",
         "별표서식파일링크": link(100001)}]}}, ensure_ascii=False), encoding="utf-8")
    sanctions = tmp_path / "sanctions.jsonl"
    lines(sanctions, [{"type": "sanction", "category": "과태료", "unit": "L000001.A34.P1", "head_sentence": "500만원 이하의 과태료를 부과한다.",
                       "amounts": [{"kind": "won", "won": 5_000_000, "bound": "이하"}], "breach": {"status": "decided", "refs": []}}])
    return tmp_path


def run(world, name, *extra):
    dest = world / "out" / name
    code = script(name).main(["--units", str(world / "graph"), "--cache", str(world / "cache"), "--dest", str(dest), "--plain", *extra])
    assert code == 0
    doc = view.load(dest)
    assert doc["title_ko"] and not view.validate(doc) and (dest / "README.md").is_file()
    return rows_of(dest / "rows.jsonl"), json.loads((dest / "summary.json").read_text(encoding="utf-8")), dest


def test_sanction_tables_flags_over_cap_and_broken_citations(world):
    rows, summary, dest = run(world, "annex_sanction_tables", "--sanctions", str(world / "sanctions.jsonl"))
    by = {r["cite_text"]: r for r in rows}
    assert by["법 제34조제1항제16호"]["class"] == "over_cap"
    over = by["법 제34조제1항제16호"]["amounts"][0]
    assert over["won"] == 7_000_000 and over["cap"] == 5_000_000 and over["over"] and over["numerals"] == "unit_words"
    assert by["법 제9조"]["class"] == "broken_citation" and by["법 제9조"]["amounts"][0]["numerals"] == "hangul"       # 백만원
    assert by["법 제34조제1항"]["class"] == "within_cap" and by["법 제34조제1항"]["amounts"][0]["won"] == 2_000_000       # 이백만원
    assert by["법 제99조제1항"]["class"] == "broken_citation"
    c = summary["counts"]
    assert c["annexes.sanction_titled"] == 3 and c["files.hwpx.ok"] == 1 and c["files.pdf.unsupported"] == 1 and c["files.missing"] == 1
    assert c["amounts.over_cap"] == 1 and c["rows.over_cap"] == 1 and c["cap_records"] == 1
    assert summary["classes"]["broken_citation"] == 2
    sample = rows_of(dest / "sample.jsonl")
    assert {r["class"] for r in sample} == {"over_cap", "broken_citation", "within_cap"}
    assert (dest / "snapshot.jsonl").is_file() and rows_of(dest / "steps" / "read.jsonl")[0]["sha256"]
    assert rows_of(dest / "formats.jsonl") == [{"format": "hwpx", "status": "ok", "files": 1},
                                               {"format": "pdf", "status": "unsupported", "files": 1}]


def test_sanction_tables_without_sanction_records_still_checks_citations(world):
    rows, summary, _ = run(world, "annex_sanction_tables")
    assert {r["class"] for r in rows} == {"broken_citation", "no_cap_found"} and summary["counts"]["cap_records"] == 0


def test_sample_is_seeded_and_limited_per_class(world):
    _, _, d1 = run(world, "annex_sanction_tables", "--sanctions", str(world / "sanctions.jsonl"), "--sample", "1")
    first = (d1 / "sample.jsonl").read_text(encoding="utf-8")
    assert len(first.splitlines()) == 3
    (world / "out2").mkdir()
    code = script("annex_sanction_tables").main(["--units", str(world / "graph"), "--cache", str(world / "cache"), "--plain", "--dest",
                                                 str(world / "out2"), "--sanctions", str(world / "sanctions.jsonl"), "--sample", "1"])
    assert code == 0 and (world / "out2" / "sample.jsonl").read_text(encoding="utf-8") == first


def test_census_counts_formats_over_all_lists(world):
    _, summary, dest = run(world, "annex_sanction_tables", "--census", "100")
    census = rows_of(dest / "census.jsonl")
    assert {(r["corpus"], r["format"], r["status"]) for r in census} >= {("law", "hwpx", "ok"), ("law", "pdf", "unsupported"),
                                                                        ("law", "missing", "missing")}


def test_missing_inputs_end_with_a_message(world, capsys):
    (world / "graph" / "units.jsonl").unlink()
    code = script("annex_sanction_tables").main(["--units", str(world / "graph"), "--cache", str(world / "cache"),
                                                 "--dest", str(world / "o"), "--plain"])
    assert code == 2 and "units.jsonl" in capsys.readouterr().err


def test_registry_is_hooked_into_the_platform():
    from lawlean.cli import schema
    from lawlean.platform import stages
    for sid, (_, script_name, command, *_rest) in registry.ITEMS.items():
        st = stages.get(sid)
        assert st.script == script_name and (ROOT / "scripts" / script_name).is_file()
        assert schema.STAGE_COMMANDS[sid] == ("analysis", command)
        assert {i.artifact for i in st.inputs} >= {"laws"} and "sample.jsonl" in stages.ART[sid]
