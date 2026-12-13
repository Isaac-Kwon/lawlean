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
