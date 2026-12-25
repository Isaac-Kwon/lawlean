# SPDX-License-Identifier: Apache-2.0
"""F6.6 judge harness for the 육법 interpretation records. Calls no model.

  py scripts/codes_judge.py packets --units <units.jsonl> [--texts <texts.jsonl>] --out <out/runs/RUN> \
        [--seed 20261222] [--fraction 0.10] [--mutants-per-op N]
      -> RUN/judge/{packets_NN.jsonl,rubric.md} (give to the judge, one file per fresh context; no file holds two
         variants of one unit), RUN/key/key.json (keep), RUN/manifest.json
  py scripts/codes_judge.py read --out <out/runs/RUN> --verdicts <judgeA.jsonl> [<judgeB.jsonl> ...]
      -> prints unaltered records (per code, per error type, agreement) and, apart, the detection rate per mutation
         operator with 95% Wilson intervals and the false-alarm rate on unaltered records; writes RUN/summary.json

Plain text output on purpose: no long-running job, nothing to show in a dashboard.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lawlean.codes.judge.articletext import EmptyStatuteText, load_texts  # noqa: E402
from lawlean.codes.judge.packets import dedupe_records, unique_ids  # noqa: E402
from lawlean.codes.judge import (blind_record, make_mutants, make_packets, mutant_report, read_verdicts,  # noqa: E402
                                 sample_units, summarize, write_packets)
from lawlean.codes.judge.verdicts import UnsupportedVerdicts, format_mutants, format_summary  # noqa: E402
from lawlean.platform.runs import code_info, sha256_file  # noqa: E402


def load_jsonl(p) -> list[dict]:
    return [json.loads(x) for x in Path(p).read_text(encoding="utf-8").splitlines() if x.strip()]


def cmd_packets(a) -> int:
    recs, dup = dedupe_records(load_jsonl(a.units))
    if dup:
        print(f"warning: {dup} duplicate records (same unit_id) dropped, last kept")
    texts = hashes = None
    if a.texts:
        texts, hashes, tinfo = load_texts(a.texts)
        for u in tinfo["listing_subtree_hash_mismatch"]:
            print(f"warning: {u}: listing subtree_sha256 differs from the hash recomputed from its units")
    sample, info = sample_units(recs, a.fraction, a.seed)
    info["duplicate_records_dropped"] = dup
    packets, keyinfo = make_packets([blind_record(r) for r in sample], a.seed, texts, hashes)
    key = keyinfo["key"]
    if a.mutants_per_op:
        mp, mk, counts = make_mutants(sample, a.seed, texts, a.mutants_per_op)
        packets += mp
        key.update(mk)
        info["mutants"] = len(mp)
        info["mutants_per_operator"] = counts
    unique_ids(packets, key)
    if len({p["packet_id"] for p in packets}) != len(packets):
        raise SystemExit("error: duplicate packet ids")
    if dup:
        keyinfo["warnings"].append(f"{dup} duplicate records (same unit_id) dropped, last kept")
    try:
        code = code_info()
    except Exception:                                   # no git checkout
        code = None
    extra = {"inputs": [{"file": str(f), "sha256": sha256_file(Path(f))} for f in (a.units, a.texts) if f],
             "code": code, "command": "scripts/codes_judge.py " + " ".join(a.argv)}
    man = write_packets(Path(a.out), packets, keyinfo, info, str(a.units), a.seed, extra)
    print(f"{info['sampled']} of {info['total']} units sampled (seed {a.seed}); {len(packets)} packets "
          f"({info.get('mutants', 0)} mutants) in {man['packet_files']} files -> {Path(a.out) / 'judge'}")
    for op, c in info.get("mutants_per_operator", {}).items():
        short = "" if c["made"] >= c["requested"] else f" (short: only {c['sites']} applicable sites)"
        print(f"  {op}: {c['made']} mutants over {c['units']} units{short}")
    for w in man["warnings"]:
        print("warning:", w)
    return 0


def cmd_read(a) -> int:
    out = Path(a.out)
    key = json.loads((out / "key" / "key.json").read_text(encoding="utf-8"))
    rows, problems = read_verdicts([Path(p) for p in a.verdicts])
    for p in problems:
        print("problem:", p)
    unknown = sorted({r["packet_id"] for r in rows} - set(key))
    if unknown:
        print(f"problem: {len(unknown)} verdicts name unknown packet ids, e.g. {unknown[:3]}")
        rows = [r for r in rows if r["packet_id"] in key]
    missing = sorted(set(key) - {r["packet_id"] for r in rows})
    s = summarize(rows, key)
    print(format_summary(s))
    m = mutant_report(rows, key)
    if s["v1_rows"]:
        print(f"note: {s['v1_rows']} verdicts are in the older format (no schema key): detection counts flags only, "
              "the altered item cannot be checked and `overall` is ignored")
    if m["altered"]["per_operator"]:
        print()
        print(format_mutants(m))
    if missing:
        print(f"\nnot judged: {len(missing)} packets")
    (out / "summary.json").write_text(json.dumps({"summary": s, "mutants": m, "problems": problems,
                                                  "not_judged": missing}, ensure_ascii=False, indent=1), encoding="utf-8")
    return 1 if problems else 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("packets", help="sample units and write judge packets")
    p.add_argument("--units", required=True, help="units records jsonl (PLAN_F6 section 5)")
    p.add_argument("--texts", help="jsonl of {unit_id, text}; else each record's `text` field")
    p.add_argument("--out", required=True)
    p.add_argument("--seed", type=int, default=20261222)
    p.add_argument("--fraction", type=float, default=0.10, help="share of the units to sample, per stratum (default 0.10)")
    p.add_argument("--mutants-per-op", type=int, default=0,
                   help="add up to N seeded altered copies per mutation operator (30 or more for calibration)")
    p.set_defaults(fn=cmd_packets)
    r = sub.add_parser("read", help="read verdict files and print the summary")
    r.add_argument("--out", required=True)
    r.add_argument("--verdicts", nargs="+", required=True, help="verdict files written by the judge")
    r.set_defaults(fn=cmd_read)
    argv = sys.argv[1:] if argv is None else list(argv)
    a = ap.parse_args(argv)
    a.argv = argv
    try:
        return a.fn(a)
    except (EmptyStatuteText, UnsupportedVerdicts) as e:
        print("error:", e)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
