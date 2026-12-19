# SPDX-License-Identifier: Apache-2.0
"""XK11+XK13: statutory ranges against decree values, interval comparison, per-concept distributions split by in-force
status. Fixture sentences are lines of the pinned text in data/ (read-only; the tests skip without it); a line marked
synthetic is an edit of one, made to produce a value outside the range."""
import json
import re
import sys
from fractions import Fraction
from pathlib import Path

import pytest

from lawlean.lean import quantity as QT
from lawlean.quality import runio
from lawlean.survey import common
from lawlean.survey.numvar import concept as C, delegation as D, distribution, sampling, values as V

ROOT = Path(__file__).resolve().parents[2]
DATA = runio.workspace() / "data" / "legalize-kr" / "kr"


def line(law: str, doc: str, needle: str) -> str:
    p = DATA / law / doc
    if not p.exists():
        pytest.skip("pinned corpus not in data/")
    for ln in p.read_text(encoding="utf-8").splitlines():
        if needle in ln:
            return re.sub(r"^\s*(?:\*\*[①-⑩]\*\*|\d+\\?\.)\s*", "", ln.strip()).strip()
    pytest.skip("pinned line not found")


def occ(text: str, i: int = 0) -> dict:
    return V.occurrences(text)[i]


def rng(text: str) -> dict:
    r = D.find_ranges(text)
    assert r, text
    return r[0]


# ── intervals: periods are never converted; only disjoint intervals are out of range ──────────────────────────────
def test_year_and_twelve_months_overlap_not_disjoint():
    r = rng("신고 기간은 1년 이내의 범위에서 대통령령으로 정하는 기간으로 한다.")
    assert V.compare(r, occ("기간은 12개월 이내로 한다."))[0] in ("in_range", "partial_overlap")
    assert V.compare(r, occ("기간은 6개월로 한다."))[0] == "in_range"
    assert V.compare(r, occ("기간은 2년으로 한다."))[0] == "out_of_range"
    # the keys keep their unit: 1년 and 12개월 are two values
    assert V.vkey(occ("1년")) != V.vkey(occ("12개월"))


def test_two_sided_range_and_open_bounds():
    r = rng("주택을 20년 이상 30년 이하의 범위에서 대통령령으로 정하는 기간 동안 공유하는")
    assert r["show"] == "≥ 20 years .. ≤ 30 years"
    assert V.compare(r, occ("기간은 25년으로 한다."))[0] == "in_range"
    assert V.compare(r, occ("기간은 31년으로 한다."))[0] == "out_of_range"
    assert V.compare(r, occ("기간은 10년 이하로 한다."))[0] == "out_of_range"
    assert V.compare(r, occ("기간은 25년 이상으로 한다."))[0] == "in_range"        # its number is what is delegated
    assert V.compare(r, occ("기간은 30년 이하로 한다."))[0] == "in_range"
    assert V.compare(r, occ("기간은 7299일로 한다."))[0] == "out_of_range"
    edge = rng("기간은 10960일 이하의 범위에서 대통령령으로 정하는 기간으로 한다.")
    assert V.compare(edge, occ("기간은 30년으로 한다."))[0] == "partial_overlap"      # 30 years are 10950 to 10980 days


def test_ratios_are_exact_and_base_must_agree():
    r = rng("비율은 100분의 75 이하의 범위에서 대통령령으로 정하는 비율을 초과하여서는 아니 된다.")
    assert V.compare(r, occ("비율은 100분의 75를 말한다."))[0] == "in_range"       # touches the closed edge
    assert V.compare(r, occ("비율은 3분의 2로 한다."))[0] == "in_range"
    assert V.compare(r, occ("비율은 100분의 80으로 한다."))[0] == "out_of_range"
    assert V.compare(r, occ("비율은 3분의 2 미만으로 한다."))[0] == "in_range"
    res, why = V.compare(r, occ("비용은 5퍼센트로 한다.")), ""
    assert V.compare(r, occ("금액은 3명으로 한다."))[0] == "not_comparable"
    r2 = rng("재적위원 100분의 50 이상의 범위에서 대통령령으로 정하는 비율로 한다.")
    assert r2["proto"]["base"] == "재적"
    assert V.compare(r2, {**occ("출석위원 3분의 2 이상으로 한다."), "base": "출석"})[1].startswith("base_differs")


def test_units_must_match_for_counts_and_amounts():
    r = rng("위원은 5명 이내의 범위에서 대통령령으로 정하는 수로 한다.")
    assert V.compare(r, occ("위원은 3회로 한다."))[0] == "not_comparable"
    assert V.compare(r, occ("위원은 3인으로 한다."))[0] == "in_range"       # 인 and 명 are the same count word


def test_span_exact_values():
    assert V.span({"t": "period", "years": 1, "months": 6}) == (Fraction(365 + 6 * 28), Fraction(366 + 6 * 31))
    assert V.span({"t": "ratio", "num": 2, "den": 3}) == (Fraction(2, 3),) * 2


# ── concept ──────────────────────────────────────────────────────────────────────────────────────────────────────────
@pytest.mark.parametrize("text,concept", [
    ("대법관의 수는 대법원장을 포함하여 26명으로 한다.", "대법관 수"),
    ("임기는 3년으로 하고 연임할 수 있다.", "임기"),
    ("신청인은 처분이 있은 날부터 30일 이내에 신청하여야 한다.", "신청"),
    ("위원장은 7일 전까지 소집한다.", "소집"),
])
def test_concept(text, concept):
    o = V.occurrences(text)[0]
    assert C.concept_of(text, o["start"], o["end"])[0] == concept


# ── ranges on delegation edges, from pinned text ─────────────────────────────────────────────────────────────────────
def write(path: Path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def unit(uid, text, kind="article", law=None):
    return {"uid": uid, "kind": kind, "text": text, "law_uid": law or uid.split(".")[0], "title": "", "deleted": False}


def law(uid, title, kind, eff, parent=None):
    return {"uid": uid, "title": title, "kind": kind, "effective": eff, "parent_uid": parent, "ministries": ["x"]}


@pytest.fixture(scope="module")
def graph(tmp_path_factory):
    s_ratio = line("개인금융채권의관리및개인금융채무자의보호에관한법률", "법률.md", "100분의 75 이하의 범위에서 대통령령으로 정하는 비율")
    d_ratio = line("개인금융채권의관리및개인금융채무자의보호에관한법률", "시행령.md", '"대통령령으로 정하는 비율"이란 100분의 75를 말한다')
    s_ship = line("선박안전법", "법률.md", "5개월 이내의 범위에서 대통령령으로 정하는 바에 따라 연장")
    d_ship = line("선박안전법", "시행령.md", "유효기간을 연장하려는 경우 다음 각 호의 구분에 따른 기간 이내에서")
    items = [line("선박안전법", "시행령.md", n) for n in ("받기 곤란한 장소에 있는 경우 : 3개월 이내", "발생한 경우 : 5개월 이내")]
    d_ship_items = [re.sub(r"^\d+\\?\.\s*", "", x) for x in items]
    s_court = line("법원조직법", "법률.md", "대법관의 수는")
    run = tmp_path_factory.mktemp("ws") / "out" / "runs" / "20260101-000000-graph-numvar"
    S, D_, R, RD, C_, O = "L900001", "L900002", "L900003", "L900004", "L900005", "L900006"
    laws = [law(S, "채권법", "법률", "2020-01-01"), law(D_, "채권법 시행령", "대통령령", "2020-01-01", S),
            law(R, "선박법", "법률", "2020-01-01"), law(RD, "선박법 시행령", "대통령령", "2020-01-01", R),
            law(C_, "법원조직법", "법률", "2020-01-01"), law(O, "다른법", "법률", "2020-01-01")]
    units = [unit(f"{S}.A24.P1", s_ratio, "paragraph"), unit(f"{D_}.A22", d_ratio),
             unit(f"{D_}.A23", d_ratio.replace("100분의 75를", "100분의 80을")),        # synthetic: outside the range
             unit(f"{R}.A16.P2", s_ship, "paragraph"), unit(f"{RD}.A10.P1", d_ship, "paragraph"),
             unit(f"{RD}.A10.P1.I1", d_ship_items[0], "item"), unit(f"{RD}.A10.P1.I2", d_ship_items[1], "item"),
             unit(f"{RD}.A10.P1.I3", "해당 선박이 다른 사유로 지연된 경우 : 7개월 이내", "item"),      # synthetic: outside the range
             unit(f"{C_}.A4", s_court.replace("26명", "26명"), "article"), unit(f"{O}.A4", "대법관의 수는 14명으로 한다.")]
    edges = [{"src": f"{S}.A24.P1", "kind": "delegation", "to": "대통령령", "dst_law": D_, "what": "비율"},
             {"src": f"{R}.A16.P2", "kind": "delegation", "to": "대통령령", "dst_law": RD, "what": None},
             {"src": f"{D_}.A22", "kind": "ref", "dst": f"{S}.A24.P1"}, {"src": f"{D_}.A23", "kind": "ref", "dst": f"{S}.A24"},
             {"src": f"{RD}.A10.P1", "kind": "ref", "dst": f"{R}.A16.P2"}]
    write(run / "laws.jsonl", laws)
    write(run / "units.jsonl", units)
    write(run / "edges.jsonl", edges)
    write(run / "unit_dates.jsonl", [{"uid": f"{C_}.A4", "law": C_, "effective": "20270101"}])
    return run


@pytest.fixture(scope="module")
def result(graph, tmp_path_factory):
    out = tmp_path_factory.mktemp("out")
    sys.path.insert(0, str(ROOT / "scripts"))
    import numeric_ranges
    assert numeric_ranges.main(["ranges", "--graph", str(graph), "--unit-dates", str(graph), "--out", str(out)]) == 0
    return out


def pairs(result):
    return common.read_tsv(result / "range_values.tsv")


def test_ratio_range_on_the_delegation_edge(result):
    rows = {p["dst"].split(".")[1]: p for p in pairs(result) if p["src"].startswith("L900001")}
    assert rows["A22"]["result"] == "in_range" and rows["A22"]["link"] == "exact"
    assert rows["A23"]["result"] == "out_of_range" and rows["A23"]["link"] == "article_level"
    assert rows["A22"]["range"] == "≤ 75/100" or rows["A22"]["range"].startswith("≤")


def test_sub_units_of_the_referring_unit_are_compared(result):
    ship = {p["dst"].rsplit(".", 1)[-1]: p for p in pairs(result) if p["src"].startswith("L900003")}
    assert ship["I1"]["result"] == "in_range" and ship["I2"]["result"] == "in_range"
    assert ship["I3"]["result"] == "out_of_range"
    assert "7 months" in ship["I3"]["value"]


def test_not_comparable_reason_when_nothing_refers(tmp_path, graph):
    r = rng("임기는 3년 이내에서 대통령령으로 정하는 기간으로 한다.")
    rows = D.evaluate(r, [])
    assert rows[0]["result"] == "not_comparable" and rows[0]["reason"] == "no_decree_unit_refers_to_the_delegating_unit"
    c = [{"uid": "x", "text": "다른 사항은 3년으로 한다.", "scope": "", "force": "in_force", "flag": {}, "link": "exact"}]
    assert D.evaluate(r, c)[0]["reason"] == "concept_noun_not_in_decree"


def test_staged_values_never_mix_with_in_force(result):
    dist = common.read_tsv(result / "distribution.tsv")
    court = [d for d in dist if d["concept"] == "대법관 수"]
    assert {d["force"] for d in court} == {"in_force", "not_yet_in_force"}
    for d in court:
        assert (d["max"], d["force"]) in {("26 명", "not_yet_in_force"), ("14 명", "in_force")}
    staged = common.read_tsv(result / "staged_values.tsv")
    assert [(s["law_uid"], s["effective"], s["basis"]) for s in staged if s["concept"] == "대법관 수"] == [("L900005", "2027-01-01", "article")]


def test_manifest_lineage_and_annex_todo(result):
    man = json.loads((result / "survey_manifest.json").read_text(encoding="utf-8"))
    assert {i["file"] for i in man["inputs"]} >= {"units.jsonl", "edges.jsonl", "laws.jsonl", "unit_dates.jsonl"}
    assert all(i["sha256"] for i in man["inputs"])
    assert man["params"]["command"] == "numeric_ranges.py ranges" and man["params"]["code"]
    stats = json.loads((result / "stats.json").read_text(encoding="utf-8"))
    assert stats["annex_status"] == "todo" and stats["annex_values"] == 0
    assert all(r["src"] and r["article"] for r in common.read_tsv(result / "ranges.tsv"))


def test_sampling_is_seeded_and_30_per_class(tmp_path):
    run = tmp_path / "run"
    run.mkdir()
    rows = [{"key": f"k{i}", "src": f"S{i}", "dst": f"D{i}", "result": "in_range" if i % 2 else "out_of_range", "reason": ""} for i in range(100)]
    common.write_tsv(run / "range_values.tsv", ["key", "src", "dst", "result", "reason"], rows)
    a, b = sampling.draw(run, 7), sampling.draw(run, 7)
    assert [s["key"] for s in a] == [s["key"] for s in b]
    assert {g: sum(1 for s in a if s["group"] == g) for g in ("in_range", "out_of_range")} == {"in_range": 30, "out_of_range": 30}
    assert [s["key"] for s in sampling.draw(run, 8)] != [s["key"] for s in a]
    assert all(sampling.flat(s)["verdict"] == "" for s in a)          # this stage never judges


def test_distribution_outliers_need_enough_laws():
    d = distribution.Dist()
    o = V.occurrences("임기는 3년으로 한다.")[0]
    for i in range(30):
        d.add("임기", o, "in_force", f"L{i:03d}.A1", f"L{i:03d}", {})
    big = V.occurrences("임기는 30년으로 한다.")[0]
    d.add("임기", big, "in_force", "L999.A1", "L999", {})
    out = d.outliers()
    assert [r["value"] for r in out] == ["30 years"] and out[0]["side"] == "high"
