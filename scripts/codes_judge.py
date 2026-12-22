# SPDX-License-Identifier: Apache-2.0
"""F6.6 judge harness for the 육법 interpretation records. Calls no model.

  py scripts/codes_judge.py packets --units <units.jsonl> [--texts <texts.jsonl>] --out <out/runs/RUN> \
        [--seed 20261222] [--fraction 0.10] [--mutants N]
      -> RUN/judge/{packets.jsonl,rubric.md} (give to the judge), RUN/key/key.json (keep), RUN/manifest.json
  py scripts/codes_judge.py read --out <out/runs/RUN> --verdicts <judgeA.jsonl> [<judgeB.jsonl> ...]
      -> prints per code / per error type / agreement / mutants found rate; writes RUN/summary.json

Plain text output on purpose: no long-running job, nothing to show in a dashboard.
"""
from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from lawlean.codes.judge.articletext import EmptyStatuteText, load_texts  # noqa: E402
from lawlean.codes.judge.packets import dedupe_records, unique_ids  # noqa: E402
from lawlean.codes.judge import (make_mutants, make_packets, mutant_report, read_verdicts, sample_units,  # noqa: E402
                                 summarize, write_packets)
from lawlean.codes.judge.verdicts import format_mutants, format_summary  # noqa: E402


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
    packets, keyinfo = make_packets(sample, a.seed, texts, hashes)
    key = keyinfo["key"]
    if a.mutants:
        mp, mk = make_mutants(sample, a.seed, texts, a.mutants)
        packets += mp
        key.update(mk)
        info["mutants"] = len(mp)
        random.Random(a.seed).shuffle(packets)      # mutants are not recognisable by position
    unique_ids(packets, key)
    if len({p["packet_id"] for p in packets}) != len(packets):
        raise SystemExit("error: duplicate packet ids")
    if dup:
        keyinfo["warnings"].append(f"{dup} duplicate records (same unit_id) dropped, last kept")
    man = write_packets(Path(a.out), packets, keyinfo, info, str(a.units))
    print(f"{info['sampled']} of {info['total']} units sampled (seed {a.seed}); {len(packets)} packets "
          f"({info.get('mutants', 0)} mutants) -> {Path(a.out) / 'judge' / 'packets.jsonl'}")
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
    if m["mutants_judged"] or m["controls_judged"]:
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
    p.add_argument("--mutants", type=int, default=0, help="add N seeded altered copies as extra packets")
    p.set_defaults(fn=cmd_packets)
    r = sub.add_parser("read", help="read verdict files and print the summary")
    r.add_argument("--out", required=True)
    r.add_argument("--verdicts", nargs="+", required=True, help="verdict files written by the judge")
    r.set_defaults(fn=cmd_read)
    a = ap.parse_args(argv)
    try:
        return a.fn(a)
    except EmptyStatuteText as e:
        print("error:", e)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
