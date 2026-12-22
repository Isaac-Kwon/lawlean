# SPDX-License-Identifier: Apache-2.0
import json
from pathlib import Path

import pytest

from lawlean.leangen import backtranslate as B
from lawlean.leangen import emit

pytest.importorskip("kiwipiepy")

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "lean" / "Lawlean" / "Examples"
DOC = json.loads((ROOT / "sym/examples/L011357.sym.json").read_text(encoding="utf-8"))
TEXT = ("개인정보처리자는 다음 각 호의 어느 하나에 해당하는 경우에는 개인정보를 수집할 수 있으며 "
        "그 수집 목적의 범위에서 이용할 수 있다.")
UNITS = {"L011357.A15.P1": {"uid": "L011357.A15.P1", "parent": "L011357.A15", "kind": "paragraph", "text": TEXT}}


def rows(path, **kw):
    return {r["norm"]: r for r in B.compare_file(path, units=UNITS, **kw)}


def test_missing_object_in_a15_p1():
    r = rows(EXAMPLES / "PIPA_A15.lean")["A15.P1"]
    assert r["missing_objects"] == ["개인정보"]
    assert r["back"].endswith("수집할 수 있다.")


def test_generated_lean_keeps_the_object(tmp_path):
    res = emit.emit_group(DOC, {})
    pure = tmp_path / "pure.lean"
    pure.write_text(res["pure"], encoding="utf-8")
    got = rows(pure, conversion=res["conversion"])
    for name in ("A15.P1.N1", "A15.P1.N2"):          # N2 takes the object of the earlier clause
        assert got[name]["source_objects"] == ["개인정보"] and not got[name]["missing_objects"]
    assert "개인정보를 수집할 수 있다" in got["A15.P1.N1"]["back"]
    human = tmp_path / "human.lean"
    human.write_text(res["human"], encoding="utf-8")
    assert rows(human) == got


def test_dropping_the_object_from_the_act_is_detected(tmp_path):
    lean = (EXAMPLES / "SymPIPA.lean").read_text(encoding="utf-8").replace(" ∧ Sym.«대상» w e i))", "))")
    p = tmp_path / "x.lean"
    p.write_text(lean, encoding="utf-8")
    assert rows(p)["A15.P1.N1"]["missing_objects"] == ["개인정보"]


def test_josa():
    assert B.josa("개인정보", "을", "를") == "개인정보를" and B.josa("알림", "을", "를") == "알림을"


def test_particles():
    from lawlean.leangen.korean import particles as P
    assert P.eun("개인정보처리자") == "개인정보처리자는" and P.i_ga("정보") == "정보가" and P.euro("서울") == "서울로"
    assert P.euro("법원") == "법원으로" and P.wa("정보") == "정보와" and P.eul("3년") == "3년을"


def test_quantity_words():
    from lawlean.leangen.korean import quantity as Q
    t = Q.compact('(Quantity.span .le ({ years := 3, days := 2 }) w a e) (.bound .le (.money 30000000)) '
                  '(.bound .gt (.ratio (mkRat 1 2))) (.ratio (mkRat 5 100)) (.ref "L1.A15_2.P1.I2")')
    toks = t.split(" ")
    assert Q.period_ko("PERIOD[years~3+days~2]") == "3년 2일"
    assert Q.value_ko("VAL[bound|.le|VAL[money|30000000]]") == "3,000만원 이내"
    assert Q.value_ko("VAL[bound|.gt|VAL[ratio|RAT[1/2]]]") == "과반수"
    assert Q.value_ko("VAL[ratio|RAT[5/100]]") == "100분의 5"
    assert Q.uid_ko("L1.A15_2.P1.I2.S1") == "제15조의2제1항제2호가목" and toks


def test_quantity_atoms_and_unreadable():
    lean = '''def X.N1 : NormB Entity :=
  { src := "L1.A1"
    kind := .obligation
    subject := fun w x => («갑» w x)
    cond := fun w x => (Quantity.ageIs .lt 18 w x)
    act := fun w x => (∃ e : Entity, ((«신고» w e) ∧ (Quantity.span .le ({ days := 30 }) w x e))) }

def X.N2 : NormB Entity :=
  { src := "L1.A2"
    kind := .prohibition
    subject := fun w x => («갑» w x)
    cond := fun w x => (∃ )
    act := fun w x => («을» w x) }
'''
    n1, n2 = (B.back_translate(n) for n in B.parse_lean(lean))
    assert "만 18세 미만" in n1["text"] and "30일 이내" in n1["text"] and not n1["unreadable"]
    assert n2["unreadable"] and "읽을 수 없음" in n2["text"] and "하여서는 아니 된다" in n2["text"]


def test_reading_declarations_and_export_field(tmp_path):
    from lawlean.leangen.korean import reading as R
    rows = R.read_declarations((EXAMPLES / "PIPA_A15.lean").read_text(encoding="utf-8"))
    kinds = {r["kind"] for r in rows}
    assert {"primitive", "definition", "norm", "alias", "delegation"} <= kinds
    norm = next(r for r in rows if r["name"] == "A15.P1")
    assert "수집할 수 있다" in norm["reading_ko"] and norm["src"] == "L011357.A15.P1"
    res = emit.emit_group(DOC, {})
    said = R.norm_readings(res)
    assert said and all(isinstance(v, str) and v for v in said.values())
    assert "개인정보를 수집할 수 있다" in said[next(iter(said))] or any("수집할 수 있다" in v for v in said.values())


def test_cli_to_korean_writes_manifest(tmp_path, monkeypatch):
    from lawlean.leangen.korean import cli
    monkeypatch.delenv("LAWLEAN_UNITS", raising=False)
    out = tmp_path / "run"
    assert cli.main(["--lean", str(EXAMPLES / "PIPA_A15.lean"), "--format", "jsonl", "--out", str(out)]) == 0
    assert (out / "manifest.json").is_file()
    rows = [json.loads(l) for l in (out / "reading.jsonl").read_text(encoding="utf-8").splitlines()]
    assert any(r["kind"] == "norm" for r in rows)


def test_compare_applies_the_lexicon_to_the_reading():
    import re
    path = EXAMPLES / "PIPA_A15.lean"
    names = set(re.findall(r"«([^»]+)»", path.read_text(encoding="utf-8")))
    lex = {n: n + "Q}" for n in names}
    plain = rows(path)["A15.P1"]
    said = {r["norm"]: r for r in B.compare_file(path, units=UNITS, lexicon=lex)}["A15.P1"]
    assert "Q}" not in plain["back"] and "Q}" in said["back"]
    assert said["src"] == plain["src"] and said["source_objects"] == plain["source_objects"]

def test_lexicon_applies_to_subject_nouns_and_event_verbs():
    atom = lambda n, *a: ("atom", n, list(a))
    norm = {"kind": "obligation", "fields": {
        "subject": atom("Operator", "x"),
        "act": ("∃", ["e"], ("∧", [atom("Collect", "e"), atom("행위자", "e", "x"), atom("대상", "e", "d"),
                                  atom("Data", "d")]))}}
    plain = B.back_translate(norm)["text"]
    lex = {"Operator": "사업자", "Collect": "수집", "Data": "정보"}
    ko = B.back_translate(norm, lex)["text"]
    assert plain != ko
    assert "사업자는" in ko and "수집하여야 한다" in ko and "정보를" in ko
    assert "Operator" not in ko and "Collect" not in ko
