#!/usr/bin/env python3
# SPDX-License-Identifier: Apache-2.0
"""Exact unit lister of the six basic codes at the corpus pin (F6.1). Reads the corpus, never calls a model.

  python scripts/codes_units.py [--codes 헌법 민법 ...] [--out DIR] [--plain]

Writes per code `units_<code>.jsonl` (one row per 조/항/호/목: unit id, normalized text and its sha256, deleted flag, 편/장/절
path, 부칙 future tag `future:<date>`, amendment marks), `buchik_<code>.jsonl` (the 부칙 start-date rules read from each block)
and `counts.json` (exact counts per code and kind). Without --out a run directory with manifest.json is made under out/runs.
The stage refuses a legalize-kr checkout whose HEAD is not the pinned commit. The future tag is a review candidate: the
부칙 does not name the amended units, see lawlean/codes/futures.py.
진행: 터미널이면 갱신되는 표, 아니면 한 줄씩 (--plain).
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from lawlean.codes import tui, units                                  # noqa: E402
from lawlean.platform import atomicio, pins as pins_mod, runs         # noqa: E402
from lawlean.quality import runio                                     # noqa: E402
from lawlean.quality.stagerun import stage_run                        # noqa: E402

STAGE = "codes_units"
SCHEMA = "lawlean.codes-units/v1"


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--codes", nargs="+", default=list(units.CODES), help="codes to list (default: all six)")
    ap.add_argument("--out", type=Path, help="write the outputs here instead of a new run directory")
    ap.add_argument("--plain", "--no-tui", action="store_true", help="plain status lines instead of the live table")
    return ap


def produce(names: list[str], ws: Path, dest: Path, status: tui.Status, add) -> dict:
    """Write the files of every code to `dest`; `add(name, artifact)` registers one. Returns the counts document."""
    repo = ws / "data" / "legalize-kr"
    pin_date = pins_mod.pinned_at()
    doc: dict = {"schema": SCHEMA, "pin_date": pin_date, "codes": {}}
    for code in names:
        status.set(code, 0, 1, "reading")
        cu = units.load_code(code, repo, pin_date)
        a = units.ASCII[code]
        total = len(cu.units)
        atomicio.write_jsonl(dest / f"units_{a}.jsonl", cu.units)
        add(f"units_{a}.jsonl", "codes_units")
        atomicio.write_jsonl(dest / f"buchik_{a}.jsonl", [{"code": code, **r} for r in cu.rules])
        add(f"buchik_{a}.jsonl", "codes_buchik")
        c = units.counts(cu.units)
        doc["codes"][code] = {"ascii": a, "law_id": cu.law_id, "file": units.CODES[code], "file_sha256": cu.file_sha256,
                              "title": cu.meta.get("제목"), "mst": cu.meta.get("법령MST"),
                              "header_effective": str(cu.meta.get("시행일자")), "counts": c}
        status.set(code, total, total, f"{c['article']['live']} live 조, {c['units']} units")
    return doc


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    a = build_parser().parse_args(argv)
    names = list(units.iter_codes(a.codes))
    ws = runio.workspace()
    status = tui.Status("F6.1 codes_units", names, plain=a.plain)
    pins = runio.pins(ws / "data", ("legalize-kr",))
    if not pins["legalize-kr"]["head_matches_pin"]:
        print(f"pin_mismatch: legalize-kr HEAD {pins['legalize-kr']['head'][:12]} != pin {pins['legalize-kr']['pin'][:12]}; "
              "refusing to list units", file=sys.stderr)
        return 2
    files = [ws / "data" / "legalize-kr" / "kr" / units.CODES[n] for n in names]
    params = {"codes": names, "command": "codes_units.py", "code": runs.code_info()}
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)
        outputs: list[str] = []
        doc = produce(names, ws, a.out, status, lambda n, art: outputs.append(n))
        doc.update(stage=STAGE, params=params, corpus_pins={"legalize-kr": pins["legalize-kr"]["pin"]},
                   inputs=[{"file": p.relative_to(ws).as_posix(), "sha256": runio.sha256(p)} for p in files])
        atomicio.write_text(a.out / "counts.json", json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
        atomicio.write_text(a.out / "codes_manifest.json", json.dumps(
            {"schema": "lawlean.codes-manifest/v1", "stage": STAGE, "params": params, "corpus_pins": doc["corpus_pins"],
             "inputs": doc["inputs"], "outputs": [{"file": n, "sha256": runio.sha256(a.out / n)} for n in sorted(outputs + ["counts.json"])]},
            ensure_ascii=False, indent=1, sort_keys=True) + "\n")
        where = a.out
    else:
        with stage_run(ws, STAGE, params, files, pins) as sr:
            doc = produce(names, ws, sr.dir, status, sr.output)
            atomicio.write_text(sr.output("counts.json", "codes_counts"),
                                json.dumps(doc, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
            sr.counts = {"unit": "row", "total": sum(c["counts"]["units"] for c in doc["codes"].values())}
            where = sr.dir
    print(where)
    print(json.dumps({c: {k: v["live"] for k, v in d["counts"].items() if isinstance(v, dict) and "live" in v}
                      for c, d in doc["codes"].items()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
