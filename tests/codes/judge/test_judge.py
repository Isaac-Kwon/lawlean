# SPDX-License-Identifier: Apache-2.0
import importlib.util
import json
from pathlib import Path

from lawlean.codes.judge import (make_mutants, make_packets, mutant_report, read_verdicts, sample_units, summarize,
                                 unit_stratum)
from lawlean.codes.judge.verdicts import kappa

ROOT = Path(__file__).resolve().parents[3]


def recs():
    out = []
    for code in ("헌법", "민법"):
        for i in range(1, 31):
            out.append({"unit_id": f"{code}:제{i}조", "text": f"제{i}조 ① 국가는 {i}일 이내에 하여야 한다. 다만 제{i+1}조의 경우는 그러하지 아니하다.",
                        "reading": ["국가는 7일 이내에 하여야 한다.", "다만 제5조의 경우는 제외한다."], "assumptions": ["a"],
                        "model": "fable", "prompt_hash": "x", "run_id": "r", "checks": []})
        for i in range(1, 21):
            out.append({"unit_id": f"{code}:제1조제{i}항", "text": f"항 {i}", "reading": ["r"]})
    return out


def test_strata():
    assert unit_stratum({"unit_id": "헌법:제1조제2항"}) == ("헌법", "항")
    assert unit_stratum({"unit_id": "민법:제3조"}) == ("민법", "조")
    assert unit_stratum({"unit_id": "x:제3조제1항제2호"})[1] == "호"


def test_sample_seeded_and_stratified():
    a, info = sample_units(recs(), 0.10, 7)
    b, _ = sample_units(recs(), 0.10, 7)
    c, _ = sample_units(recs(), 0.10, 8)
    assert a == b and a != c
    assert info["strata"]["헌법/조"] == {"units": 30, "sampled": 3}
    assert info["strata"]["민법/항"]["sampled"] == 2


def test_packets_blind():
    sample, _ = sample_units(recs(), 0.10, 7)
    packets, ki = make_packets(sample, 7)
    blob = json.dumps(packets, ensure_ascii=False)
    for w in ("fable", "prompt_hash", "run_id", "model"):
        assert w not in blob
    assert len(packets) == len(ki["key"]) == len(sample)
    assert packets[0]["lean"] == "not recorded"


def test_missing_text_skipped():
    packets, ki = make_packets([{"unit_id": "a:제1조", "reading": []}], 1)
    assert packets == [] and ki["warnings"]


def test_mutants_and_report():
    sample, _ = sample_units(recs(), 0.2, 3)
    mp, mk = make_mutants(sample, 3, None, 6)
    assert 0 < len(mp) <= 6
    assert all(v["operator"] for v in mk.values())
    pids = list(mk)
    rows = [{"packet_id": pids[0], "judge": "j", "scores": {"modality": 0}, "errors": [], "review_candidate": False}]
    rows += [{"packet_id": p, "judge": "j", "scores": {}, "errors": [], "review_candidate": False} for p in pids[1:]]
    rep = mutant_report(rows, mk)
    assert rep["mutants_judged"] == len(pids) and rep["found"] == 1


def test_read_verdicts_and_summary(tmp_path):
    sample, _ = sample_units(recs(), 0.10, 7)
    packets, ki = make_packets(sample, 7)
    key = ki["key"]
    sc = {"conditions": 2, "exception": None, "modality": 2, "actors": 2, "numbers": 2, "references": 2, "over_claim": 2}
    for j, flip in (("a", False), ("b", True)):
        lines = []
        for n, p in enumerate(packets):
            bad = n % 2 == 0
            v = {"packet_id": p["packet_id"], "scores": dict(sc), "review_candidate": bad != (flip and n == 0),
                 "errors": [{"type": "missing", "item": "references", "note": "review candidate"}] if bad else []}
            lines.append(json.dumps(v))
        lines.append("not json")
        lines.append(json.dumps({"packet_id": "x", "scores": {"bogus": 1}}))
        (tmp_path / f"{j}.jsonl").write_text("\n".join(lines), encoding="utf-8")
    rows, problems = read_verdicts([tmp_path / "a.jsonl", tmp_path / "b.jsonl"])
    assert len(problems) == 4 and len(rows) == 2 * len(packets)
    s = summarize(rows, key)
    assert s["judges"] == ["a", "b"] and s["agreement"]["a|b"]["disagreements"]
    assert s["error_types"]["missing"]
    assert kappa([1, 0, 1, 0], [1, 0, 1, 0]) == 1.0


def test_cli_roundtrip(tmp_path):
    spec = importlib.util.spec_from_file_location("codes_judge", ROOT / "scripts" / "codes_judge.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    units = tmp_path / "u.jsonl"
    units.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in recs()), encoding="utf-8")
    out = tmp_path / "run"
    assert m.main(["packets", "--units", str(units), "--out", str(out), "--seed", "5", "--mutants", "4"]) == 0
    pk = [json.loads(x) for x in (out / "judge" / "packets.jsonl").read_text(encoding="utf-8").splitlines()]
    assert (out / "judge" / "rubric.md").exists() and len(pk) > 4
    v = out / "v.jsonl"
    v.write_text("\n".join(json.dumps({"packet_id": p["packet_id"], "scores": {"modality": 2}, "errors": [],
                                       "review_candidate": False}) for p in pk), encoding="utf-8")
    assert m.main(["read", "--out", str(out), "--verdicts", str(v)]) == 0
    assert (out / "summary.json").exists()
