# SPDX-License-Identifier: Apache-2.0
"""NL (wave 17): N3 review deadlines, N5b ordinance articles without a basis, N6 deviation from the standard ordinance.
Small hand-made stage 01b tables with the field formats of the real ones (docs_*.jsonl, units_*.jsonl)."""
import json
import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest

from lawlean.cli import schema
from lawlean.official_local import registry
from lawlean.official_local.common import sample_per_class
from lawlean.official_local.ordinance_basis import classify_article, duty_sentences, statute_names
from lawlean.official_local.review_deadline import clause_sentence, parse_clause
from lawlean.platform import stages, view

ROOT = Path(__file__).resolve().parents[2]
REF = date(2026, 12, 9)

ROLL = ("재검토기한 고용노동부장관은 「훈령ㆍ예규 등의 발령 및 관리에 관한 규정」에 따라 이 고시에 대하여 {a} 기준으로 매 3년이 되는 시점"
        "(매 3년째의 12월 31일까지를 말한다)마다 그 타당성을 검토하여 개선 등의 조치를 하여야 한다.")
FIXED = ("재검토기한 「훈령ㆍ예규 등의 발령 및 관리에 관한 규정」에 따라 이 고시 발령 후의 법령이나 현실여건의 변화 등을 검토하여 "
         "이 고시의 폐지, 개정 등의 조치를 하여야 하는 기한은 {d}까지로 한다.")


def jl(path: Path, rows) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")


def unit(uid, text, kind="article", title="", deleted=False):
    return {"uid": uid, "parent": uid.rsplit(".", 1)[0], "kind": kind, "title": title, "text": text, "deleted": deleted}


def rule(n, kind, ministry, issued, clause=None, **extra):
    doc = {"uid": f"R{n}", "title": f"규칙 {n}", "kind": kind, "ministry": ministry, "issuer": ministry, "promulgated": issued,
           "effective": issued, "status": "현행"}
    units = [unit(f"R{n}.A1", "이 고시는 시험을 위한 것이다.", title="목적")]
    if clause:
        units.append(unit(f"R{n}.A2", clause, title="재검토기한"))
    return doc, units


def run_script(script, units_dir, dest, *extra, cache=None):
    cmd = [sys.executable, str(ROOT / "scripts" / script), "--units", str(units_dir), "--dest", str(dest), "--plain",
           "--cache", str(cache or units_dir / "nocache"), "--runs", str(units_dir / "runs"), *extra]
    out = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", cwd=ROOT)
    assert out.returncode == 0, out.stderr[-1500:]


def rows_of(path: Path):
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]


# ── N3 ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_rolling_clause_dates_and_cycle():
    text = ROLL.format(a="2018년 1월 1일")
    got = parse_clause(clause_sentence(text), date(2020, 5, 1), REF)
    assert got["clause_type"] == "rolling" and got["period_years"] == 3 and got["anchor"] == "2018-01-01"
    assert got["last_due"] == "2023-12-31" and got["next_due"] == "2026-12-31"      # 2020, 2023 passed; 2026-12-31 is after the 9th
    assert got["class"] == "rolling_cycle_unamended"                               # last issued in 2020, before the cycle 2021-2023 that ended
    assert parse_clause(clause_sentence(text), date(2021, 5, 1), REF)["class"] == "rolling_ok"        # issued within that cycle
    assert parse_clause(clause_sentence(ROLL.format(a="2025년 7월 1일")), date(2025, 7, 1), REF)["class"] == "rolling_ok"


def test_rolling_without_anchor_uses_effective_date_words():
    text = "재검토기한 이 고시에 대하여 시행일을 기준으로 매 3년이 되는 시점(매 3년째의 10월 13일까지를 말한다)마다 그 타당성을 검토하여 개선 등의 조치를 하여야 한다."
    assert parse_clause(text, date(2021, 10, 14), REF)["class"] == "rolling_no_anchor"
    got = parse_clause(text, date(2021, 10, 14), REF, effective=date(2021, 10, 14))
    assert got["anchor"] == "2021-10-14" and got["class"] == "rolling_cycle_unamended" and got["last_due"] == "2024-10-13"


def test_fixed_deadlines():
    pending = parse_clause(FIXED.format(d="2030년 6월 30일"), date(2027, 1, 1), REF)
    passed = parse_clause(FIXED.format(d="2017년 10월 22일"), date(2015, 1, 1), REF)
    again = parse_clause(FIXED.format(d="2017년 10월 22일"), date(2019, 1, 1), REF)
    assert (pending["class"], passed["class"], again["class"]) == ("fixed_pending", "fixed_passed_not_reissued", "fixed_passed_reissued")
    assert passed["deadline"] == "2017-10-22" and passed["days_since_deadline"] == (REF - date(2017, 10, 22)).days


def test_one_time_review_with_a_stated_date_is_fixed():
    text = "재검토기한 이 고시에 대하여 2022년 7월 1일을 기준으로 1년이 되는 시점(2023년 6월 30일까지를 말한다)에 그 타당성을 검토하여 개선 등의 조치를 하여야 한다."
    assert parse_clause(text, date(2022, 6, 29), REF)["class"] == "fixed_passed_not_reissued"


def test_review_deadline_stage(tmp_path):
    cases = [rule(1, "고시", "가부", "2020-05-01", ROLL.format(a="2018년 1월 1일")),          # unamended
             rule(2, "고시", "가부", "2024-02-01", ROLL.format(a="2018년 1월 1일")),          # ok
             rule(3, "훈령", "나부", "2015-01-01", FIXED.format(d="2017년 10월 22일")),       # fixed, passed
             rule(4, "훈령", "나부", "2025-01-01", FIXED.format(d="2030년 1월 1일")),         # pending
             rule(5, "예규", "나부", "2025-01-01"),                                           # no clause
             rule(6, "예규", "가부", "2025-01-01", "재검토기한 이 예규는 필요할 때 살펴본다.")]  # unparsed
    docs, units = zip(*cases)
    work = tmp_path / "work"
    jl(work / "docs_admrule.jsonl", docs)
    jl(work / "units_admrule.jsonl", [u for us in units for u in us])
    jl(work / "laws.jsonl", [])
    dest = tmp_path / "out"
    run_script("official_local_review_deadline.py", work, dest, "--sample", "1")
    rows = {r["uid"]: r for r in rows_of(dest / "rows.jsonl")}
    assert {u: r["class"] for u, r in rows.items()} == {
        "R1": "rolling_cycle_unamended", "R2": "rolling_ok", "R3": "fixed_passed_not_reissued", "R4": "fixed_pending",
        "R5": "no_clause", "R6": "clause_unparsed"}
    assert "2018년 1월 1일" in rows["R1"]["clause"]
    summary = json.loads((dest / "summary.json").read_text(encoding="utf-8"))
    assert summary["counts"]["coverage.rules"] == 6 and summary["counts"]["coverage.with_clause"] == 5
    assert summary["sample_per_class"] == 1 and len(rows_of(dest / "sample.jsonl")) == 6        # one per class
    snap = [json.loads(x)["path"] for x in (dest / "snapshot.jsonl").read_text(encoding="utf-8").splitlines()]
    assert snap == ["input/docs_admrule.jsonl", "input/units_admrule.jsonl"]
    kinds = {r["kind"]: r for r in rows_of(dest / "kinds.jsonl")}
    assert kinds["예규"]["rules"] == 2 and kinds["예규"]["no_clause"] == 1 and kinds["고시"]["share_with_clause"] == 1.0
    assert not view.validate(json.loads((dest / "view.json").read_text(encoding="utf-8")))
    assert (dest / "README.md").read_text(encoding="utf-8").startswith("# Review deadlines")


def test_laws_restriction_and_default_sample(tmp_path):
    cases = [rule(1, "고시", "가부", "2020-05-01", ROLL.format(a="2018년 1월 1일")), rule(2, "고시", "가부", "2024-02-01")]
    work = tmp_path / "w"
    jl(work / "docs_admrule.jsonl", [c[0] for c in cases])
    jl(work / "units_admrule.jsonl", [u for c in cases for u in c[1]])
    jl(work / "laws.jsonl", [])
    run_script("official_local_review_deadline.py", work, tmp_path / "o", "--laws", "R2")
    assert [r["uid"] for r in rows_of(tmp_path / "o" / "rows.jsonl")] == ["R2"]
    assert len(rows_of(tmp_path / "o" / "sample.jsonl")) == 1                                    # default: up to 30 per class


def test_sample_per_class_is_seeded_and_capped():
    rows = [{"class": "a", "n": i} for i in range(50)] + [{"class": "b", "n": i} for i in range(5)]
    got = sample_per_class(rows, 30)
    assert len([r for r in got if r["class"] == "a"]) == 30 and len([r for r in got if r["class"] == "b"]) == 5
    assert got == sample_per_class(rows, 30) and sample_per_class(rows, 0) == []


# ── N5b ──────────────────────────────────────────────────────────────────────────────────────────────────

def test_statute_names_leave_out_ordinances():
    assert statute_names("「도로법」 제61조와 「강원특별자치도 도로 조례」 및 「시장 훈령」") == ["도로법"]


def test_duty_subjects():
    got = duty_sentences("시장은 계획을 수립하여야 한다. 사업자는 신고하여야 한다. 누구든지 버려서는 아니 된다.")
    assert [s for s, _ in got] == ["사업자", "누구든지"]


@pytest.mark.parametrize("title,text,basis,cls", [
    ("과태료", "이 조례를 위반한 자에게는 100만원 이하의 과태료를 부과한다.", "", "penalty_fine_no_basis"),
    ("벌칙", "이 조례를 위반한 자는 1년 이하의 징역 또는 1천만원 이하의 벌금에 처한다.", "", "penalty_criminal_no_basis"),
    ("과태료", "「질서위반행위규제법」에 따라 과태료를 부과한다.", "", None),
    ("과태료", "이 조례를 위반한 자에게는 과태료를 부과한다.", "link_article", None),
    ("과태료", "「지방자치법」 제34조에 따라 과태료를 부과한다.", "", "penalty_basis_local_autonomy_only"),
    ("권한의 위임", "과태료 부과에 관한 권한을 구청장에게 위임한다.", "", None),
    ("신고", "사업자는 변경사항을 신고하여야 한다.", "", "duty_no_basis"),
    ("신고", "사업자는 「소방기본법」에 따라 신고하여야 한다.", "", None),
    ("계획", "시장은 계획을 수립하여야 한다.", "", None),
    ("보상", "과태료를 부과받은 경우에는 선정을 취소한다.", "", None),
])
def test_classify_article(title, text, basis, cls):
    got = classify_article(title, text, basis)
    assert (got["class"] if got else None) == cls


def ordinance(n, gov, title, articles, kind="조례"):
    doc = {"uid": f"O{n}", "title": f"{gov} {title}", "kind": kind, "issuer": gov, "region": gov, "local": ""}
    units = []
    for i, (t, texts) in enumerate(articles, 1):
        units.append(unit(f"O{n}.A{i}", texts[0], title=t))
        units += [unit(f"O{n}.A{i}.P{j}", x, kind="paragraph") for j, x in enumerate(texts[1:], 1)]
    return doc, units


def test_ordinance_basis_stage(tmp_path):
    cases = [ordinance(1, "갑시", "시험 조례", [("과태료", ["이 조례를 위반한 자에게는 100만원 이하의 과태료를 부과한다."]),
                                              ("신고", ["사업자는 다음 사항을 신고하여야 한다.", "시장은 이를 확인한다."])]),
             ordinance(2, "을시", "시험 조례", [("과태료", ["위반한 자에게는 과태료를 부과한다."]), ("목적", ["이 조례는 시험을 목적으로 한다."])]),
             ordinance(3, "병시", "시험 조례", [("신고", ["사업자는 「소방기본법」에 따라 신고하여야 한다."])]),
             ordinance(4, "정시", "시험 규칙", [("과태료", ["위반한 자에게는 과태료를 부과한다."])], kind="규칙")]
    work, cache = tmp_path / "w", tmp_path / "cache"
    jl(work / "docs_ordinance.jsonl", [c[0] for c in cases])
    jl(work / "units_ordinance.jsonl", [u for c in cases for u in c[1]])
    jl(work / "laws.jsonl", [])
    (cache / "lnkLsOrdJo").mkdir(parents=True)
    # ordinance 2 is linked to a statute article as a whole
    (cache / "lnkLsOrdJo" / "all.json").write_text(json.dumps({"lnkOrdJoSearch": {"law": [
        {"자치법규ID": "2", "법령ID": "001234", "법령명한글": "시험 법", "법령조번호": "제5조", "자치법규조번호": "전체",
         "자치법규명": "을시 시험 조례", "자치법규일련번호": "9"}]}}, ensure_ascii=False), encoding="utf-8")
    dest = tmp_path / "out"
    run_script("official_local_ordinance_basis.py", work, dest, cache=cache)
    got = {r["uid"]: r["class"] for r in rows_of(dest / "rows.jsonl")}
    assert got == {"O1.A1": "penalty_fine_no_basis", "O1.A2": "duty_no_basis"}              # 규칙 is not read; O2 linked; O3 cites
    summary = json.loads((dest / "summary.json").read_text(encoding="utf-8"))
    assert summary["counts"]["coverage.ordinances"] == 3 and summary["counts"]["coverage.articles"] == 5
    govs = {r["government"]: r for r in rows_of(dest / "governments.jsonl")}
    assert govs["갑시"]["candidates"] == 2 and govs["을시"]["candidates"] == 0
    assert "cache_files" in summary and any("lnkLsOrdJo" in json.loads(x)["path"] for x in
                                            (dest / "snapshot.jsonl").read_text(encoding="utf-8").splitlines())
    assert len(rows_of(dest / "sample.jsonl")) == 2


# ── N6 ───────────────────────────────────────────────────────────────────────────────────────────────────

def test_standard_deviation_stage(tmp_path):
    govs = ["갑시", "을시", "병시", "정시", "무시", "기시"]
    sizes = {"갑시": 15, "을시": 15, "병시": 15, "정시": 15, "무시": 15, "기시": 50}                 # 기시 is far from the majority
    cases = []
    for i, g in enumerate(govs, 1):
        cases.append(ordinance(i, g, "시험위원회 조례", [
            ("구성", [f"위원회는 위원장 1명을 포함하여 {sizes[g]}명 이내의 위원으로 구성한다.", "위원의 임기는 2년으로 한다."]),
            ("목적", ["이 조례는 시험을 목적으로 한다."])]))
    cases.append(ordinance(9, "갑시", "다른 조례", [("구성", ["위원은 3명으로 한다."])]))              # not a family of five
    work = tmp_path / "w"
    jl(work / "docs_ordinance.jsonl", [c[0] for c in cases])
    jl(work / "units_ordinance.jsonl", [u for c in cases for u in c[1]])
    jl(work / "laws.jsonl", [])
    dest = tmp_path / "out"
    run_script("official_local_standard_deviation.py", work, dest)
    rows = rows_of(dest / "rows.jsonl")
    assert [(r["government"], r["class"], r["value"], r["majority_value"]) for r in rows] == [
        ("기시", "far_above_majority", "50 명", 15)]
    assert rows[0]["article_title"] == "구성" and rows[0]["governments_compared"] == 6
    fam = rows_of(dest / "families.jsonl")
    assert len(fam) == 1 and fam[0]["family"] == "시험위원회조례" and fam[0]["governments"] == 6 and fam[0]["far_values"] == 1
    slots = {s["slot"]: s for s in rows_of(dest / "slots.jsonl")}
    assert slots["period::#1"]["mode"] == 730 and slots["period::#1"]["distinct"] == 1
    assert json.loads((dest / "summary.json").read_text(encoding="utf-8"))["parameters"]["family_min"] == 5


# ── registry ─────────────────────────────────────────────────────────────────────────────────────────────

def test_registry_is_hooked():
    for sid, (title, script, command, targets, corpora, params) in registry.ITEMS.items():
        st = stages.get(sid)
        assert st.script == script and (ROOT / "scripts" / script).is_file()
        assert ("analysis", command) == schema.STAGE_COMMANDS[sid]
        assert {"laws", "sample", "snapshot"} <= set(st.params)
        assert [i.artifact for i in st.inputs][0] == "laws" and any(i.artifact.startswith("units_") for i in st.inputs)
        assert sid in [s.id for s in stages.STAGES if s.id.startswith("official_")]
    assert "date" in stages.get("official_local_review_deadline").params
    assert registry.skip_reason(None, "03_analyses", {}) is None


def test_skip_reason_names_missing_data(tmp_path):
    class Cfg:
        data = tmp_path
    assert "lnkLsOrdJo" in registry.skip_reason(Cfg, "official_local_ordinance_basis", {})
    assert "admrule-kr" in registry.skip_reason(Cfg, "official_local_review_deadline", {})
