# SPDX-License-Identifier: Apache-2.0
"""Tests of the conflict candidates closed in Lean (task L6.1): lean/Lawlean/PIPA/{Conflicts,CreditInfo}.lean.

1. Every `Source` literal of the 신용정보법 units in CreditInfo.lean matches the pinned corpus.
2. `conflicts.json` (read by the export) holds the same candidates and outcomes as `Conflicts.candidates`.
3. Every theorem a record names is declared as a `theorem` in Conflicts.lean, inside its namespace.
4. The outcome table in lean/Lawlean/PIPA/README.md lists every candidate with its outcome.
5. The detector candidates are exactly those of the detector run that touch 개인정보 보호법 or its decree
   (skipped when the run directory is not on this machine).
6. The export marks a proved candidate as proved (`bucket = lean_proved`, the proved resolution and winner).

No `sorry`/`axiom` and the lake build are covered by tests/pipa/test_pipa.py.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest

from test_pipa import ROOT, RE_SOURCE, corpus_root

PIPA_LEAN = ROOT / "lean" / "Lawlean" / "PIPA"
CONFLICTS = PIPA_LEAN / "Conflicts.lean"
OUTCOMES = PIPA_LEAN / "conflicts.json"
CREDIT_ACT = Path("kr") / "신용정보의이용및보호에관한법률" / "법률.md"
LAWS = ("L011357", "L011468")  # the Act and its Enforcement Decree
OUTCOME_CODE = {"separateDefinitions": "separate_definitions", "resolved": "resolved"}


def unit_texts(path: Path, law: str) -> dict[str, str]:
    from lawlean.corpus import parse

    d = parse.parse_file(path)
    out: dict[str, str] = {}

    def seg(kind: str, n: dict) -> str:
        return f"{kind}{n['num']}" + (f"_{n['branch']}" if n["branch"] else "")

    def walk(node: dict, uid: str) -> None:
        out[uid] = node["text"]
        for c in node["children"]:
            walk(c, f"{uid}.{seg({'paragraph': 'P', 'item': 'I', 'subitem': 'S'}[c['kind']], c)}")

    for a in d["articles"]:
        walk(a, f"{law}.{seg('A', a)}")
    return out


def lean_records() -> list[dict]:
    """The records of `Conflicts.candidates`, parsed from the Lean source."""
    text = CONFLICTS.read_text(encoding="utf-8")
    block = text[text.index("def candidates : List CandidateRecord := ["):]
    recs = []
    for m in re.finditer(r"\{ id := \"([^\"]+)\".*?(?=\n  \{ id :=|\n\]\n)", block, re.S):
        body = m.group(0)
        out = re.search(r"outcome := \.(\w+)(?: \(\.(\w+) \"([^\"]+)\"\))?", body)
        recs.append({
            "id": m.group(1),
            "a": re.search(r"a := \"([^\"]+)\"", body).group(1),
            "b": re.search(r"b := \"([^\"]+)\"", body).group(1),
            "outcome": OUTCOME_CODE[out.group(1)],
            "resolution": out.group(2) or OUTCOME_CODE[out.group(1)],
            "winner": out.group(3),
            "counterexample": "counterexample := true" in body,
            "theorems": re.findall(r"\"(\w+\.\w+)\"", re.search(r"theorems := \[(.*?)\]", body, re.S).group(1)),
        })
    return recs


def outcomes() -> list[dict]:
    return json.loads(OUTCOMES.read_text(encoding="utf-8"))["items"]


def test_credit_act_sources_match_corpus():
    root = corpus_root()
    if root is None or not (root / CREDIT_ACT).is_file():
        pytest.skip("pinned legalize-kr corpus not found")
    text = (PIPA_LEAN / "CreditInfo.lean").read_text(encoding="utf-8")
    sources = [(m.group(1), m.group(2).replace('\\"', '"').replace("\\\\", "\\")) for m in RE_SOURCE.finditer(text)]
    assert len(sources) == 8
    units = unit_texts(root / CREDIT_ACT, "L001540")
    bad = [u for u, lit in sources if units.get(u) != re.sub(r"\s+", " ", lit).strip()]
    assert not bad, bad


def test_json_matches_lean():
    lean = {r["id"]: r for r in lean_records()}
    items = {i["id"]: i for i in outcomes()}
    assert len(lean) == 6 and lean.keys() == items.keys()
    for k, r in lean.items():
        i = items[k]
        assert (i["a"], i["b"], i["outcome"], i["resolution"], i["winner"], i["counterexample"], i["theorems"]) == \
            (r["a"], r["b"], r["outcome"], r["resolution"], r["winner"], r["counterexample"], r["theorems"]), k
        assert i["proved"] is True


def test_theorems_declared():
    text = CONFLICTS.read_text(encoding="utf-8")
    blocks = dict(re.findall(r"\nnamespace (\w+)\n(.*?)\nend \1\n", text, re.S))
    missing = [t for r in lean_records() for t in r["theorems"]
               if not re.search(rf"^theorem {re.escape(t.split('.')[1])}\b", blocks.get(t.split(".")[0], ""), re.M)]
    assert not missing, missing


def test_readme_table():
    readme = (PIPA_LEAN / "README.md").read_text(encoding="utf-8")
    for i in outcomes():
        row = next((l for l in readme.splitlines() if l.startswith(f"| `{i['id']}`")), None)
        assert row is not None, i["id"]
        assert i["outcome"].replace("_", " ") in row, row


def test_detector_candidates_complete():
    run = json.loads(OUTCOMES.read_text(encoding="utf-8"))["detector_run"]
    path = next((p / "out" / "runs" / run / "conflicts" / "conflicts.json" for p in ROOT.parents
                 if (p / "out" / "runs" / run).is_dir()), None)
    if path is None or not path.is_file():
        pytest.skip("detector run not on this machine")
    items = json.loads(path.read_text(encoding="utf-8"))["items"]
    want = {i["id"]: (i["a"], i["b"]) for i in items
            if any(x.split(".")[0] in LAWS for x in (i["a"], i["b"]))}
    got = {i["id"]: (i["a"], i["b"]) for i in outcomes() if i["source"] == "06_conflicts"}
    assert got == want


def test_export_marks_proved():
    from lawlean.export.extras import Extras

    ex = Extras(None, None, set())
    texts = {"L011357.A2.I2": "x"}
    row = {"kind": "term_definition", "a": "L011357.A2.I2", "b": "L001540.A2.I13", "bucket": "rule_resolved_unreviewed",
           "rule_resolution": "posterior", "resolution": "posterior", "winner": "L011357.A2.I2",
           "llm_verdict": "not_reviewed"}
    rec = ex._row("conflicts/conflicts.json", row, "L011357", texts, {})
    assert rec["bucket"] == "lean_proved" and rec["resolution"] == "separate_definitions"
    assert "winner" not in rec and rec["rule_resolution"] == "posterior"
    other = dict(row, b="L001540.A2.I99")
    assert ex._row("conflicts/conflicts.json", other, "L011357", texts, {})["bucket"] == "rule_resolved_unreviewed"
