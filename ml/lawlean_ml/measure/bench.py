# SPDX-License-Identifier: Apache-2.0
"""llama-batched-bench over batch sizes and KV cache types, with peak device memory.

  python -m lawlean_ml.measure.bench --llama <llama.cpp dir> --model <x.gguf> --profile <name> --out <run dir>

Each batch size runs in its own process with a context of batch * (prompt + generation) tokens, so the memory
figure belongs to that batch size. For the cpu profile no layer is offloaded and only batch 1 is run.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
from pathlib import Path

from . import gpu

COLUMNS = ("pp", "tg", "batch", "n_kv", "t_pp", "pp_tps", "t_tg", "tg_tps", "t", "total_tps")


def parse_table(text: str) -> list[dict]:
    """Rows of the llama-batched-bench result table."""
    rows = []
    for line in text.splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) != len(COLUMNS):
            continue
        try:
            rows.append({k: float(v) for k, v in zip(COLUMNS, cells)})
        except ValueError:
            continue
    return rows


def exe(llama: Path, name: str) -> str:
    return str(llama / (name + (".exe" if os.name == "nt" else "")))


def command(llama: Path, model: Path, batch: int, npp: int, ntg: int, kv: str, shared: bool, cpu: bool) -> list[str]:
    ctx = npp * batch + ntg * batch            # enough for the unshared case too
    cmd = [exe(llama, "llama-batched-bench"), "-m", str(model), "-c", str(ctx), "-b", "2048", "-ub", "512",
           "-npp", str(npp), "-ntg", str(ntg), "-npl", str(batch), "-ctk", kv, "-ctv", kv, "-fit", "off"]
    cmd += ["--device", "none", "-ngl", "0"] if cpu else ["-ngl", "99", "-fa", "on"]
    return cmd + (["-pps"] if shared else [])


def run_one(cmd: list[str], cpu: bool) -> dict:
    def go():
        return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")

    if cpu:
        mem, p = {}, go()
    else:
        with gpu.sampler() as mem:
            p = go()
    rows = parse_table(p.stdout + "\n" + p.stderr)
    if p.returncode or not rows:
        return {"ok": False, "returncode": p.returncode, **mem}
    return {"ok": True, **rows[-1], **mem}


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--llama", type=Path, required=True)
    ap.add_argument("--model", type=Path, required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--npp", type=int, default=1024)
    ap.add_argument("--ntg", type=int, default=256)
    ap.add_argument("--batches", default="1,8,32")
    ap.add_argument("--kv", default="f16,q8_0")
    ap.add_argument("--shared-prompt", action="store_true", help="also run with one prompt shared by the batch")
    a = ap.parse_args(argv)
    cpu = a.profile == "cpu"
    batches = [1] if cpu else [int(x) for x in a.batches.split(",")]
    a.out.mkdir(parents=True, exist_ok=True)
    path = a.out / f"bench_{a.profile}_{a.model.stem}.jsonl"
    for kv in a.kv.split(","):
        for batch in batches:
            for shared in ([False, True] if a.shared_prompt and batch > 1 else [False]):
                r = run_one(command(a.llama, a.model, batch, a.npp, a.ntg, kv, shared, cpu), cpu)
                rec = {"profile": a.profile, "model": a.model.stem, "kv": kv, "batch": batch, "npp": a.npp,
                       "ntg": a.ntg, "shared_prompt": shared, "device_total_mib": None if cpu else gpu.total_mib(), **r}
                print(json.dumps(rec), flush=True)
                with path.open("a", encoding="utf-8") as fh:
                    fh.write(json.dumps(rec) + "\n")


if __name__ == "__main__":
    main()
