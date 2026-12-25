# SPDX-License-Identifier: Apache-2.0
"""Build packets, answer them by hand, merge: the expected tiers and kappas."""
import hashlib
import importlib.util
import json
from pathlib import Path

import annot_fake as fake
import pytest
from lawlean.annot import merge, packets, record, store, study

SCRIPTS = Path(__file__).resolve().parents[2] / "scripts"
FIRST = "authority_bound_act"
OTHER = "regulated_party_duty"
TEXT = ("국토교통부장관은 ", "신고하여야 한다", ".")


def marked(rec):
    return TEXT


def lines_of(n=8, tier_two=2):
    recs = [fake.rec(f"hs5:obligation_01:p{i}", f"p{i}", FIRST, uid=f"L000001.A{i}") for i in range(n)]
    recs += [fake.rec(f"hs5:obligation_01:c{i}", f"c{i}", FIRST, uid=f"L000001.A{100 + i}", tier="consensus")
             for i in range(tier_two)]
    for r in recs[n:]:
        r["lineage"]["labellers"].append({"model": "model-b", "role": "second"})
    return recs


def study_of(tmp_path, recs):
    fake.jsonl(tmp_path / "out" / "runs" / fake.LABELS / "merged" / "labels_all.jsonl",
               [{"pid": r["lineage"]["pid"], "packet": "obligation_01", "group": "obligation|A하다", "modality": "obligation",
                 "role": "assertion", "sentence": "".join(TEXT), "clause": "".join(TEXT[1:]), "l1_sense": "x", "law": "법"} for r in recs])
    return study.Study(tmp_path, recs, [])


def built(tmp_path, recs, **kw):
    plan = packets.Plan(**{"per_class": 6, "packet_size": 10, "ablate": 2, "mutants": 2, "seed": 3, **kw})
    st = study_of(tmp_path, recs)
    return st, st.lines(), packets.build(st.lines(), marked, plan)


def test_packets_are_blind_and_seeded(tmp_path):
    _, _, (out, keys, summary) = built(tmp_path, lines_of())
    s = summary["hs5-obligation"]
    assert (s["sample"], s["mutants"], s["ablated"], s["controls"]) == (6, 2, 2, 1)
    kinds = {k["item"]: k["kind"] for k in keys}
    rows = [r for name, rs in out.items() for r in rs]
    assert len(rows) == len(keys) == len(kinds)
    allowed = {"item", "marked", *packets.PACKET_FIELDS}
    assert all(set(r) <= allowed for r in rows)          # nothing of the key: no kind, pid, uid, label
    assert not any("l1_sense" in r or "pid" in r for r in rows)
    abl = [r for name, rs in out.items() if name.startswith("abl_") for r in rs]
    assert abl and not any(set(packets.HINTS) & set(r) for r in abl)
    assert any("group" in r for name, rs in out.items() if not name.startswith("abl_") for r in rs)
    _, _, again = built(tmp_path, lines_of())
    assert again[0] == out and again[1] == keys


def test_copies_are_not_sampled(tmp_path):
    recs = lines_of(3, 0)
    recs.append(fake.rec("hs5:obligation_01:dup", "dup", FIRST, uid="L000001.A50", copied="p0"))
    _, _, (_, keys, summary) = built(tmp_path, recs, ablate=0, mutants=0)
    assert summary["hs5-obligation"]["pool"] == 3 and not any(k["pid"] == "dup" for k in keys)


def test_minimal_pairs():
    assert packets.swap_ending("신고하여야 한다") == ("obligation>may", "신고할 수 있다")
    assert packets.swap_ending("할 수 없다") == ("cannot>may", "할 수 있다")
    assert packets.swap_ending("할 수 없는") == ("cannot>may", "할 수 있는")
    assert packets.swap_ending("그러하다") is None
    m = packets.mutate(("누구든지 ", "할 수 없다", "."), {"clause": "누구든지 할 수 없다.", "subject": "누구든지"}, "sense", "bearer")
    assert m["field"] == "actor" and m["parts"][0] == "국토교통부장관은 " and "subject" not in m["fields"]
    m = packets.mutate(TEXT, {"clause": "신고하여야 한다."}, "sense", "ending")
    assert m["fields"]["clause"] == "신고할 수 있다." and m["fields"]["sentence"].endswith("신고할 수 있다.")


def ranks(first, p=(0.6, 0.35), second="required_contents"):
    return [{"label": first, "p": p[0]}, {"label": second, "p": p[1]}]


def answer(labels_dir, keys, out, model, sense_of):
    for name, rows in out.items():
        got = []
        for r in rows:
            k = keys[r["item"]]
            actor = "court" if k["kind"] == "mutant" else "state_or_public_body"
            row = {"item": r["item"], "actor": actor, "clause_function": "rule", "script_error": ["none"]}
            if k.get("answer") == "ranked":
                row.update(candidates=ranks(sense_of(k)), cue="because")
            else:
                row.update(sense=sense_of(k), reason="because")
            got.append(row)
        fake.jsonl(labels_dir / f"{name}.labels.jsonl", got)
        (labels_dir / f"{name}.meta.json").write_text(json.dumps({"model": model}), encoding="utf-8")


def round_trip(tmp_path, model, adjudicate=None, controls_wrong=False):
    recs = lines_of()
    st, lines, (out, keys, _) = built(tmp_path, recs)
    by_item = {k["item"]: k for k in keys}
    sample = sorted(k["record"] for k in keys if k["kind"] == "sample")
    differ = set(sample[:2])                                        # two lines get another label

    def sense_of(k):
        if k["kind"] == "mutant":
            return "policy_or_plan_mandate"
        if k["kind"] == "control":
            return OTHER if controls_wrong else FIRST
        return OTHER if k["record"] in differ else FIRST

    answer(tmp_path / "lab", by_item, out, model, sense_of)
    answers, problems, _ = merge.read_labels(tmp_path / "lab")
    assert not problems
    if adjudicate:
        dis = merge.merge(recs, keys, answers)["disagreements"]
        a_out, a_keys, _ = packets.build_adjudication(lines, dis, marked)
        rows = [r for rs in a_out.values() for r in rs]
        assert len(rows) == 2 and all(len(r["readings"]) == 2 and "model" not in json.dumps(r) for r in rows)
        order = {k["item"]: k["record"] for k in a_keys}
        first_of = sorted(differ)
        fake.jsonl(tmp_path / "adj" / "a.labels.jsonl",
                   [{"item": r["item"], "sense": adjudicate[first_of.index(order[r["item"]])], "cue": "subject"} for r in rows])
        more, bad, _ = merge.read_labels(tmp_path / "adj", model="model-c")
        assert not bad
        keys, answers = keys + a_keys, answers + more
    return recs, merge.merge(recs, keys, answers, "merge-test")


def test_same_model_stays_silver(tmp_path):
    recs, res = round_trip(tmp_path, fake.MODEL)
    s = res["summary"]
    assert s["tiers"] == {"silver": 6} and s["missing"] == 0 and s["rejected"] == 0
    k = s["agreement"]["hs5-obligation same_model hinted"]
    assert (k["n"], k["agree"]) == (6, 4)
    assert s["controls"][fake.MODEL] == {"n": 1, "right": 1, "accuracy": 1.0, "alarm": False}
    assert not any("cross_model" in x for x in s["agreement"])


def test_cross_model_tiers_and_kappa(tmp_path):
    recs, res = round_trip(tmp_path, "model-b")
    s = res["summary"]
    assert s["tiers"] == {"consensus": 4, "pending_adjudication": 2}
    assert len(res["disagreements"]) == 2 and s["agreement"]["hs5-obligation cross_model hinted"]["agree"] == 4
    assert s["agreement"]["hs5-obligation cross_model hinted"]["kappa"] == pytest.approx(0.0)
    assert s["minimal_pairs"] and all(v["changed"] == v["n"] for v in s["minimal_pairs"].values())
    assert res["records"][:len(recs)] == recs                       # originals untouched
    assert all(not record.validate(r) for r in res["records"])
    store.write_records(tmp_path / "records.jsonl", res["records"])
    tiers = [x.tier for x in study.Study(tmp_path, res["records"], []).lines() if not x.copy]
    assert tiers.count("consensus") == 4 + 2                        # the new four and the two controls


def test_adjudication_and_drift(tmp_path):
    recs, res = round_trip(tmp_path, "model-b", adjudicate=[OTHER, "split"], controls_wrong=True)
    s = res["summary"]
    assert s["tiers"] == {"consensus": 5, "contested": 1}
    assert s["control_alarm"] and s["controls"]["model-b"]["alarm"]
    chosen = [r for r in res["records"] if r["id"].startswith("consensus:")]
    assert sorted(r["tier"] for r in chosen).count("contested") == 1
    assert any(r["facets"]["sense"] == OTHER and r["tier"] == "consensus" for r in chosen)
    assert "DRIFT ALARM" in merge.markdown(s)


def load(name):
    spec = importlib.util.spec_from_file_location(f"{name}_cli", SCRIPTS / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_scripts_round_trip(tmp_path, monkeypatch):
    from lawlean.annot import marks
    monkeypatch.setenv("LAWLEAN_WORKSPACE", str(tmp_path))
    monkeypatch.setattr(marks.Sentences, "read", classmethod(lambda cls, *a, **k: (marked, [])))
    recs = lines_of()
    study_of(tmp_path, recs)
    guide = tmp_path / "guide.md"
    guide.write_text("# First study\n\nYou label packets.\n\n## Senses\n- `authority_bound_act`: x. Say it in `note`.\n\n"
                     "## Output\nwrite pid lines\n", encoding="utf-8")
    for r in recs:
        r["lineage"]["prompts"] = [{"file": "guide.md", "sha256": hashlib.sha256(guide.read_bytes()).hexdigest()}]
    run = tmp_path / "out" / "runs" / "r"
    run.mkdir(parents=True)
    store.write_records(run / "records.jsonl", recs)
    pk = tmp_path / "pk"
    assert load("annot_packets").main(["--store", str(run), "--out-dir", str(pk), "--per-class", "6", "--plain"]) == 0
    keys = {k["item"]: k for k in merge.read_jsonl(pk / "key.jsonl")}
    out = {p.stem: merge.read_jsonl(p) for p in (pk / "packets").glob("*.jsonl")}
    assert not (pk / "packets" / "key.jsonl").exists()
    for name in out:                                        # a guide per packet: definitions and format, no study files
        text = (pk / "packets" / f"{name}.guide.md").read_text(encoding="utf-8")
        assert "`authority_bound_act`" in text and '"candidates"' in text and "Say it in `cue`" in text
        assert "pid" not in text and "You label" not in text
    summary = json.loads((pk / "summary.json").read_text(encoding="utf-8"))
    assert set(summary["files"]) == set(out) and sum(f["items"] for f in summary["files"].values()) == len(keys)
    answer(tmp_path / "lab", keys, out, "model-b", lambda k: FIRST)
    res = tmp_path / "merged"
    assert load("annot_merge").main(["--store", str(run), "--packets", str(pk), "--labels", str(tmp_path / "lab"),
                                     "--out-dir", str(res), "--plain"]) == 0
    merged = json.loads((res / "merge.json").read_text(encoding="utf-8"))
    assert merged["tiers"] == {"consensus": 6} and merged["ranked"]["items"] == 6
    assert "Margin between first and second choice" in (res / "merge.md").read_text(encoding="utf-8")
    new = [r for r in merge.read_jsonl(res / "records.jsonl") if r["id"].startswith("relabel:")]
    assert new and all(r["candidates"][0]["label"] == r["labels"]["sense"] for r in new)
