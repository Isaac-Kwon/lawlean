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


def _listing():
    """Article A1 with empty own text, two paragraphs (one with an item); article A2 with its own text."""
    def row(uid, kind, label, text, children=(), parent=None):
        return {"unit_id": uid, "kind": kind, "label": label, "text": text, "children": list(children), "parent_id": parent}
    rows = [row("L1.A1", "article", "제1조", "", ["L1.A1.P1", "L1.A1.P2"]),
            row("L1.A1.P1", "paragraph", "①", "국가는 보호한다.", [], "L1.A1"),
            row("L1.A1.P2", "paragraph", "②", "다음과 같다.", ["L1.A1.P2.I1"], "L1.A1"),
            row("L1.A1.P2.I1", "item", "1", "첫째", [], "L1.A1.P2"),
            row("L1.A2", "article", "제2조", "본문", [])]
    import hashlib
    rows[0]["subtree_sha256"] = hashlib.sha256("\n".join(["", "국가는 보호한다.", "다음과 같다.", "첫째"]).encode()).hexdigest()
    return rows


def _units_file(tmp_path):
    p = tmp_path / "listing.jsonl"
    p.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in _listing()), encoding="utf-8")
    return p


def test_article_text_assembled_from_children(tmp_path):
    from lawlean.codes.judge.articletext import load_texts
    texts, hashes, info = load_texts(_units_file(tmp_path))
    assert texts["L1.A1"] == "① 국가는 보호한다.\n② 다음과 같다.\n  1. 첫째"
    assert texts["L1.A2"] == "본문"
    assert info["listing_subtree_hash_mismatch"] == []
    rec = {"unit_id": "L1.A1", "unit_text_hash": hashes["L1.A1"], "reading": ["r"]}
    pk, ki = make_packets([rec], 1, texts, hashes)
    assert pk[0]["statute_text"].startswith("① ") and ki["warnings"] == []


def test_unit_text_hash_uses_subtree_normalisation(tmp_path):
    from lawlean.codes.judge.articletext import load_texts
    texts, hashes, _ = load_texts(_units_file(tmp_path))
    rec = {"unit_id": "L1.A1", "unit_text_hash": "0" * 64, "reading": ["r"]}
    _, ki = make_packets([rec], 1, texts, hashes)
    assert any("unit_text_hash differs" in w for w in ki["warnings"])


def test_empty_statute_text_is_an_error():
    import pytest
    from lawlean.codes.judge.articletext import EmptyStatuteText
    with pytest.raises(EmptyStatuteText):
        make_packets([{"unit_id": "L1.A1", "reading": ["r"]}], 1, {"L1.A1": ""})
    with pytest.raises(EmptyStatuteText):
        make_mutants([{"unit_id": "L1.A1", "reading": ["a 하여야 한다", "b"]}], 1, {"L1.A1": "  "}, 1)


def test_unique_packet_ids_with_duplicate_records():
    r = {"unit_id": "U1", "text": "t", "reading": ["국가는 하여야 한다.", "b", "c"]}
    r2 = dict(r, reading=["국가는 하여야 한다.", "x", "y"])
    pk, ki = make_packets([r, r2], 1)
    assert len(pk) == 1 and any("duplicate" in w for w in ki["warnings"])
    mp, mk = make_mutants([r, r2, r, r2], 1, None, 8)
    assert len(mp) == len({p["packet_id"] for p in mp}) == len(mk)
    from lawlean.codes.judge.packets import unique_ids
    a = [{"packet_id": "Jaaaaaaaa"}, {"packet_id": "Jaaaaaaaa"}]
    k = {"Jaaaaaaaa": {"unit_id": "x"}}
    unique_ids(a, k)
    assert a[0]["packet_id"] != a[1]["packet_id"]


def test_cli_dedupes_and_assembles(tmp_path):
    spec = importlib.util.spec_from_file_location("codes_judge", ROOT / "scripts" / "codes_judge.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    units = tmp_path / "u.jsonl"
    rr = [{"unit_id": "L1.A1", "code": "c", "reading": ["국가는 하여야 한다.", "b"]},
          {"unit_id": "L1.A2", "code": "c", "reading": ["x"]}]
    units.write_text("\n".join(json.dumps(r, ensure_ascii=False) for r in rr + rr[:1]), encoding="utf-8")
    out = tmp_path / "run"
    assert m.main(["packets", "--units", str(units), "--texts", str(_units_file(tmp_path)), "--out", str(out),
                   "--fraction", "1.0", "--mutants", "8"]) == 0
    pk = [json.loads(x) for x in (out / "judge" / "packets.jsonl").read_text(encoding="utf-8").splitlines()]
    assert all(p["statute_text"].strip() for p in pk)
    assert len({p["packet_id"] for p in pk}) == len(pk)
    assert sum(1 for p in pk if p["statute_text"].startswith("① ")) >= 1
    bad = tmp_path / "bad.jsonl"
    bad.write_text(json.dumps({"unit_id": "L1.A9", "kind": "article", "text": "", "children": []}), encoding="utf-8")
    u2 = tmp_path / "u2.jsonl"
    u2.write_text(json.dumps({"unit_id": "L1.A9", "code": "c", "reading": ["x"]}), encoding="utf-8")
    assert m.main(["packets", "--units", str(u2), "--texts", str(bad), "--out", str(tmp_path / "r2"), "--fraction", "1.0"]) == 2
