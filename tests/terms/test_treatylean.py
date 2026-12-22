# SPDX-License-Identifier: Apache-2.0
"""Treaty extension Lean generation: unit ids, determinism, verdicts as data, no axioms, the domestic-effect argument,
the CLI (`terms treaty-lean`) and a compile of a fixture and of Lawlean.Treaty with lake."""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from lawlean.platform import tools
from lawlean.terms import cli, treatylean as tl

LEAN = Path(__file__).resolve().parents[2] / "lean"
LAKE = shutil.which("lake")
RUN = Path(__file__).resolve().parents[3] / "out" / "runs" / "20261222-154944-treaty_ext-e87b"


def prov(treaty, serial, article, role="counterpart", holder="모든 사람 (everyone)", text="모든 사람은 자유를 가진다.", reservation=None):
    return {"treaty": treaty, "treaty_ko": "규약", "serial": serial, "article": article, "role": role, "holder": holder,
            "text_ko": text, "reservation": reservation, "in_force_for_korea": "1990-07-10", "in_force_for_korea_from": "1990-07-10"}


def rec(unit, verdict, provs, partial=False, nat=None):
    return {"unit": unit, "article": "제12조", "paragraph": "①", "part": "1문", "text": "t", "holder": "모든 국민", "holder_class": "all_nationals",
            "kind": "right", "verdict": verdict, "partial": partial, "extends_to": 'to "x"', "nationality_tied": nat, "treaty_provisions": provs, "reason": "", "content_note": ""}


TREATIES = ("serial\ttreaty_no\tname_ko\tname_en\tgroup\trole\tcached\tkorean_text\tkorean_text_chars\tarticles_parsed\tin_force_for_korea_from\tdate_basis\t"
            "record_field_발효일자\trecord_field_관보게재일자\treservations_in_cache\tnote\tprovisions_cited\trecord_sha256\n"
            "231\t1007\t시민적 및 정치적 권리에 관한 국제규약\tICCPR\tICCPR\tcore\tyes\tyes\t1\t53\t1990-07-10\t\t\t\t\t\t3\tabc\n"
            "232\t1008\t경제적 권리규약\tICESCR\tICESCR\tcore\tyes\tyes\t1\t5\t1990-07-10\t\t\t\t\t\t1\tdef\n")
RIGHTS = "unit\tarticle\tparagraph\tpart\twritten_holder\tholder_class\tkind\tright_summary\ttext\tverdict\tpartial\n" \
         "12-1\t제12조\t①\t1문\t모든 국민\tall_nationals\tright\tPersonal liberty\tt\ttreaty_extends\t\n" \
         "13-1\t제13조\t①\t\t모든 국민\tall_nationals\tright\tNo double jeopardy\tt\ttreaty_same_class\t\n" \
         "25\t제25조\t\t\t모든 국민\tall_nationals\tright\tVote\tt\ttreaty_extends\t\n" \
         "27\t제27조\t\t\t모든 국민\tall_nationals\tright\tPartly covered\tt\ttreaty_extends\ttrue\n" \
         "26\t제26조\t\t\t모든 국민\tall_nationals\tright\tAssociation\tt\ttreaty_extends\t\n"


@pytest.fixture
def run_dir(tmp_path):
    d = tmp_path / "treaty_ext-test"
    d.mkdir()
    rows = [rec("12-1", "treaty_extends", [prov("ICCPR", "231", "9(1)"), prov("ICCPR", "231", "14(3)(g)", role="context"),
                                           prov("ICCPR", "231", "40(2)(b)(i)", text="longer text of the provision")]),
            rec("13-1", "treaty_same_class", [prov("ICCPR", "231", "9(1)", text="short")]),
            rec("25", "treaty_extends", [prov("ICCPR", "231", "25")], nat={"treaty_limits_to_citizens": True, "by_nature": True}),
            rec("27", "treaty_extends", [prov("ICCPR", "231", "9(1)", holder="every person (partial)")], partial=True),
            rec("26", "treaty_extends", [prov("ICESCR", "232", "8(1)(a)", reservation="reserved at accession; no withdrawal record in the cache")])]
    (d / "extension.jsonl").write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows) + "\n", encoding="utf-8")
    (d / "treaties.tsv").write_text(TREATIES, encoding="utf-8")
    (d / "rights.tsv").write_text(RIGHTS, encoding="utf-8")
    return d


def test_unit_ids_follow_the_pointer_ids():
    assert tl.unit_id("231", "9(1)") == "T231.A9.P1"
    assert tl.unit_id("231", "14(3)(g)") == "T231.A14.P3.Ig"
    assert tl.unit_id("188", "40(2)(b)(i)") == "T188.A40.P2.Ib.i"
    assert tl.unit_id("231", "7") == "T231.A7"
    assert tl.unit_id("231", "14(3)(d) second sentence") == "T231.A14.P3.Id.S2"
    assert tl.unit_id("231", "preamble") == "T231.Apreamble"
    assert tl.unit_id("3877", "III") == "T3877.AIII"


def test_reserved_only_when_not_withdrawn():
    assert not tl.reserved(None) and not tl.reserved("")
    assert tl.reserved("reserved at accession; no withdrawal record in the cache")
    assert not tl.reserved("reserved at accession; withdrawn 1993-01-21 (serial 5758)")


def test_generation_is_deterministic_and_verdicts_are_data(run_dir):
    d = tl.load(run_dir)
    f = tl.generate(d)
    assert f == tl.generate(tl.load(run_dir))
    r = f["Gen/Records.lean"]
    assert "verdict := Verdict.treatyExtends" in r and "verdict := Verdict.sameClass" in r and "isPartial := true" in r
    assert r.count("status := Status.inferred") == 5
    assert r.count("def rec_") == 5 and "theorem records_length : records.length = 5" in r
    u = f["Gen/Units.lean"]
    assert "theorem units_length : units.length = 5" in u
    assert 'textKo := "longer text of the provision"' in u and "short" not in u.replace("shortcut", "")      # the fullest excerpt wins
    assert "reserved := true" in u and u.count("reserved := false") == 4
    assert run_dir.name in u and "extension.jsonl" in u


def test_no_axiom_no_sorry_and_the_domestic_effect_is_an_argument(run_dir):
    f = tl.generate(tl.load(run_dir))
    for text in f.values():
        assert not re.search(r"^\s*axiom\b|\bsorry\b|\bnative_decide\b", text, re.M)
    r = f["Gen/Records.lean"]
    thms = re.findall(r"^theorem via_\S+ .*$", r, re.M)
    # eligible: 12-1 via 9(1) (counterpart); not 12-1 via the context link, not 13-1 (same class), not 25 (citizens), not 26 (reserved), not 27 (partial)
    assert all("(hde : DomesticEffect unit_" in t for t in thms) and len(thms) == 2
    assert [t for t in thms if "via_12_1__T231_A9_P1" in t] and not [t for t in thms if "via_26" in t or "via_25" in t or "via_13_1" in t or "via_27" in t]


def test_holds_by_treaty_has_no_domestic_effect_and_no_verdict(run_dir):
    r = tl.generate(tl.load(run_dir))["Gen/Records.lean"]
    assert re.search(r"def holdsByTreaty_12_1 \(M : Model\) \(p : M.Person\) : Prop := rec_12_1.holdsByTreaty M p", r)
    assert "DomesticEffect" not in "\n".join(l for l in r.splitlines() if l.startswith("def "))
    basic = (LEAN / "Lawlean" / "Treaty" / "Basic.lean").read_text(encoding="utf-8")
    block = basic.split("def ExtRecord.holdsByTreaty", 1)[1].split("\n\n", 1)[0]
    assert "DomesticEffect" not in block and "verdict" not in block


def test_unknown_verdict_and_a_missing_file_are_errors(run_dir):
    p = run_dir / "extension.jsonl"
    p.write_text(p.read_text(encoding="utf-8").replace("treaty_same_class", "weird"), encoding="utf-8")
    with pytest.raises(ValueError):
        tl.load(run_dir)
    (run_dir / "rights.tsv").unlink()
    with pytest.raises(FileNotFoundError):
        tl.load(run_dir)


def test_two_articles_with_one_id_are_rejected(run_dir):
    p = run_dir / "extension.jsonl"
    rows = [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()]
    rows[0]["treaty_provisions"].append(prov("ICCPR", "231", "9 (1)"))
    rows[0]["treaty_provisions"].append(prov("ICCPR", "231", "9(1)(x)", text="x"))
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rows), encoding="utf-8")
    d = tl.load(run_dir)
    assert len({u.id for u in d.units}) == len(d.units)


def test_cli_writes_a_run_with_manifest_and_lean_files(run_dir, tmp_path, capsys):
    out = tmp_path / "out"
    assert cli.main(["treaty-lean", "--run", str(run_dir), "--out", str(out), "--plain"]) == 0
    assert (out / "lean" / "Lawlean" / "Treaty" / "Gen" / "Units.lean").exists() and (out / "lean_result.json").exists()
    man = json.loads((out / "terms_manifest.json").read_text(encoding="utf-8"))
    assert man["stage"] == "terms_treaty_lean" and len(man["inputs"]) == 3 and all(len(o["sha256"]) == 64 for o in man["outputs"])
    counts = json.loads(capsys.readouterr().out.strip().splitlines()[-1])
    assert counts["records"] == 5 and counts["provision_units"] == 5 and counts["theorems"] == 2


def test_cli_install_writes_into_the_lean_dir(run_dir, tmp_path):
    lean = tmp_path / "lean"
    assert cli.main(["treaty-lean", "--run", str(run_dir), "--out", str(tmp_path / "o"), "--install", "--lean-dir", str(lean), "--plain"]) == 0
    assert (lean / "Lawlean" / "Treaty" / "Gen" / "Records.lean").exists()


def test_registered_as_a_tool_with_the_options_of_the_parser():
    t = {x.name: x for x in tools.TOOLS}["terms-treaty-lean"]
    assert t.target == "module:lawlean.terms.cli" and t.sub == "treaty-lean" and t.group == "analysis" and t.out_flag == "out"
    assert {o["dest"] for o in tools.spec_for(t)["options"]} >= {"plain", "run", "install", "lean_dir", "build"}


@pytest.mark.skipif(not RUN.exists(), reason="the treaty_ext run is not in this workspace")
def test_committed_modules_equal_the_generation_from_the_run():
    files = tl.generate(tl.load(RUN))
    for rel, text in files.items():
        assert (LEAN / "Lawlean" / "Treaty" / rel).read_text(encoding="utf-8").replace("\r\n", "\n") == text, rel


def lake(*args, cwd=LEAN):
    return subprocess.run([LAKE, *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", timeout=900)


@pytest.mark.skipif(not LAKE, reason="lake is not installed")
def test_lawlean_treaty_builds_with_lake():
    r = lake("build", "Lawlean.Treaty")
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]


@pytest.mark.skipif(not LAKE, reason="lake is not installed")
def test_the_fixture_compiles_with_lake(run_dir, tmp_path):
    """The fixture's Units and Records are built with the real Basic.lean in a scratch Lean project (Lawlean.Treaty.* only)."""
    proj = tmp_path / "proj"
    (proj / "Lawlean" / "Treaty").mkdir(parents=True)
    shutil.copy(LEAN / "lean-toolchain", proj / "lean-toolchain")
    shutil.copy(LEAN / "Lawlean" / "Treaty" / "Basic.lean", proj / "Lawlean" / "Treaty" / "Basic.lean")
    shutil.copy(LEAN / "Lawlean" / "Treaty.lean", proj / "Lawlean" / "Treaty.lean")
    (proj / "lakefile.toml").write_text('name = "fixture"\ndefaultTargets = ["Lawlean"]\n\n[[lean_lib]]\nname = "Lawlean"\n', encoding="utf-8")
    tl.write(tl.generate(tl.load(run_dir)), proj / "Lawlean" / "Treaty")
    r = lake("build", "Lawlean.Treaty", cwd=proj)
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]
    assert "sorry" not in r.stdout + r.stderr


def test_a_partial_record_has_the_relation_but_no_via_theorem(run_dir):
    r = tl.generate(tl.load(run_dir))["Gen/Records.lean"]
    assert "isPartial := true" in r and "def holdsByTreaty_27 " in r and "via_27" not in r
    basic = (LEAN / "Lawlean" / "Treaty" / "Basic.lean").read_text(encoding="utf-8")
    assert "r.isPartial = false" in basic and "theorem not_eligible_of_partial" in basic


def test_the_provision_unit_carries_the_holders_of_the_review(run_dir):
    u = tl.generate(tl.load(run_dir))["Gen/Units.lean"]
    assert 'holders := ["every person (partial)", "모든 사람 (everyone)"]' in u or 'holders := ["every person (partial)"' in u
